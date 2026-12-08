"""CONTROLLER - login and customer registration."""
from controllers.base_controller import handle_errors
from models.customer_model import CustomerModel
from models.driver_model import DriverModel
from models.user_model import UserModel
from utils.result import Result
from utils.security import hash_password, verify_password
from utils.validators import (clean_text, first_error, normalize_phone, validate_address,
                              validate_email, validate_full_name, validate_password,
                              validate_password_match, validate_phone, validate_username)


class AuthController:
    @handle_errors
    def login(self, username, password):
        """Check username + password and the account's role.
        On success data is a 'session' dict: user_id, username, role, name, profile_id
        (profile_id = customer_id / driver_id, None for the admin)."""
        username = (username or "").strip()
        if not username or not password:
            return Result.failure("Please enter both your username and password.")

        account = UserModel.get_by_username(username)
        # One generic message for "no such user" and "wrong password" (does not reveal which).
        if account is None or not verify_password(password, account["password_hash"]):
            return Result.failure("Incorrect username or password.")
        if not account["is_active"]:
            return Result.failure("This account has been deactivated. Please contact the administrator.")

        role = account["role"]
        if role == "customer":
            profile = CustomerModel.get_by_user_id(account["user_id"])
            name, profile_id = (profile["full_name"], profile["customer_id"]) if profile else (None, None)
        elif role == "driver":
            profile = DriverModel.get_by_user_id(account["user_id"])
            name, profile_id = (profile["full_name"], profile["driver_id"]) if profile else (None, None)
        else:
            profile, name, profile_id = True, "Administrator", None
        if not profile:
            return Result.failure("This account has no profile. Please contact the administrator.")

        session = {"user_id": account["user_id"], "username": account["username"],
                   "role": role, "name": name, "profile_id": profile_id}
        return Result.success(f"Welcome, {name}!", session)

    @handle_errors
    def register(self, full_name, username, password, confirm, address, phone, email):
        """Public registration - always creates a CUSTOMER account."""
        error = first_error(
            validate_full_name(full_name), validate_username(username),
            validate_password(password), validate_password_match(password, confirm),
            validate_address(address), validate_phone(phone), validate_email(email))
        if error:
            return Result.failure(error)

        username, email = username.strip(), email.strip().lower()
        if UserModel.username_exists(username):
            return Result.failure("This username is already taken. Please choose another one.")
        if CustomerModel.email_exists(email):
            return Result.failure("This email address is already registered.")

        CustomerModel.register(username, hash_password(password), clean_text(full_name),
                               clean_text(address), normalize_phone(phone), email)
        return Result.success("Your account has been created. You can log in now.")
