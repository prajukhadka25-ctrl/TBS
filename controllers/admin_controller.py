"""CONTROLLER - everything the administrator can do."""
from controllers.base_controller import BaseController, handle_errors
from models.booking_model import BookingModel
from models.customer_model import CustomerModel
from models.driver_model import DriverModel
from models.rating_model import RatingModel
from models.user_model import UserModel
from utils.result import Result
from utils.security import hash_password
from utils.validators import (clean_text, first_error, normalize_phone, validate_full_name,
                              validate_license_number, validate_password, validate_phone,
                              validate_username)


class AdminController(BaseController):
    ROLE = "admin"

    # ---------------------------------------------------------------- dashboard
    @handle_errors
    def summary(self):
        bookings = BookingModel.count_by_status()
        drivers = DriverModel.count_by_status()
        return Result.success(data={
            "total_customers": CustomerModel.count_all(),
            "total_drivers": drivers["Total"],
            "total_bookings": bookings["Total"],
            "pending_bookings": bookings["Pending"],
            "completed_bookings": bookings["Completed"],
            "available_drivers": drivers["Available"],
            "assigned_drivers": drivers["Assigned"],
            "unavailable_drivers": drivers["Not Available"],
        })

    # ---------------------------------------------------------------- bookings
    @handle_errors
    def bookings(self, search="", status="All"):
        return Result.success(data=BookingModel.list_all(search, status))

    @handle_errors
    def assignable_drivers(self, booking_id):
        """Every active driver, labelled for this booking's date and time:
        free=True only if the driver is not 'Not Available' and has no overlapping trip."""
        booking = BookingModel.get_by_id(booking_id)
        if booking is None:
            return Result.failure("Booking not found.")
        if booking["booking_status"] != "Pending":
            return Result.failure("Only Pending bookings can be assigned.")
        rows = []
        for driver in DriverModel.get_all():
            row = dict(driver)
            if driver["availability_status"] == "Not Available":
                row["free"], row["note"] = False, "Marked Not Available"
            else:
                clash = BookingModel.find_driver_conflict(
                    driver["driver_id"], booking["booking_date"], booking["booking_time"])
                if clash:
                    row["free"] = False
                    row["note"] = f"Clashes with booking #{clash['booking_id']} ({clash['booking_time']})"
                else:
                    row["free"], row["note"] = True, "Free"
            rows.append(row)
        rows.sort(key=lambda r: (not r["free"], r["full_name"]))
        return Result.success(data=rows)

    @handle_errors
    def assign_driver(self, booking_id, driver_id):
        driver_name = BookingModel.assign_driver(booking_id, driver_id)   # all rules checked inside
        return Result.success(f"{driver_name} has been assigned to booking #{booking_id}.")

    # ---------------------------------------------------------------- drivers
    @handle_errors
    def drivers(self, search=""):
        return Result.success(data=DriverModel.get_all(search))

    @handle_errors
    def add_driver(self, full_name, username, password, phone, license_number):
        error = first_error(validate_full_name(full_name), validate_username(username),
                            validate_password(password), validate_phone(phone),
                            validate_license_number(license_number))
        if error:
            return Result.failure(error)
        username, license_number = username.strip(), license_number.strip().upper()
        if UserModel.username_exists(username):
            return Result.failure("This username is already taken.")
        if DriverModel.license_exists(license_number):
            return Result.failure("This license number is already registered.")
        DriverModel.create(username, hash_password(password), clean_text(full_name),
                           normalize_phone(phone), license_number)
        return Result.success(f"Driver {clean_text(full_name)} has been registered.")

    @handle_errors
    def update_driver(self, driver_id, full_name, phone, license_number, password, availability):
        driver = DriverModel.get_by_id(driver_id)
        if driver is None:
            return Result.failure("Driver not found.")
        checks = [validate_full_name(full_name), validate_phone(phone),
                  validate_license_number(license_number)]
        if password:                                   # empty = keep the old password
            checks.append(validate_password(password))
        error = first_error(*checks)
        if error:
            return Result.failure(error)
        license_number = license_number.strip().upper()
        if DriverModel.license_exists(license_number, exclude_driver_id=driver_id):
            return Result.failure("This license number belongs to another driver.")

        DriverModel.update(driver_id, clean_text(full_name), normalize_phone(phone), license_number,
                           hash_password(password) if password else None)
        # Availability: only a manual 'Not Available' <-> 'Available' switch is allowed.
        # 'Assigned' is automatic and is never set by hand.
        current = driver["availability_status"]
        if availability == "Not Available" and current != "Not Available":
            DriverModel.set_availability(driver_id, "Not Available")
        elif availability == "Available" and current == "Not Available":
            DriverModel.set_availability(driver_id, "Available")
        return Result.success("Driver information updated.")

    @handle_errors
    def remove_driver(self, driver_id):
        outcome = DriverModel.remove(driver_id)       # refuses when the driver has active trips
        if outcome == "deactivated":
            return Result.success("The driver has booking or rating history, so the account was "
                                  "deactivated (login blocked) and the history was kept.")
        return Result.success("The driver was removed.")

    # ---------------------------------------------------------------- customers / ratings
    @handle_errors
    def customers(self, search=""):
        return Result.success(data=CustomerModel.get_all(search))

    @handle_errors
    def ratings(self, search=""):
        return Result.success(data=RatingModel.get_all(search))

    @handle_errors
    def driver_averages(self):
        return Result.success(data=RatingModel.driver_averages())
