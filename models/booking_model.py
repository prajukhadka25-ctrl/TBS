"""MODEL - bookings: queries, status changes and the no-overlap rule.

Every operation that changes several rows (assign, update, cancel, change status)
runs in ONE transaction and locks the rows it works on (SELECT ... FOR UPDATE),
so two admins can never double-book a driver at the same moment.
Dates come out as 'YYYY-MM-DD' strings and times as 'HH:MM' strings.
"""
from datetime import timedelta

from database.connection import Database, DatabaseError, like_pattern
from models.driver_model import sync_availability
from utils.datetime_utils import to_date_str, to_time_str, trip_window, windows_overlap

BOOKING_STATUSES = ("Pending", "Assigned", "In Progress", "Completed", "Cancelled")
ACTIVE_SQL = "('Assigned', 'In Progress')"


class BookingConflictError(DatabaseError):
    """A booking business rule stopped the operation. The message is user-friendly."""


_SELECT = """
    SELECT b.booking_id, b.customer_id, b.driver_id, b.pickup_location, b.dropoff_location,
           b.booking_date, b.booking_time, b.booking_status, b.needs_reassignment, b.created_at,
           c.full_name AS customer_name, c.phone_number AS customer_phone,
           c.email AS customer_email,
           d.full_name AS driver_name, d.phone_number AS driver_phone,
           r.rating_id, r.rating_value
    FROM bookings b
    JOIN customers c ON c.customer_id = b.customer_id
    LEFT JOIN drivers d ON d.driver_id = b.driver_id
    LEFT JOIN ratings r ON r.booking_id = b.booking_id"""


def _clean(row):
    if row is not None:
        row["booking_date"] = to_date_str(row["booking_date"])
        row["booking_time"] = to_time_str(row["booking_time"])
        row["needs_reassignment"] = bool(row["needs_reassignment"])
    return row


def _ints(row):
    return {key: int(value) for key, value in row.items()}


def _find_conflict(cursor, driver_id, date_value, time_value, exclude_booking_id=None):
    """Return the driver's active booking that overlaps the given slot, or None.

    Each booking occupies [start, start + TRIP_DURATION). Two bookings overlap when
    new_start < other_end AND new_end > other_start. Neighbouring days are loaded
    too, so a late-night trip that runs past midnight is still caught."""
    start, end = trip_window(date_value, time_value)
    cursor.execute(
        "SELECT booking_id, booking_date, booking_time FROM bookings "
        f"WHERE driver_id = %s AND booking_status IN {ACTIVE_SQL} "
        "AND booking_date BETWEEN %s AND %s",
        (driver_id, (start - timedelta(days=1)).date(), (start + timedelta(days=1)).date()))
    for other in cursor.fetchall():
        if exclude_booking_id is not None and other["booking_id"] == exclude_booking_id:
            continue
        other_start, other_end = trip_window(other["booking_date"], other["booking_time"])
        if windows_overlap(start, end, other_start, other_end):
            return {"booking_id": other["booking_id"],
                    "booking_date": to_date_str(other["booking_date"]),
                    "booking_time": to_time_str(other["booking_time"])}
    return None


