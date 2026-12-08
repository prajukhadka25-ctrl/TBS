"""MODEL - drivers (`drivers` table + their `users` account) and availability."""
from database.connection import Database, DatabaseError, like_pattern

AVAILABILITY_STATUSES = ("Available", "Assigned", "Not Available")

_SELECT = """
    SELECT d.driver_id, d.user_id, u.username, d.full_name, d.phone_number,
           d.license_number, d.availability_status, d.created_at, u.is_active,
           COALESCE(ROUND(AVG(r.rating_value), 1), 0) AS avg_rating,
           COUNT(r.rating_id) AS rating_count
    FROM drivers d
    JOIN users u ON u.user_id = d.user_id
    LEFT JOIN ratings r ON r.driver_id = d.driver_id"""

_GROUP = (" GROUP BY d.driver_id, d.user_id, u.username, d.full_name, d.phone_number,"
          " d.license_number, d.availability_status, d.created_at, u.is_active")


def _clean(row):
    if row is not None:
        row["avg_rating"] = float(row["avg_rating"])
        row["is_active"] = bool(row["is_active"])
    return row
    


def sync_availability(cursor, driver_id):
    """Recalculate a driver's availability INSIDE a running transaction.

    * 'Not Available' is a manual choice by the admin and is never changed here.
    * Otherwise: 'Assigned' if the driver has an Assigned / In Progress booking,
      else 'Available'.
    Called after every assign / cancel / complete so the status stays consistent."""
    cursor.execute(
        "SELECT availability_status FROM drivers WHERE driver_id = %s FOR UPDATE", (driver_id,))
    row = cursor.fetchone()
    if row is None or row["availability_status"] == "Not Available":
        return None
    cursor.execute(
        "SELECT COUNT(*) AS n FROM bookings "
        "WHERE driver_id = %s AND booking_status IN ('Assigned', 'In Progress')", (driver_id,))
    new_status = "Assigned" if cursor.fetchone()["n"] > 0 else "Available"
    if new_status != row["availability_status"]:
        cursor.execute("UPDATE drivers SET availability_status = %s WHERE driver_id = %s",
                       (new_status, driver_id))
    return new_status


