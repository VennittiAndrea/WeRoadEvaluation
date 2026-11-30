"""The optional criteria, keyed by their section name under `criteria:` (FR-2.8, FR-6.1).

Each entry builds its criterion from the section's keys, so adding a criterion
means one new class and one entry here. Departure and trip criteria are kept
apart because they run at different points of the selection.
"""

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Final

from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.framework import Criterion
from trip_evaluator.domain.entities import Departure, Trip

DEPARTURE_CRITERIA: Final[Mapping[str, Callable[..., Criterion[Departure]]]] = MappingProxyType(
    {"discount": MinDiscount}
)
"""Criteria judged on the catalogue listing, before trip details are fetched."""

TRIP_CRITERIA: Final[Mapping[str, Callable[..., Criterion[Trip]]]] = MappingProxyType({})
"""Criteria that need the trip details."""
