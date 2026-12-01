"""Percentages, such as a departure's discount."""

from dataclasses import dataclass
from decimal import Decimal

from trip_evaluator.domain._checks import require_percentage
from trip_evaluator.domain._format import plain_decimal


@dataclass(frozen=True, slots=True, order=True)
class Percentage:
    """A percentage from 0 to 100 inclusive, kept exact as a `Decimal`.

    Attributes:
        value: The percentage, 12.5 meaning 12.5%.
    """

    value: Decimal

    def __post_init__(self) -> None:
        """Reject floats and values outside 0-100."""
        require_percentage(self.value, "percentage")

    def __str__(self) -> str:
        """Format as `12.5%`."""
        return f"{plain_decimal(self.value)}%"