class BookingModel:
    # ------------------------------------------------------------ create / read
    @staticmethod
    def create(customer_id, pickup, dropoff, date_value, time_value):
        """New booking: status Pending, no driver. Returns booking_id."""
        return Database.insert(
            "INSERT INTO bookings (customer_id, pickup_location, dropoff_location, "
            "booking_date, booking_time) VALUES (%s, %s, %s, %s, %s)",
            (customer_id, pickup, dropoff, to_date_str(date_value), to_time_str(time_value)))

    @staticmethod
    def get_by_id(booking_id):
        return _clean(Database.fetch_one(_SELECT + " WHERE b.booking_id = %s", (booking_id,)))

    @staticmethod
    def list_by_customer(customer_id):
        rows = Database.fetch_all(
            _SELECT + " WHERE b.customer_id = %s "
            "ORDER BY b.booking_date DESC, b.booking_time DESC, b.booking_id DESC", (customer_id,))
        return [_clean(r) for r in rows]

    @staticmethod
    def list_by_driver(driver_id):
        """A driver's trips (cancelled ones are hidden), soonest first."""
        rows = Database.fetch_all(
            _SELECT + " WHERE b.driver_id = %s AND b.booking_status <> 'Cancelled' "
            "ORDER BY b.booking_date, b.booking_time, b.booking_id", (driver_id,))
        return [_clean(r) for r in rows]

    @staticmethod
    def list_all(search="", status=None):
        """Admin table. `status` filters by booking status; `search` matches booking id,
        customer name, locations or driver name."""
        where, params = [], []
        if status and status != "All":
            where.append("b.booking_status = %s")
            params.append(status)
        if search.strip():
            where.append("(CAST(b.booking_id AS CHAR) LIKE %s OR c.full_name LIKE %s OR "
                         "b.pickup_location LIKE %s OR b.dropoff_location LIKE %s OR "
                         "d.full_name LIKE %s)")
            params += [like_pattern(search)] * 5
        sql = _SELECT + (" WHERE " + " AND ".join(where) if where else "")
        sql += " ORDER BY b.booking_date DESC, b.booking_time DESC, b.booking_id DESC"
        return [_clean(r) for r in Database.fetch_all(sql, tuple(params))]

    @staticmethod
    def find_driver_conflict(driver_id, date_value, time_value, exclude_booking_id=None):
        """Public overlap check (used to label drivers in the assign dialog)."""
        with Database.transaction() as cursor:
            return _find_conflict(cursor, driver_id, date_value, time_value, exclude_booking_id)

    @staticmethod
    def driver_schedule(driver_id):
        """Active bookings of a driver, soonest first."""
        rows = Database.fetch_all(
            _SELECT + f" WHERE b.driver_id = %s AND b.booking_status IN {ACTIVE_SQL} "
            "ORDER BY b.booking_date, b.booking_time", (driver_id,))
        return [_clean(r) for r in rows]

    # ------------------------------------------------------------ admin: assign
    @staticmethod
    def assign_driver(booking_id, driver_id):
        """Assign a driver to a Pending booking - all checks and updates in one transaction.

        Checks: booking exists and is Pending; driver exists, is active and is not
        'Not Available'; driver has no overlapping active booking.
        Then: booking -> Assigned, driver availability -> Assigned.
        Returns the driver's name. Raises BookingConflictError with a clear message."""
        with Database.transaction() as cursor:
            cursor.execute(
                "SELECT booking_id, booking_status, booking_date, booking_time "
                "FROM bookings WHERE booking_id = %s FOR UPDATE", (booking_id,))
            booking = cursor.fetchone()
            if booking is None:
                raise BookingConflictError("Booking not found.")
            if booking["booking_status"] != "Pending":
                raise BookingConflictError(
                    f"Only Pending bookings can be assigned (this one is "
                    f"{booking['booking_status']}).")

            cursor.execute(
                "SELECT d.full_name, d.availability_status, u.is_active "
                "FROM drivers d JOIN users u ON u.user_id = d.user_id "
                "WHERE d.driver_id = %s FOR UPDATE", (driver_id,))
            driver = cursor.fetchone()
            if driver is None:
                raise BookingConflictError("Driver not found.")
            if not driver["is_active"]:
                raise BookingConflictError(f"{driver['full_name']} has been deactivated.")
            if driver["availability_status"] == "Not Available":
                raise BookingConflictError(f"{driver['full_name']} is marked Not Available.")

            clash = _find_conflict(cursor, driver_id, booking["booking_date"],
                                   booking["booking_time"], exclude_booking_id=booking_id)
            if clash:
                raise BookingConflictError(
                    f"{driver['full_name']} already has booking #{clash['booking_id']} on "
                    f"{clash['booking_date']} at {clash['booking_time']}, which overlaps this trip.")

            cursor.execute(
                "UPDATE bookings SET driver_id = %s, booking_status = 'Assigned', "
                "needs_reassignment = 0 WHERE booking_id = %s", (driver_id, booking_id))
            sync_availability(cursor, driver_id)              # -> 'Assigned'
            return driver["full_name"]

    # ------------------------------------------------------------ customer: update / cancel
    @staticmethod
    def update_by_customer(booking_id, customer_id, pickup, dropoff, date_value, time_value):
        """Customer edits a Pending / Assigned booking.

        If the booking is Assigned and the date/time changed, the driver's schedule is
        checked again. When the driver is no longer free the driver is removed, the
        booking goes back to Pending and needs_reassignment = 1 (the admin sees this).
        Returns {'reassignment_needed': True/False}."""
        new_date, new_time = to_date_str(date_value), to_time_str(time_value)
        with Database.transaction() as cursor:
            cursor.execute(
                "SELECT booking_status, driver_id, booking_date, booking_time, needs_reassignment "
                "FROM bookings WHERE booking_id = %s AND customer_id = %s FOR UPDATE",
                (booking_id, customer_id))
            row = cursor.fetchone()
            if row is None:
                raise BookingConflictError("Booking not found.")
            status = row["booking_status"]
            if status not in ("Pending", "Assigned"):
                raise BookingConflictError(f"A {status} booking cannot be updated.")

            time_changed = (new_date, new_time) != (to_date_str(row["booking_date"]),
                                                    to_time_str(row["booking_time"]))
            driver_id, new_status = row["driver_id"], status
            needs_reassignment = int(row["needs_reassignment"])
            reassignment_needed = False
            if status == "Assigned" and driver_id and time_changed:
                if _find_conflict(cursor, driver_id, new_date, new_time,
                                  exclude_booking_id=booking_id):
                    reassignment_needed = True
                    needs_reassignment = 1
                    new_status = "Pending"
                    old_driver, driver_id = driver_id, None

            cursor.execute(
                "UPDATE bookings SET pickup_location = %s, dropoff_location = %s, "
                "booking_date = %s, booking_time = %s, driver_id = %s, booking_status = %s, "
                "needs_reassignment = %s WHERE booking_id = %s",
                (pickup, dropoff, new_date, new_time, driver_id, new_status,
                 needs_reassignment, booking_id))
            if reassignment_needed:
                sync_availability(cursor, old_driver)         # old driver may be free again
            return {"reassignment_needed": reassignment_needed}

    @staticmethod
    def cancel(booking_id, customer_id=None):
        """Cancel a Pending / Assigned booking and release the driver if appropriate.
        The driver_id is kept on the cancelled row as history. Returns the driver id
        that was released (or None)."""
        sql = ("SELECT booking_status, driver_id FROM bookings WHERE booking_id = %s")
        params = [booking_id]
        if customer_id is not None:
            sql += " AND customer_id = %s"
            params.append(customer_id)
        with Database.transaction() as cursor:
            cursor.execute(sql + " FOR UPDATE", tuple(params))
            row = cursor.fetchone()
            if row is None:
                raise BookingConflictError("Booking not found.")
            if row["booking_status"] not in ("Pending", "Assigned"):
                raise BookingConflictError(
                    f"A {row['booking_status']} booking cannot be cancelled.")
            cursor.execute(
                "UPDATE bookings SET booking_status = 'Cancelled', needs_reassignment = 0 "
                "WHERE booking_id = %s", (booking_id,))
            if row["driver_id"]:
                sync_availability(cursor, row["driver_id"])   # Available only if no other active trip
            return row["driver_id"]

    # ------------------------------------------------------------ driver: trip status
    @staticmethod
    def change_status(booking_id, driver_id, expected_status, new_status):
        """Driver moves a trip: Assigned -> In Progress -> Completed.
        `expected_status` must still match the database (guards against stale screens).
        After the change the driver's availability is re-synchronised, so a driver who
        completes their last trip becomes Available again."""
        if new_status not in ("In Progress", "Completed"):
            raise BookingConflictError("Invalid trip status.")
        with Database.transaction() as cursor:
            cursor.execute(
                "SELECT booking_status FROM bookings WHERE booking_id = %s AND driver_id = %s "
                "FOR UPDATE", (booking_id, driver_id))
            row = cursor.fetchone()
            if row is None:
                raise BookingConflictError("Trip not found.")
            if row["booking_status"] != expected_status:
                raise BookingConflictError(
                    f"This trip is now '{row['booking_status']}'. Refresh and try again.")
            cursor.execute("UPDATE bookings SET booking_status = %s WHERE booking_id = %s",
                           (new_status, booking_id))
            sync_availability(cursor, driver_id)

    # ------------------------------------------------------------ statistics
    @staticmethod
    def customer_stats(customer_id):
        row = Database.fetch_one(
            "SELECT COUNT(*) AS total, "
            "COALESCE(SUM(booking_status = 'Pending'), 0) AS pending, "
            f"COALESCE(SUM(booking_status IN {ACTIVE_SQL}), 0) AS active, "
            "COALESCE(SUM(booking_status = 'Completed'), 0) AS completed, "
            "COALESCE(SUM(booking_status = 'Cancelled'), 0) AS cancelled "
            "FROM bookings WHERE customer_id = %s", (customer_id,))
        return _ints(row)

    @staticmethod
    def driver_stats(driver_id):
        """assigned = Assigned + In Progress, upcoming = those still in the future."""
        row = Database.fetch_one(
            f"SELECT COALESCE(SUM(booking_status IN {ACTIVE_SQL}), 0) AS assigned, "
            f"COALESCE(SUM(booking_status IN {ACTIVE_SQL} AND (booking_date > CURDATE() OR "
            "(booking_date = CURDATE() AND booking_time >= CURTIME()))), 0) AS upcoming, "
            "COALESCE(SUM(booking_status = 'Completed'), 0) AS completed "
            "FROM bookings WHERE driver_id = %s", (driver_id,))
        return _ints(row)

    @staticmethod
    def count_by_status():
        """{'Pending': n, ..., 'Total': n} for the admin summary cards."""
        counts = dict.fromkeys(BOOKING_STATUSES, 0)
        for row in Database.fetch_all(
                "SELECT booking_status AS status, COUNT(*) AS n FROM bookings "
                "GROUP BY booking_status"):
            counts[row["status"]] = row["n"]
        counts["Total"] = sum(counts.values())
        return counts

    @staticmethod
    def count_active_for_driver(driver_id):
        return Database.fetch_one(
            f"SELECT COUNT(*) AS n FROM bookings WHERE driver_id = %s "
            f"AND booking_status IN {ACTIVE_SQL}", (driver_id,))["n"]
