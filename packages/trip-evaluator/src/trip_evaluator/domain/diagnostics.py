"""Warnings that travel with a run's result instead of being logged and forgotten."""

from dataclasses import dataclass
from enum import StrEnum

from trip_evaluator.domain._checks import require_instance, require_text


class Stage(StrEnum):
    """The stages of an evaluation, in the order they run."""

    SELECTION = "selection"
    ENRICHMENT = "enrichment"
    FLIGHTS = "flights"


@dataclass(frozen=True, slots=True)
class RunWarning:
    """Something the user should know about one departure or trip.

    The run goes on; the warning is reported on the row and in the run summary.

    Attributes:
        stage: The stage that raised it.
        subject: What it is about: a departure id, a trip slug, or `catalogue`
            for the catalogue as a whole.
        message: What happened, for the user.
    """

    stage: Stage
    subject: str
    message: str

    def __post_init__(self) -> None:
        """Reject an unknown stage, and a blank subject or message."""
        require_instance(self.stage, (Stage,), "warning stage")
        require_text(self.subject, "warning subject")
        require_text(self.message, "warning message")
