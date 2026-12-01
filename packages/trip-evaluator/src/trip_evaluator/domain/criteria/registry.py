"""The criteria, keyed by their section name under `criteria:` (FR-2.8, FR-6.1).

Adding a criterion means one new class and one entry here. Departure and trip
criteria are kept apart because they run at different points of the selection.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from trip_evaluator.domain.criteria.always_applied import BookableStatus
from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.sections import (
    CriterionEntry,
    Parameter,
    percentage,
    sales_statuses,
)
from trip_evaluator.domain.entities import Departure, Trip

DEPARTURE_CRITERIA: Final[Mapping[str, CriterionEntry[Departure]]] = MappingProxyType(
    {"discount": CriterionEntry(MinDiscount, {"min_percent": Parameter(percentage)})}
)
"""Optional criteria judged on the catalogue listing, before trip details are fetched."""

TRIP_CRITERIA: Final[Mapping[str, CriterionEntry[Trip]]] = MappingProxyType({})
"""Optional criteria that need the trip details."""

ALWAYS_APPLIED_CRITERIA: Final[Mapping[str, CriterionEntry[Departure]]] = MappingProxyType(
    {
        "sales_status": CriterionEntry(
            BookableStatus, {"include": Parameter(sales_statuses, required=False)}
        )
    }
)
"""Criteria applied to every selection: built from their section, or from `{}` without one."""
