"""Create an administrator account safely.

    python create_admin.py

The password is typed hidden, is never stored in plain text (PBKDF2 hash only) and is
never written in any file. Run this from a real terminal (VS Code: Terminal > New Terminal).
"""
import getpass
import sys

from database.connection import Database, DatabaseError
from models.user_model import UserModel
from utils.security import hash_password
from utils.validators import first_error, validate_password, validate_password_match, validate_username


def ask_username():
    while True:
        username = input("Admin username: ").strip()
        error = validate_username(username)
        if error:
            print(f"  {error}")
        elif UserModel.username_exists(username):
            print("  That username already exists.")
        else:
            return username


def ask_password():
    while True:
        password = getpass.getpass("Admin password (hidden): ")
        confirm = getpass.getpass("Repeat password: ")
        error = first_error(validate_password(password), validate_password_match(password, confirm))
        if error:
            print(f"  {error}")
        else:
            return password


def main():
    connected, message = Database.test_connection()
    if not connected:
        print(f"Cannot continue: {message}")
        sys.exit(1)
    try:
        existing = UserModel.count_admins()
        if existing and input(f"{existing} administrator account(s) already exist. "
                              "Create another one? (y/N): ").strip().lower() != "y":
            print("Nothing changed.")
            return
        username = ask_username()
        password = ask_password()
        UserModel.create_admin(username, hash_password(password))
    except DatabaseError as error:
        print(f"Could not create the administrator: {error}")
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        sys.exit(1)
    print(f"Administrator '{username}' created. Run  python main.py  and log in.")


if __name__ == "__main__":
    main()
