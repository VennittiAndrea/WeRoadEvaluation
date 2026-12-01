"""Text forms of domain numbers."""

from decimal import Decimal


def plain_decimal(value: Decimal) -> str:
    """Format without exponent notation or a negative zero (`1E+3` -> `1000`, `-0` -> `0`)."""
    return format(abs(value) if value.is_zero() else value, "f")
