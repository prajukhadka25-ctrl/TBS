"""Central configuration.

Settings are read from environment variables, or from a local ".env" file placed
next to main.py (see .env.example). No real passwords are stored in source code.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_WARNINGS = []          # shown to the user at start-up if a setting was invalid


def _load_env_file(path):
    """Tiny .env reader (KEY=value lines). Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _env_int(name, default):
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        CONFIG_WARNINGS.append(f"{name} must be a whole number (got '{raw}'). Using {default}.")
        return default


_load_env_file(BASE_DIR / ".env")


class DatabaseConfig:
    """MySQL connection settings."""
    HOST = os.environ.get("TAXI_DB_HOST", "localhost")
    PORT = _env_int("TAXI_DB_PORT", 3306)            # change if your MySQL uses another port
    USER = os.environ.get("TAXI_DB_USER", "root")
    PASSWORD = os.environ.get("TAXI_DB_PASSWORD", "")
    NAME = os.environ.get("TAXI_DB_NAME", "taxi_booking")
    CONNECT_TIMEOUT = 5                               # seconds


class AppConfig:
    """Application-wide rules."""
    APP_TITLE = "Golden Cab - Taxi Booking System"
    WINDOW_SIZE = "1280x760"
    MIN_WINDOW_SIZE = (1100, 680)

    # The assignment does not give a trip length, so every booking is assumed to
    # occupy its driver for this many minutes. Two bookings of the same driver
    # may not overlap this window. Change it in .env (TAXI_TRIP_DURATION_MINUTES).
    TRIP_DURATION_MINUTES = max(1, _env_int("TAXI_TRIP_DURATION_MINUTES", 60))

    MAX_BOOKING_DAYS_AHEAD = 365
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_MAX_LENGTH = 64
    PBKDF2_ITERATIONS = 260_000
