"""Runtime guards for values that arrive from outside the type checker's view."""

import re
from collections.abc import Iterable
from datetime import date, datetime, time
from decimal import Decimal

_NO_PERCENT = Decimal(0)
_FULL_PERCENT = Decimal(100)


def require_decimal(value: object, name: str) -> Decimal:
    """Return `value`, raising `TypeError` unless it is a `Decimal` (floats never carry money)."""
    if not isinstance(value, Decimal):
        msg = f"{name} must be a Decimal, not {type(value).__name__}"
        raise TypeError(msg)
    return value


def is_percentage(value: Decimal) -> bool:
    """Return whether `value` is finite and from 0 to 100 inclusive."""
    return value.is_finite() and _NO_PERCENT <= value <= _FULL_PERCENT


def require_percentage(value: object, name: str) -> None:
    """Raise unless `value` is a `Decimal` from 0 to 100 inclusive."""
    percent = require_decimal(value, name)
    if not is_percentage(percent):
        msg = f"{name} must be between 0 and 100, got {percent}"
        raise ValueError(msg)


def require_instance(value: object, kinds: tuple[type, ...], name: str) -> None:
    """Raise `TypeError` unless `value` is an instance of one of `kinds`.

    Composed fields are checked so that a wrongly built value fails where it is
    built, not later where it is used.
    """
    if not isinstance(value, kinds):
        names = ["None" if kind is type(None) else kind.__name__ for kind in kinds]
        expected = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"
        msg = f"{name} must be {expected}, not {type(value).__name__}"
        raise TypeError(msg)


def require_members(values: Iterable[object], kind: type, name: str) -> None:
    """Raise `TypeError` unless every element of `values` is a `kind`."""
    for value in values:
        if not isinstance(value, kind):
            msg = f"{name} must hold {kind.__name__} values, got {value!r}"
            raise TypeError(msg)


def require_bool(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is a `bool`."""
    if not isinstance(value, bool):
        msg = f"{name} must be a bool, not {type(value).__name__}"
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


def require_str(value: object, name: str) -> str:
    """Return `value`, raising `TypeError` unless it is a `str`."""
    if not isinstance(value, str):
        msg = f"{name} must be a str, not {type(value).__name__}"
        raise TypeError(msg)
    return value


def require_text(value: object, name: str) -> None:
    """Raise unless `value` is a `str` with at least one visible character."""
    if not require_str(value, name).strip():
        msg = f"{name} must not be blank"
        raise ValueError(msg)


def require_match(pattern: re.Pattern[str], value: object, name: str, expected: str) -> None:
    """Raise unless `value` is a `str` matching `pattern` in full.

    `expected` describes the accepted form in the error message.
    """
    if pattern.fullmatch(require_str(value, name)) is None:
        msg = f"{name} must be {expected}, got {value!r}"
        raise ValueError(msg)
