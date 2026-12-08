"""Result - what every controller method returns to a view.

    ok       True / False
    message  text the view may show to the user (success text or error reason)
    data     optional payload (a dict, a list of dicts ...)

Because controllers catch database errors and turn them into Result.failure(...),
views never need try/except and never see raw database exceptions."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Result:
    ok: bool
    message: str = ""
    data: Any = None

    @classmethod
    def success(cls, message="", data=None):
        return cls(True, message, data)

    @classmethod
    def failure(cls, message):
        return cls(False, message, None)
