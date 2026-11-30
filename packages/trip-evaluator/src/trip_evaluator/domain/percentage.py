"""Percentages, such as a departure's discount."""

from dataclasses import dataclass
from decimal import Decimal

from trip_evaluator.domain._checks import require_decimal

_MIN = Decimal(0)
_MAX = Decimal(100)


@dataclass(frozen=True, slots=True, order=True)
class Percentage:
    """A percentage from 0 to 100 inclusive, kept exact as a `Decimal`.

    Attributes:
        value: The percentage, 12.5 meaning 12.5%.
    """

    value: Decimal

    def __post_init__(self) -> None:
        """Reject floats and values outside 0-100."""
        require_decimal(self.value, "percentage")
        if not (self.value.is_finite() and _MIN <= self.value <= _MAX):
            msg = f"percentage must be between 0 and 100, got {self.value}"
            raise ValueError(msg)

    def __str__(self) -> str:
        """Format as `12.5%`."""
        return f"{self.value}%"
