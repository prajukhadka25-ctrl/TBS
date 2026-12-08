"""Optional helper: creates the `taxi_booking` database and all tables by running
database/schema.sql from Python. (You can also run schema.sql in DBeaver instead.)

    python setup_database.py
"""
import sys
from pathlib import Path

from database.connection import Database, DatabaseError

SCHEMA = Path(__file__).resolve().parent / "database" / "schema.sql"


def main():
    try:
        Database.run_script(SCHEMA.read_text(encoding="utf-8"))
    except DatabaseError as error:
        print(f"Could not create the database: {error}")
        sys.exit(1)
    print("Database 'taxi_booking' and all tables are ready.")
    print("Next step:  python create_admin.py")


if __name__ == "__main__":
    main()