class DriverModel:
    @staticmethod
    def create(username, password_hash, full_name, phone_number, license_number):
        """Create the driver's login account and profile together. Returns driver_id."""
        with Database.transaction() as cursor:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'driver')",
                (username, password_hash))
            user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO drivers (user_id, full_name, phone_number, license_number) "
                "VALUES (%s, %s, %s, %s)", (user_id, full_name, phone_number, license_number))
            return cursor.lastrowid

    @staticmethod
    def get_by_id(driver_id):
        return _clean(Database.fetch_one(
            _SELECT + " WHERE d.driver_id = %s" + _GROUP, (driver_id,)))

    @staticmethod
    def get_by_user_id(user_id):
        return _clean(Database.fetch_one(
            _SELECT + " WHERE d.user_id = %s" + _GROUP, (user_id,)))

    @staticmethod
    def get_all(search="", include_inactive=False):
        """Drivers with average rating and number of ratings."""
        where, params = [], []
        if not include_inactive:
            where.append("u.is_active = 1")
        if search.strip():
            where.append("(d.full_name LIKE %s OR u.username LIKE %s OR "
                         "d.license_number LIKE %s OR d.phone_number LIKE %s)")
            params += [like_pattern(search)] * 4
        sql = _SELECT + (" WHERE " + " AND ".join(where) if where else "") + _GROUP
        rows = Database.fetch_all(sql + " ORDER BY d.full_name", tuple(params))
        return [_clean(r) for r in rows]

    @staticmethod
    def get_assignable():
        """Active drivers who are not marked 'Not Available' (Available or Assigned;
        the overlap check decides whether they are free for a particular time)."""
        rows = Database.fetch_all(
            _SELECT + " WHERE u.is_active = 1 AND d.availability_status <> 'Not Available'"
            + _GROUP + " ORDER BY d.full_name")
        return [_clean(r) for r in rows]

    @staticmethod
    def license_exists(license_number, exclude_driver_id=None):
        sql, params = "SELECT 1 AS found FROM drivers WHERE license_number = %s", [license_number]
        if exclude_driver_id is not None:
            sql += " AND driver_id <> %s"
            params.append(exclude_driver_id)
        return Database.fetch_one(sql, tuple(params)) is not None

    @staticmethod
    def update(driver_id, full_name, phone_number, license_number, password_hash=None):
        """Edit a driver's details. A new password hash is saved only if given."""
        with Database.transaction() as cursor:
            cursor.execute("SELECT user_id FROM drivers WHERE driver_id = %s FOR UPDATE",
                           (driver_id,))
            row = cursor.fetchone()
            if row is None:
                raise DatabaseError("Driver not found.")
            cursor.execute(
                "UPDATE drivers SET full_name = %s, phone_number = %s, license_number = %s "
                "WHERE driver_id = %s", (full_name, phone_number, license_number, driver_id))
            if password_hash:
                cursor.execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                               (password_hash, row["user_id"]))

    @staticmethod
    def set_availability(driver_id, status):
        """Admin changes availability by hand.
        'Not Available' -> stored as is (driver gets no new bookings).
        'Available'     -> stored, then re-checked: a driver who still has active
                           bookings becomes 'Assigned' instead."""
        if status not in ("Available", "Not Available"):
            raise DatabaseError("Availability can only be set to Available or Not Available.")
        with Database.transaction() as cursor:
            cursor.execute("UPDATE drivers SET availability_status = %s WHERE driver_id = %s",
                           (status, driver_id))
            if status == "Available":
                return sync_availability(cursor, driver_id)
            return status

    @staticmethod
    def refresh_availability(driver_id):
        with Database.transaction() as cursor:
            return sync_availability(cursor, driver_id)

    @staticmethod
    def count_by_status():
        """{'Available': n, 'Assigned': n, 'Not Available': n, 'Total': n} for active drivers."""
        counts = dict.fromkeys(AVAILABILITY_STATUSES, 0)
        rows = Database.fetch_all(
            "SELECT d.availability_status AS status, COUNT(*) AS n FROM drivers d "
            "JOIN users u ON u.user_id = d.user_id WHERE u.is_active = 1 "
            "GROUP BY d.availability_status")
        for row in rows:
            counts[row["status"]] = row["n"]
        counts["Total"] = sum(counts.values())
        return counts

    @staticmethod
    def remove(driver_id):
        """Safe removal. Returns 'deleted' or 'deactivated'.

        * Active bookings (Assigned / In Progress) -> refused (DatabaseError).
        * Driver has booking or rating history     -> account is DEACTIVATED, so old
          records stay intact (and the foreign keys stay valid).
        * Driver has no history at all             -> really deleted."""
        with Database.transaction() as cursor:
            cursor.execute("SELECT user_id FROM drivers WHERE driver_id = %s FOR UPDATE",
                           (driver_id,))
            row = cursor.fetchone()
            if row is None:
                raise DatabaseError("Driver not found.")
            cursor.execute(
                "SELECT COUNT(*) AS n FROM bookings WHERE driver_id = %s "
                "AND booking_status IN ('Assigned', 'In Progress')", (driver_id,))
            if cursor.fetchone()["n"] > 0:
                raise DatabaseError("This driver still has active bookings. "
                                    "Complete or re-assign them first.")
            cursor.execute(
                "SELECT (SELECT COUNT(*) FROM bookings WHERE driver_id = %s) AS bookings, "
                "(SELECT COUNT(*) FROM ratings WHERE driver_id = %s) AS ratings",
                (driver_id, driver_id))
            history = cursor.fetchone()
            if history["bookings"] or history["ratings"]:
                cursor.execute("UPDATE users SET is_active = 0 WHERE user_id = %s", (row["user_id"],))
                cursor.execute("UPDATE drivers SET availability_status = 'Not Available' "
                               "WHERE driver_id = %s", (driver_id,))
                return "deactivated"
            cursor.execute("DELETE FROM users WHERE user_id = %s", (row["user_id"],))  # cascades
            return "deleted"
