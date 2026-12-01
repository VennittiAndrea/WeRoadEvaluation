"""Values WeRoad sends that this version does not know (FR-1.2, FR-2.9).

The rules keep such a departure with a warning, but a departure another rule
rejects would hide the new value. The tally sees every listed departure, before
any rule, so the run summary always names it.
"""

from collections import Counter
from dataclasses import dataclass

from trip_evaluator.domain.diagnostics import RunWarning, Stage
from trip_evaluator.domain.entities import Departure
from trip_evaluator.domain.values import Unrecognized

SALES_STATUS = "sales status"
AGE_BRACKET = "age bracket"
CATALOGUE = "catalogue"
"""The subject of a warning about the catalogue as a whole."""


@dataclass(frozen=True, slots=True, order=True)
class UnrecognizedValue:
    """One value of one field that the domain does not know.

    Attributes:
        field: The field, as named in the report (`sales status`).
        raw: The value exactly as WeRoad sent it.
    """

    field: str
    raw: str


def unrecognized_values(departure: Departure) -> tuple[UnrecognizedValue, ...]:
    """Return the departure's fields whose value the domain does not know."""
    found: list[UnrecognizedValue] = []
    if isinstance(departure.sales_status, Unrecognized):
        found.append(UnrecognizedValue(SALES_STATUS, departure.sales_status.raw))
    if isinstance(departure.age_bracket, Unrecognized):
        found.append(UnrecognizedValue(AGE_BRACKET, departure.age_bracket.raw))
    return tuple(found)


class VocabularyTally:
    """Counts unknown values over a run, whatever the rules decide."""

    __slots__ = ("_counts",)

    def __init__(self) -> None:
        """Start with nothing counted."""
        self._counts: Counter[UnrecognizedValue] = Counter()

    def record(self, departure: Departure) -> None:
        """Count the unknown values of one listed departure."""
        self._counts.update(unrecognized_values(departure))

    def warnings(self) -> tuple[RunWarning, ...]:
        """Return one warning per unknown value, sorted by field then value."""
        return tuple(
            RunWarning(
                Stage.SELECTION,
                CATALOGUE,
                f"WeRoad sent {value.field} {value.raw!r} on {count} "
                f"{'departure' if count == 1 else 'departures'}, "
                "which this version does not know",
            )
            for value, count in sorted(self._counts.items())
        )
