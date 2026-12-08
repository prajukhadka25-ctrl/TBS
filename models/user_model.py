"""MODEL - the `users` table (login accounts). No GUI code, no validation:
controllers validate first, models only run SQL."""
from database.connection import Database


def _clean(row):
    if row is not None:
        row["is_active"] = bool(row["is_active"])
    return row


class UserModel:
    _COLUMNS = "user_id, username, password_hash, role, is_active, created_at"

    @staticmethod
    def get_by_username(username):
        """Account row (including password_hash) or None. Case-insensitive."""
        return _clean(Database.fetch_one(
            f"SELECT {UserModel._COLUMNS} FROM users WHERE username = %s", (username,)))

    @staticmethod
    def get_by_id(user_id):
        return _clean(Database.fetch_one(
            f"SELECT {UserModel._COLUMNS} FROM users WHERE user_id = %s", (user_id,)))

    @staticmethod
    def username_exists(username):
        return Database.fetch_one(
            "SELECT 1 AS found FROM users WHERE username = %s", (username,)) is not None

    @staticmethod
    def create_admin(username, password_hash):
        """Used only by the create_admin.py setup script (Stage 5)."""
        return Database.insert(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'admin')",
            (username, password_hash))

    @staticmethod
    def count_admins():
        return Database.fetch_one(
            "SELECT COUNT(*) AS n FROM users WHERE role = 'admin'")["n"]

    @staticmethod
    def update_password(user_id, password_hash):
        return Database.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s", (password_hash, user_id))
