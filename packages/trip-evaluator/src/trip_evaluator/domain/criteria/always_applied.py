"""The rules applied to every selection, whatever the optional criteria."""

from dataclasses import dataclass

from trip_evaluator.domain._checks import require_instance, require_members
from trip_evaluator.domain.criteria.framework import ACCEPTED, REJECTED, Criterion, Verdict
from trip_evaluator.domain.diagnostics import RunWarning, Stage
from trip_evaluator.domain.entities import Departure, Traveller
from trip_evaluator.domain.values import SalesStatus, Unrecognized
from trip_evaluator.domain.vocabulary import AGE_BRACKET, SALES_STATUS

DEFAULT_BOOKABLE_STATUSES = frozenset(
    {SalesStatus.PLANNED, SalesStatus.CONFIRMED, SalesStatus.ALMOST_FULL}
)
"""Every status but `WAITING_LIST`, where a traveller can only join the queue."""


def _kept_unrecognized(departure: Departure, what: str, value: Unrecognized) -> Verdict:
    warning = RunWarning(
        Stage.SELECTION,
        departure.id,
        f"{what} {value.raw!r} not recognised: kept, check it on weroad.it",
    )
    return Verdict(matched=True, warnings=(warning,))


@dataclass(frozen=True, slots=True)
class AgeFits(Criterion[Departure]):
    """Keeps departures whose age bracket contains the traveller's age (FR-2.9).

    A departure without a bracket is open to all ages. A bracket in a form not
    recognised is kept with a warning, so a new WeRoad bracket is noticed.

    Attributes:
        traveller: The person the evaluation is for.
    """

    traveller: Traveller

    def evaluate(self, subject: Departure) -> Verdict:
        """Keep the departure if the traveller's age fits its bracket."""
        bracket = subject.age_bracket
        if bracket is None:
            return ACCEPTED
        if isinstance(bracket, Unrecognized):
            return _kept_unrecognized(subject, AGE_BRACKET, bracket)
        return ACCEPTED if bracket.contains(self.traveller.age) else REJECTED


@dataclass(frozen=True, slots=True)
class BookableStatus(Criterion[Departure]):
    """Keeps departures whose sales status is in the include-list (FR-1.2).

    A status not recognised is kept with a warning, so a new WeRoad status is
    noticed rather than silently dropped.

    Attributes:
        include: The statuses that count as bookable.
    """

    include: frozenset[SalesStatus] = DEFAULT_BOOKABLE_STATUSES

    def __post_init__(self) -> None:
        """Reject anything but a non-empty frozenset of sales statuses."""
        require_instance(self.include, (frozenset,), "include")
        require_members(self.include, SalesStatus, "include")
        if not self.include:
            msg = "include must name at least one sales status"
            raise ValueError(msg)

    def evaluate(self, subject: Departure) -> Verdict:
        """Keep the departure if its status is included."""
        status = subject.sales_status
        if isinstance(status, Unrecognized):
            return _kept_unrecognized(subject, SALES_STATUS, status)
        return ACCEPTED if status in self.include else REJECTED
