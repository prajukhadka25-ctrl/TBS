"""Date / time helpers shared by validators, models and controllers.

MySQL returns DATE as datetime.date and TIME as datetime.timedelta, while forms
give plain strings. These helpers convert everything to one consistent format:
dates 'YYYY-MM-DD' and times 24-hour 'HH:MM'.
"""
from datetime import date, datetime, time as dt_time, timedelta

from utils.config import AppConfig

DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value).strip(), DATE_FORMAT).date()


def parse_time(value):
    if isinstance(value, datetime):
        return value.time().replace(second=0, microsecond=0)
    if isinstance(value, dt_time):
        return value.replace(second=0, microsecond=0)
    if isinstance(value, timedelta):                       # what MySQL TIME gives back
        return (datetime.min + value).time().replace(second=0, microsecond=0)
    text = str(value).strip()
    for fmt in (TIME_FORMAT, "%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    raise ValueError(f"Invalid time: {value!r}")


def to_date_str(value):
    return parse_date(value).strftime(DATE_FORMAT)


def to_time_str(value):
    return parse_time(value).strftime(TIME_FORMAT)


def trip_window(date_value, time_value):
    """(start, end) of a booking: it starts at the booked time and lasts
    AppConfig.TRIP_DURATION_MINUTES."""
    start = datetime.combine(parse_date(date_value), parse_time(time_value))
    return start, start + timedelta(minutes=AppConfig.TRIP_DURATION_MINUTES)


def windows_overlap(start_a, end_a, start_b, end_b):
    """Two time windows overlap when each one starts before the other ends."""
    return start_a < end_b and end_a > start_b


def is_in_future(date_value, time_value):
    return datetime.combine(parse_date(date_value), parse_time(time_value)) > datetime.now()
