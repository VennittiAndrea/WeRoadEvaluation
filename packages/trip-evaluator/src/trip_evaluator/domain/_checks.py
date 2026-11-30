"""Runtime guards for values that arrive from outside the type checker's view."""

from decimal import Decimal


def require_decimal(value: object, name: str) -> None:
    """Raise `TypeError` unless `value` is a `Decimal` (floats never carry money)."""
    if not isinstance(value, Decimal):
        msg = f"{name} must be a Decimal, not {type(value).__name__}"
        raise TypeError(msg)
