"""The discount criterion (FR-2.1)."""

from dataclasses import dataclass
from decimal import Decimal

from trip_evaluator.domain._checks import require_percentage
from trip_evaluator.domain.criteria.framework import (
    ACCEPTED,
    REJECTED,
    CatalogQueryHint,
    Criterion,
    Verdict,
)
from trip_evaluator.domain.entities import Departure


@dataclass(frozen=True, slots=True)
class MinDiscount(Criterion[Departure]):
    """Keeps departures discounted by at least `min_percent`, inclusive.

    A departure without a discount never matches, even with a 0% minimum.

    Attributes:
        min_percent: The smallest discount accepted, from 0 to 100.
    """

    min_percent: Decimal

    def __post_init__(self) -> None:
        """Reject a minimum outside 0-100."""
        require_percentage(self.min_percent, "min_percent")

    def evaluate(self, subject: Departure) -> Verdict:
        """Keep the departure if its discount is above 0 and at least the minimum."""
        discount = subject.discount
        if discount is None or discount.value <= 0 or discount.value < self.min_percent:
            return REJECTED
        return ACCEPTED

    def hint(self) -> CatalogQueryHint:
        """Only discounted departures can match."""
        return CatalogQueryHint(discounted_only=True)
