"""Input validation. Every validate_* function returns an error message (str)
when the value is invalid, or None when it is valid. Controllers call these, so
the same rules apply no matter which view the data came from."""
import re
from datetime import date, datetime, timedelta

from utils.config import AppConfig
from utils.datetime_utils import is_in_future

USERNAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,19}")
NAME_RE = re.compile(r"[A-Za-z][A-Za-z .'-]{1,49}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
LICENSE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9/-]{4,24}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
TIME_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")

BOOKING_STATUSES = ("Pending", "Assigned", "In Progress", "Completed", "Cancelled")
AVAILABILITY_STATUSES = ("Available", "Assigned", "Not Available")

# Statuses a DRIVER may set (only these moves are allowed)
DRIVER_TRANSITIONS = {
    "Assigned": ("In Progress",),
    "In Progress": ("Completed",),
}


def first_error(*errors):
    """Return the first error message in the list, or None if all are None."""
    return next((e for e in errors if e), None)


def clean_text(value):
    """Trim and collapse repeated spaces: '  A   B ' -> 'A B'."""
    return " ".join(str(value or "").split())


# ---------------------------------------------------------------- accounts
def validate_username(value):
    value = (value or "").strip()
    if not value:
        return "Username is required."
    if not USERNAME_RE.fullmatch(value):
        return ("Username must be 3-20 characters, start with a letter and use only "
                "letters, numbers or underscore (no spaces).")
    return None


def validate_password(value):
    if not value:
        return "Password is required."
    if len(value) < AppConfig.PASSWORD_MIN_LENGTH:
        return f"Password must be at least {AppConfig.PASSWORD_MIN_LENGTH} characters long."
    if len(value) > AppConfig.PASSWORD_MAX_LENGTH:
        return f"Password must be at most {AppConfig.PASSWORD_MAX_LENGTH} characters long."
    if re.search(r"\s", value):
        return "Password cannot contain spaces."
    if not re.search(r"[A-Z]", value):
        return "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", value):
        return "Password must contain at least one lowercase letter."
    if not re.search(r"\d", value):
        return "Password must contain at least one digit."
    if not re.search(r"[^A-Za-z0-9]", value):
        return "Password must contain at least one special character (e.g. @ # $ !)."
    return None


def validate_password_match(password, confirm):
    return None if password == confirm else "Password and confirm password do not match."


# ---------------------------------------------------------------- personal data
def validate_full_name(value):
    value = clean_text(value)
    if not value:
        return "Full name is required."
    if not NAME_RE.fullmatch(value):
        return "Full name must be 2-50 characters (letters, spaces, . ' or - only)."
    return None


def validate_address(value):
    value = clean_text(value)
    if not value:
        return "Address is required."
    if not 5 <= len(value) <= 100:
        return "Address must be between 5 and 100 characters."
    return None


def validate_email(value):
    value = (value or "").strip()
    if not value:
        return "Email address is required."
    if len(value) > 100 or ".." in value or not EMAIL_RE.fullmatch(value):
        return "Enter a valid email address (for example name@example.com)."
    return None


def normalize_phone(value):
    """Return the phone number in one stored format, or None if it is not a
    valid Nepalese number.

    Accepted (spaces, dashes and brackets are ignored; +977 / 977 prefix optional):
      * Mobile   : 10 digits starting 96, 97 or 98     e.g. 9812345678
      * Landline : 0 + area code + number (9 digits)   e.g. 01-4123456, 061-523456
    Stored as 98XXXXXXXX (mobile) or 0XXXXXXXX (landline)."""
    digits = re.sub(r"[\s\-()]", "", value or "")
    if not re.fullmatch(r"\+?\d+", digits):
        return None
    digits = digits.lstrip("+")
    if digits.startswith("977"):
        digits = digits[3:]
        if re.fullmatch(r"[1-9]\d{7}", digits):          # landline written without leading 0
            digits = "0" + digits
    if re.fullmatch(r"9[678]\d{8}", digits) or re.fullmatch(r"0[1-9]\d{7}", digits):
        return digits
    return None


def validate_phone(value):
    if not (value or "").strip():
        return "Phone number is required."
    if normalize_phone(value) is None:
        return ("Enter a valid Nepalese phone number, e.g. 9812345678, +977 9812345678 "
                "or a landline like 01-4123456.")
    return None


def validate_license_number(value):
    value = (value or "").strip().upper()
    if not value:
        return "Driving license number is required."
    if not LICENSE_RE.fullmatch(value):
        return "License number must be 5-25 characters (letters, digits, - or /)."
    return None


# ---------------------------------------------------------------- bookings
def validate_location(value, label="Location"):
    value = clean_text(value)
    if not value:
        return f"{label} is required."
    if not 3 <= len(value) <= 100:
        return f"{label} must be between 3 and 100 characters."
    return None


def validate_locations_differ(pickup, dropoff):
    if clean_text(pickup).lower() == clean_text(dropoff).lower():
        return "Pickup and drop-off locations must be different."
    return None


def validate_booking_date(value):
    value = (value or "").strip()
    if not DATE_RE.fullmatch(value):
        return "Date must be in YYYY-MM-DD format (for example 2026-12-25)."
    try:
        booking_date = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return "That date does not exist in the calendar."
    if booking_date < date.today():
        return "Booking date cannot be in the past."
    if booking_date > date.today() + timedelta(days=AppConfig.MAX_BOOKING_DAYS_AHEAD):
        return f"Bookings can only be made up to {AppConfig.MAX_BOOKING_DAYS_AHEAD} days ahead."
    return None


def validate_booking_time(value):
    value = (value or "").strip()
    if not TIME_RE.fullmatch(value):
        return "Time must be in 24-hour HH:MM format (for example 14:30)."
    return None


def validate_booking_datetime(date_value, time_value):
    """Date + time together. Today is allowed only if the time is still ahead."""
    err = first_error(validate_booking_date(date_value), validate_booking_time(time_value))
    if err:
        return err
    if not is_in_future(date_value.strip(), time_value.strip()):
        return "The booking time has already passed. Choose a time in the future."
    return None


def validate_booking_fields(pickup, dropoff, date_value, time_value):
    """Everything a customer enters when booking or updating a trip."""
    return first_error(
        validate_location(pickup, "Pickup location"),
        validate_location(dropoff, "Drop-off location"),
        validate_locations_differ(pickup, dropoff),
        validate_booking_datetime(date_value, time_value),
    )


def validate_status_transition(current, new, allowed=DRIVER_TRANSITIONS):
    if new not in allowed.get(current, ()):
        options = ", ".join(allowed.get(current, ())) or "none"
        return f"A trip that is '{current}' cannot change to '{new}'. Allowed: {options}."
    return None


# ---------------------------------------------------------------- ratings / drivers
def validate_rating(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return "Please select a star rating from 1 to 5."
    if isinstance(value, float) and value != number:
        return "Rating must be a whole number from 1 to 5."
    if not 1 <= number <= 5:
        return "Rating must be between 1 and 5 stars."
    return None


def validate_feedback(value):
    if len((value or "").strip()) > 500:
        return "Feedback must be 500 characters or fewer."
    return None


def validate_availability(value):
    if value not in AVAILABILITY_STATUSES:
        return "Availability must be Available, Assigned or Not Available."
    return None
