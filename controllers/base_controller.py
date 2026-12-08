"""Shared controller pieces.

handle_errors : decorator that turns any database problem (or unexpected bug) into a
                Result.failure(...) so the GUI shows a friendly message instead of crashing.
BaseController: every role controller checks that the logged-in session really has
                the right role - a customer can never get an AdminController.
"""
import functools
import traceback

from database.connection import DatabaseError
from utils.result import Result


def handle_errors(method):
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except DatabaseError as error:
            return Result.failure(str(error))
        except Exception:                                   # a bug: log it, keep the app alive
            traceback.print_exc()
            return Result.failure("Something went wrong. Please try again. "
                                  "If it keeps happening, contact the administrator.")
    return wrapper
    


class BaseController:
    ROLE = None

    def __init__(self, session):
        if not session or session.get("role") != self.ROLE:
            raise PermissionError(f"This area is only for {self.ROLE} accounts.")
        self.session = session
