"""Selection criteria as composable specifications (FR-2.6 - FR-2.8).

A criterion judges one subject: a `Departure`, from the catalogue listing, or a
`Trip`, from the trip details. Departure criteria can therefore run before any
trip is fetched, and only the trips of the departures they keep are fetched.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import reduce

from trip_evaluator.domain.diagnostics import RunWarning


@dataclass(frozen=True, slots=True)
class CatalogQueryHint:
    """Server-side pre-filters the criteria allow, to download fewer pages.

    A hint only narrows the download. The criteria always re-check every
    departure (FR-2.7), so a server that ignores a hint changes nothing.

    Attributes:
        discounted_only: Only departures with a discount are needed.
    """

    discounted_only: bool = False

    def combine(self, other: "CatalogQueryHint") -> "CatalogQueryHint":
        """Return the hint that keeps the restrictions of both."""
        return CatalogQueryHint(discounted_only=self.discounted_only or other.discounted_only)


NO_HINT = CatalogQueryHint()
"""The hint of a criterion that cannot narrow the download."""


@dataclass(frozen=True, slots=True)
class Verdict:
    """The outcome of judging one subject.

    Attributes:
        matched: Whether the subject is kept.
        warnings: What the user should know about a kept subject. A rejected
            subject is dropped, so it carries none.
    """

    matched: bool
    warnings: tuple[RunWarning, ...] = ()

    def __post_init__(self) -> None:
        """Reject a rejection with warnings."""
        if not self.matched and self.warnings:
            msg = "a rejection carries no warnings"
            raise ValueError(msg)


ACCEPTED = Verdict(matched=True)
REJECTED = Verdict(matched=False)


class Criterion[S](ABC):
    """A rule that keeps or drops subjects of type `S`.

    A new rule is a new subclass plus its registry entry (FR-2.8).
    """

    __slots__ = ()

    @abstractmethod
    def evaluate(self, subject: S) -> Verdict:
        """Judge `subject`."""

    def hint(self) -> CatalogQueryHint:
        """Return the server-side pre-filter this rule allows; none by default."""
        return NO_HINT


@dataclass(frozen=True, slots=True)
class AllOf[S](Criterion[S]):
    """Keeps a subject only when every criterion keeps it (FR-2.6).

    `AllOf(())` keeps everything.

    Attributes:
        criteria: The criteria, all applied.
    """

    criteria: tuple[Criterion[S], ...]

    def evaluate(self, subject: S) -> Verdict:
        """Reject at the first rejection, otherwise accept with all warnings."""
        warnings: list[RunWarning] = []
        for criterion in self.criteria:
            verdict = criterion.evaluate(subject)
            if not verdict.matched:
                return REJECTED
            warnings.extend(verdict.warnings)
        return Verdict(matched=True, warnings=tuple(warnings))

    def hint(self) -> CatalogQueryHint:
        """Return the combination of every criterion's hint."""
        return reduce(
            lambda hint, criterion: hint.combine(criterion.hint()), self.criteria, NO_HINT
        )
