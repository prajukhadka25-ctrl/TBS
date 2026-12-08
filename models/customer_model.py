"""MODEL - customer profiles (`customers` table + their `users` account)."""
from database.connection import Database, like_pattern


class CustomerModel:
    _SELECT = """
        SELECT c.customer_id, c.user_id, u.username, c.full_name, c.address,
               c.phone_number, c.email, u.created_at
        FROM customers c
        JOIN users u ON u.user_id = c.user_id"""

    @staticmethod
    def register(username, password_hash, full_name, address, phone_number, email):
        """Create the login account AND the profile in ONE transaction
        (if the second insert fails, the first is rolled back). Returns customer_id.
        Duplicate username / email raise DuplicateEntryError."""
        with Database.transaction() as cursor:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'customer')",
                (username, password_hash))
            user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO customers (user_id, full_name, address, phone_number, email) "
                "VALUES (%s, %s, %s, %s, %s)",
                (user_id, full_name, address, phone_number, email))
            return cursor.lastrowid

    @staticmethod
    def get_by_user_id(user_id):
        return Database.fetch_one(CustomerModel._SELECT + " WHERE c.user_id = %s", (user_id,))

    @staticmethod
    def get_by_id(customer_id):
        return Database.fetch_one(CustomerModel._SELECT + " WHERE c.customer_id = %s", (customer_id,))

    @staticmethod
    def email_exists(email, exclude_customer_id=None):
        sql, params = "SELECT 1 AS found FROM customers WHERE email = %s", [email]
        if exclude_customer_id is not None:
            sql += " AND customer_id <> %s"
            params.append(exclude_customer_id)
        return Database.fetch_one(sql, tuple(params)) is not None

    @staticmethod
    def get_all(search=""):
        """All customers with their number of bookings (admin 'Manage Customers')."""
        sql = """
            SELECT c.customer_id, c.user_id, u.username, c.full_name, c.address,
                   c.phone_number, c.email, u.created_at,
                   COUNT(b.booking_id) AS total_bookings
            FROM customers c
            JOIN users u ON u.user_id = c.user_id
            LEFT JOIN bookings b ON b.customer_id = c.customer_id"""
        params = []
        if search.strip():
            sql += (" WHERE (c.full_name LIKE %s OR u.username LIKE %s OR c.email LIKE %s"
                    " OR c.phone_number LIKE %s)")
            params = [like_pattern(search)] * 4
        sql += (" GROUP BY c.customer_id, c.user_id, u.username, c.full_name, c.address,"
                " c.phone_number, c.email, u.created_at ORDER BY c.full_name")
        return Database.fetch_all(sql, tuple(params))

    @staticmethod
    def count_all():
        return Database.fetch_one("SELECT COUNT(*) AS n FROM customers")["n"]
