"""MODEL - driver ratings (`ratings` table)."""
from database.connection import Database, DatabaseError, like_pattern


def _clean(row):
    if row is not None and "avg_rating" in row:
        row["avg_rating"] = float(row["avg_rating"])
    return row


class RatingModel:
    @staticmethod
    def create(booking_id, customer_id, driver_id, rating_value, feedback):
        """Save a rating. As a second line of defence (after the controller) this
        re-checks inside the transaction that the booking is Completed and really
        belongs to this customer and driver. A second rating for the same booking
        raises DuplicateEntryError (UNIQUE booking_id). Returns rating_id."""
        with Database.transaction() as cursor:
            cursor.execute(
                "SELECT booking_status FROM bookings WHERE booking_id = %s "
                "AND customer_id = %s AND driver_id = %s FOR UPDATE",
                (booking_id, customer_id, driver_id))
            row = cursor.fetchone()
            if row is None:
                raise DatabaseError("Booking not found for this customer and driver.")
            if row["booking_status"] != "Completed":
                raise DatabaseError("Only completed bookings can be rated.")
            cursor.execute(
                "INSERT INTO ratings (booking_id, customer_id, driver_id, rating_value, feedback) "
                "VALUES (%s, %s, %s, %s, %s)",
                (booking_id, customer_id, driver_id, rating_value, feedback or None))
            return cursor.lastrowid

    @staticmethod
    def exists_for_booking(booking_id):
        return Database.fetch_one(
            "SELECT 1 AS found FROM ratings WHERE booking_id = %s", (booking_id,)) is not None

    @staticmethod
    def get_all(search=""):
        """Every rating with customer and driver names (admin 'View Ratings')."""
        sql = """
            SELECT r.rating_id, r.booking_id, cu.full_name AS customer_name,
                   dr.full_name AS driver_name, r.rating_value, r.feedback, r.created_at
            FROM ratings r
            JOIN customers cu ON cu.customer_id = r.customer_id
            JOIN drivers dr ON dr.driver_id = r.driver_id"""
        params = []
        if search.strip():
            sql += (" WHERE (cu.full_name LIKE %s OR dr.full_name LIKE %s"
                    " OR CAST(r.booking_id AS CHAR) LIKE %s)")
            params = [like_pattern(search)] * 3
        return Database.fetch_all(sql + " ORDER BY r.created_at DESC, r.rating_id DESC",
                                  tuple(params))

    @staticmethod
    def list_for_driver(driver_id):
        return Database.fetch_all(
            "SELECT r.rating_id, r.booking_id, cu.full_name AS customer_name, "
            "r.rating_value, r.feedback, r.created_at FROM ratings r "
            "JOIN customers cu ON cu.customer_id = r.customer_id "
            "WHERE r.driver_id = %s ORDER BY r.created_at DESC, r.rating_id DESC", (driver_id,))

    @staticmethod
    def driver_summary(driver_id):
        """{'avg_rating': 4.5, 'rating_count': 2} (0 / 0 when the driver has no ratings)."""
        return _clean(Database.fetch_one(
            "SELECT COALESCE(ROUND(AVG(rating_value), 1), 0) AS avg_rating, "
            "COUNT(*) AS rating_count FROM ratings WHERE driver_id = %s", (driver_id,)))

    @staticmethod
    def driver_averages():
        """Average rating and rating count of every active driver (best first)."""
        rows = Database.fetch_all(
            "SELECT d.driver_id, d.full_name, "
            "COALESCE(ROUND(AVG(r.rating_value), 1), 0) AS avg_rating, "
            "COUNT(r.rating_id) AS rating_count "
            "FROM drivers d JOIN users u ON u.user_id = d.user_id "
            "LEFT JOIN ratings r ON r.driver_id = d.driver_id WHERE u.is_active = 1 "
            "GROUP BY d.driver_id, d.full_name ORDER BY avg_rating DESC, d.full_name")
        return [_clean(r) for r in rows]
