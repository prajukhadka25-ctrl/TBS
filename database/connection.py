"""The ONLY place that talks to MySQL. Models call these helpers and never open
connections themselves. Every query must use %s placeholders (parameterized SQL).

Note: MySQL TIME columns come back as datetime.timedelta and DATE as
datetime.date - use utils/datetime_utils.py to convert them.
"""
from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error

from utils.config import DatabaseConfig


class DatabaseError(Exception):
    """Any database problem. The message is safe to show to the user."""


class DuplicateEntryError(DatabaseError):
    """A UNIQUE rule was broken (duplicate username, email, license, rating...)."""


class IntegrityViolationError(DatabaseError):
    """A foreign-key or CHECK rule was broken."""


_DUPLICATE_MESSAGES = (
    ("username", "This username is already taken."),
    ("email", "This email address is already registered."),
    ("license", "This license number is already registered."),
    ("ratings", "This booking has already been rated."),
)


def _translate(error):
    """Convert a raw mysql.connector error into one of our friendly errors."""
    errno = getattr(error, "errno", None)
    text = str(getattr(error, "msg", error))
    cfg = DatabaseConfig

    if errno == 1062:                                            # duplicate entry
        lowered = text.lower()
        for keyword, message in _DUPLICATE_MESSAGES:
            if keyword in lowered:
                return DuplicateEntryError(message)
        return DuplicateEntryError("That record already exists.")
    if errno in (1451, 1452):                                    # foreign key
        return IntegrityViolationError(
            "This record is linked to other records, so the change is not allowed.")
    if errno in (3819, 4025):                                    # CHECK constraint
        return IntegrityViolationError("The data breaks a database rule and was not saved.")
    if errno == 1045:
        return DatabaseError("MySQL refused the username or password. "
                             "Check TAXI_DB_USER and TAXI_DB_PASSWORD in your .env file.")
    if errno == 1049:
        return DatabaseError(f"Database '{cfg.NAME}' does not exist. "
                             "Run database/schema.sql in DBeaver first.")
    if errno == 1146:
        return DatabaseError("A table is missing. Run database/schema.sql in DBeaver first.")
    if errno in (2003, 2002, 2013):
        return DatabaseError(f"Cannot reach MySQL at {cfg.HOST}:{cfg.PORT}. "
                             "Is the MySQL server running and is the port correct?")
    return DatabaseError(f"Database error: {text}")


def like_pattern(term):
    """Turn a search-box text into a safe LIKE pattern: 'a%b' is searched literally."""
    escaped = str(term).strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class Database:
    """Static helpers - no state, so models can call them directly."""

    @staticmethod
    def connect(with_database=True):
        """Open a connection. with_database=False is used only by setup_database.py,
        because the database does not exist yet on the very first run."""
        settings = dict(
            host=DatabaseConfig.HOST,
            port=DatabaseConfig.PORT,
            user=DatabaseConfig.USER,
            password=DatabaseConfig.PASSWORD,
            charset="utf8mb4",
            connection_timeout=DatabaseConfig.CONNECT_TIMEOUT,
            autocommit=False,
        )
        if with_database:
            settings["database"] = DatabaseConfig.NAME
        try:
            return mysql.connector.connect(**settings)
        except Error as error:
            raise _translate(error) from error

    @staticmethod
    @contextmanager
    def transaction():
        """with Database.transaction() as cursor: ...

        Everything inside runs as ONE transaction: committed if the block ends
        normally, rolled back completely if anything fails. Use it when several
        updates must succeed together (e.g. assigning a driver). Cursor rows are
        dictionaries. Connection and cursor are always closed."""
        connection = Database.connect()
        cursor = connection.cursor(dictionary=True)
        try:
            yield cursor
            connection.commit()
        except Error as error:
            connection.rollback()
            raise _translate(error) from error
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def fetch_all(sql, params=()):
        """SELECT -> list of dict rows."""
        with Database.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()

    @staticmethod
    def fetch_one(sql, params=()):
        """SELECT -> one dict row, or None."""
        with Database.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    @staticmethod
    def insert(sql, params=()):
        """INSERT -> id of the new row."""
        with Database.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid

    @staticmethod
    def execute(sql, params=()):
        """UPDATE / DELETE -> number of rows changed."""
        with Database.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    @staticmethod
    def run_script(script):
        """Run a .sql script (statements separated by ';', '--' comment lines ignored).
        Used by setup_database.py to create the database and tables."""
        lines = [line for line in script.splitlines() if not line.strip().startswith("--")]
        statements = [part.strip() for part in "\n".join(lines).split(";") if part.strip()]
        connection = Database.connect(with_database=False)
        cursor = connection.cursor()
        try:
            for statement in statements:
                cursor.execute(statement)
            connection.commit()
        except Error as error:
            connection.rollback()
            raise _translate(error) from error
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def test_connection():
        """(True, 'Connected') or (False, friendly error message)."""
        try:
            Database.connect().close()
            return True, "Connected to MySQL."
        except DatabaseError as error:
            return False, str(error)
