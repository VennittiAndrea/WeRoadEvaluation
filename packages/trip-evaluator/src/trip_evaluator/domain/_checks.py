"""Runtime guards for values that arrive from outside the type checker's view."""

import re
from datetime import date, datetime, time
from decimal import Decimal


def require_decimal(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is a `Decimal` (floats never carry money)."""
    if not isinstance(value, Decimal):
        msg = f"{name} must be a Decimal, not {type(value).__name__}"
        raise TypeError(msg)


def require_int(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is an `int` (a `bool` is not)."""
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{name} must be an int, not {type(value).__name__}"
        raise TypeError(msg)


def require_date(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is a calendar `date` (a `datetime` is not)."""
    if isinstance(value, datetime) or not isinstance(value, date):
        msg = f"{name} must be a date, not {type(value).__name__}"
        raise TypeError(msg)


def require_time(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is a time of day."""
    if not isinstance(value, time):
        msg = f"{name} must be a time, not {type(value).__name__}"
        raise TypeError(msg)


def require_text(value: object, name: str) -> None:
    """Raise unless `value` is a `str` with at least one visible character."""
    if not isinstance(value, str):
        msg = f"{name} must be a str, not {type(value).__name__}"
        raise TypeError(msg)
    if not value.strip():
        msg = f"{name} must not be blank"
        raise ValueError(msg)


def require_match(pattern: re.Pattern[str], value: object, name: str, expected: str) -> None:
    """Raise unless `value` is a `str` matching `pattern` in full.

    `expected` describes the accepted form in the error message.
    """
    if not isinstance(value, str):
        msg = f"{name} must be a str, not {type(value).__name__}"
        raise TypeError(msg)
    if pattern.fullmatch(value) is None:
        msg = f"{name} must be {expected}, got {value!r}"
        raise ValueError(msg)
