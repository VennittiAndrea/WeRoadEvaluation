"""Value objects describing trips and departures.

Each is immutable and validates itself on construction, so an invalid value
cannot exist past the adapter that builds it.
"""

import re
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from enum import StrEnum

from trip_evaluator.domain._checks import (
    require_bool,
    require_date,
    require_instance,
    require_int,
    require_match,
    require_str,
    require_text,
    require_time,
)
from trip_evaluator.domain.money import Money

_COUNTRY_CODE = re.compile(r"[A-Z]{2}")
_AIRPORT_CODE = re.compile(r"[A-Z]{3}")
_TRIP_SLUG = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?")


@dataclass(frozen=True, slots=True)
class DateRange:
    """Consecutive calendar days, both ends included (NFR-6.2).

    Attributes:
        start: The first day.
        end: The last day, not before `start`.
    """

    start: date
    end: date

    def __post_init__(self) -> None:
        """Reject datetimes and reversed ranges."""
        require_date(self.start, "start")
        require_date(self.end, "end")
        if self.end < self.start:
            msg = f"end {self.end} is before start {self.start}"
            raise ValueError(msg)

    def day_count(self) -> int:
        """Return the number of days, counting both ends (2-9 April is 8 days)."""
        return (self.end - self.start).days + 1


@dataclass(frozen=True, slots=True)
class Place:
    """A trip's destination country and its continent, as WeRoad names them.

    Attributes:
        country: The country name, in Italian as on weroad.it.
        country_code: The ISO 3166-1 alpha-2 code, such as `PT`.
        continent: The continent name, in Italian as on weroad.it.
    """

    country: str
    country_code: str
    continent: str

    def __post_init__(self) -> None:
        """Reject blank names and malformed country codes."""
        require_text(self.country, "country")
        require_match(
            _COUNTRY_CODE, self.country_code, "country_code", "an ISO 3166-1 alpha-2 code"
        )
        require_text(self.continent, "continent")


@dataclass(frozen=True, slots=True)
class AirportCode:
    """An IATA airport code, such as `LIS`.

    Attributes:
        value: Three capital letters.
    """

    value: str

    def __post_init__(self) -> None:
        """Reject anything but three capital letters."""
        require_match(_AIRPORT_CODE, self.value, "airport code", "3 capital letters (IATA)")

    def __str__(self) -> str:
        """Return the code itself."""
        return self.value


@dataclass(frozen=True, slots=True)
class TripSlug:
    """The identifier of a trip in weroad.it URLs, such as `Brasile-Backpack-Salvador-Rio`.

    Attributes:
        value: Letters, digits and hyphens, starting and ending with a letter or digit.
            WeRoad slugs can hold two hyphens in a row.
    """

    value: str

    def __post_init__(self) -> None:
        """Reject anything that cannot be a URL path segment of this form."""
        require_match(
            _TRIP_SLUG,
            self.value,
            "trip slug",
            "letters, digits and hyphens, starting and ending with a letter or digit",
        )

    def __str__(self) -> str:
        """Return the slug itself."""
        return self.value


@dataclass(frozen=True, slots=True)
class MoneyPot:
    """The *Cassa comune*: the cash paid to the coordinator on site (FR-3.1).

    Attributes:
        amount: The amount, or `None` when it could not be read from the text (FR-3.4).
        approximate: Whether the text gives the amount as approximate ("circa").
        source_text: The text the amount was read from, for traceability (NFR-6.3).
    """

    amount: Money | None
    approximate: bool
    source_text: str

    def __post_init__(self) -> None:
        """Reject a negative amount, an approximation of no amount, and blank text."""
        require_instance(self.amount, (Money, type(None)), "money pot amount")
        require_bool(self.approximate, "approximate")
        require_text(self.source_text, "money pot text")
        if self.amount is None:
            if self.approximate:
                msg = "only an amount can be approximate"
                raise ValueError(msg)
        elif self.amount.amount < Decimal(0):
            msg = f"money pot amount must not be negative, got {self.amount}"
            raise ValueError(msg)


class TimeSource(StrEnum):
    """Where a meeting time comes from (NFR-6.3)."""

    STATED = "stated"
    """Read from the trip's description."""
    ASSUMED = "assumed"
    """Not stated; the configured default is used and the row carries a warning."""


@dataclass(frozen=True, slots=True)
class MeetingInfo:
    """When and where the group meets on day 1 (FR-3.2).

    Attributes:
        time: The meeting time, local to the destination (NFR-6.2).
        time_source: Whether the time was stated or assumed.
        place: The meeting place, or `None` when not stated.
    """

    time: time
    time_source: TimeSource
    place: str | None

    def __post_init__(self) -> None:
        """Reject a time with a time zone, and a blank place."""
        require_time(self.time, "meeting time")
        require_instance(self.time_source, (TimeSource,), "time source")
        if self.time.tzinfo is not None:
            msg = f"meeting time must be destination-local, without a time zone: {self.time}"
            raise ValueError(msg)
        if self.place is not None:
            require_text(self.place, "meeting place")


@dataclass(frozen=True, slots=True)
class AgeBracket:
    """The ages a departure is meant for, both bounds included (FR-2.9).

    Attributes:
        youngest: The lowest age in the bracket.
        oldest: The highest age in the bracket, not below `youngest`.
    """

    youngest: int
    oldest: int

    def __post_init__(self) -> None:
        """Reject non-integer, negative and reversed bounds."""
        require_int(self.youngest, "youngest age")
        require_int(self.oldest, "oldest age")
        if self.youngest < 0:
            msg = f"age bracket {self} has a negative age"
            raise ValueError(msg)
        if self.oldest < self.youngest:
            msg = f"age bracket {self} is reversed"
            raise ValueError(msg)

    def contains(self, age: int) -> bool:
        """Return whether `age` lies in the bracket, bounds included."""
        return self.youngest <= age <= self.oldest

    def __str__(self) -> str:
        """Format as WeRoad does, `18-25`."""
        return f"{self.youngest}-{self.oldest}"


class SalesStatus(StrEnum):
    """The sales status codes WeRoad uses for departures (FR-1.2)."""

    PLANNED = "PLANNED"
    CONFIRMED = "CONFIRMED"
    ALMOST_FULL = "ALMOST_FULL"
    WAITING_LIST = "WAITING_LIST"
    """Full: a traveller can only join the queue."""


@dataclass(frozen=True, slots=True)
class Unrecognized:
    """A source value outside the domain's known vocabulary, kept verbatim.

    It lets a new WeRoad code reach the rules, which keep the departure and
    raise a warning instead of dropping it silently.

    Attributes:
        raw: The value exactly as the source sent it.
    """

    raw: str

    def __post_init__(self) -> None:
        """Reject anything but text; an empty value is kept, it is what was sent."""
        require_str(self.raw, "unrecognised value")

    def __str__(self) -> str:
        """Return the source value."""
        return self.raw


@dataclass(frozen=True, slots=True)
class Coordinator:
    """The WeRoad coordinator assigned to a departure (FR-3.6).

    Attributes:
        full_name: First and last name.
        instagram_url: The public Instagram profile, when published.
    """

    full_name: str
    instagram_url: str | None

    def __post_init__(self) -> None:
        """Reject a blank name or link."""
        require_text(self.full_name, "coordinator name")
        if self.instagram_url is not None:
            require_text(self.instagram_url, "instagram link")

    def __repr__(self) -> str:
        """Hide the name and link, which must not reach logs above DEBUG (NFR-8.4)."""
        link = "None" if self.instagram_url is None else "<hidden>"
        return f"Coordinator(full_name=<hidden>, instagram_url={link})"
