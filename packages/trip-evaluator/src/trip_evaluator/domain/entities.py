"""The things the selection reasons about: trips, their departures, the traveller.

WeRoad calls a trip a *travel* and a departure a *tour* (see legend.md).
"""

from dataclasses import dataclass
from decimal import Decimal

from trip_evaluator.domain._checks import require_int, require_text
from trip_evaluator.domain.money import CurrencyMismatchError, Money
from trip_evaluator.domain.percentage import Percentage
from trip_evaluator.domain.values import (
    AgeBracket,
    AirportCode,
    Coordinator,
    DateRange,
    MeetingInfo,
    MoneyPot,
    Place,
    SalesStatus,
    TripSlug,
    Unrecognized,
)


@dataclass(frozen=True, slots=True)
class Traveller:
    """The person the evaluation is for.

    Attributes:
        age: Age in whole years, matched against each departure's age bracket.
    """

    age: int

    def __post_init__(self) -> None:
        """Reject a non-integer or negative age."""
        require_int(self.age, "traveller age")
        if self.age < 0:
            msg = f"traveller age must not be negative, got {self.age}"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class Trip:
    """A trip as WeRoad describes it, shared by all its departures.

    Fields that could not be read from WeRoad's text are `None` (FR-3.4).

    Attributes:
        slug: The trip's identifier in weroad.it URLs.
        title: The trip's name.
        days: The trip's length in days.
        place: The destination country and continent.
        money_pot: The *Cassa comune*, if WeRoad describes one.
        meeting: When and where the group meets on day 1, if known.
        outbound_arrival_airport: Where the outbound flight should land (FR-3.3).
        return_departure_airport: Where the return flight should take off (FR-3.3).
        url: The trip's page on weroad.it.
    """

    slug: TripSlug
    title: str
    days: int
    place: Place
    money_pot: MoneyPot | None
    meeting: MeetingInfo | None
    outbound_arrival_airport: AirportCode | None
    return_departure_airport: AirportCode | None
    url: str

    def __post_init__(self) -> None:
        """Reject blank text and a length below one day."""
        require_text(self.title, "trip title")
        require_int(self.days, "trip days")
        if self.days < 1:
            msg = f"a trip lasts at least one day, got {self.days}"
            raise ValueError(msg)
        require_text(self.url, "trip url")


@dataclass(frozen=True, slots=True)
class Departure:
    """One dated, priced occurrence of a trip.

    Attributes:
        id: WeRoad's identifier of the departure.
        trip_slug: The trip this departure belongs to.
        dates: First and last day.
        price: The price to pay, after any discount.
        base_price: The price before discount.
        discount: The discount WeRoad advertises, or `None` when there is none.
        promotion: The name of the promotion behind the discount, if any.
        sales_status: Whether it can still be booked; a code WeRoad introduced
            after this code was written arrives as `Unrecognized`.
        age_bracket: The ages it is meant for; `None` means open to all ages.
        coordinator: The coordinator, once WeRoad has assigned one.
    """

    id: str
    trip_slug: TripSlug
    dates: DateRange
    price: Money
    base_price: Money
    discount: Percentage | None
    promotion: str | None
    sales_status: SalesStatus | Unrecognized
    age_bracket: AgeBracket | Unrecognized | None
    coordinator: Coordinator | None

    def __post_init__(self) -> None:
        """Reject a blank id or promotion, and negative or mismatched prices."""
        require_text(self.id, "departure id")
        if self.price.currency != self.base_price.currency:
            raise CurrencyMismatchError(self.price.currency, self.base_price.currency)
        for label, amount in (("price", self.price), ("base price", self.base_price)):
            if amount.amount < Decimal(0):
                msg = f"{label} must not be negative, got {amount}"
                raise ValueError(msg)
        if self.promotion is not None:
            require_text(self.promotion, "promotion")
