from collections.abc import Callable
from dataclasses import replace
from datetime import date, time
from decimal import Decimal
from typing import Any

import pytest

from trip_evaluator.domain.entities import Departure, Trip
from trip_evaluator.domain.money import Money
from trip_evaluator.domain.percentage import Percentage
from trip_evaluator.domain.values import (
    AirportCode,
    DateRange,
    MeetingInfo,
    MoneyPot,
    Place,
    SalesStatus,
    TimeSource,
    TripSlug,
)

LISBON = TripSlug("Portogallo-Lisbona-Porto")

A_DEPARTURE = Departure(
    id="tour-1",
    trip_slug=LISBON,
    dates=DateRange(date(2027, 4, 2), date(2027, 4, 9)),
    price=Money(Decimal(1709), "EUR"),
    base_price=Money(Decimal(1799), "EUR"),
    discount=Percentage(Decimal(5)),
    promotion=None,
    sales_status=SalesStatus.PLANNED,
    age_bracket=None,
    coordinator=None,
)

A_TRIP = Trip(
    slug=LISBON,
    title="Portogallo: Lisbona e Porto",
    days=8,
    place=Place(country="Portogallo", country_code="PT", continent="Europa"),
    money_pot=MoneyPot(Money(Decimal(210), "EUR"), approximate=True, source_text="circa 210"),
    meeting=MeetingInfo(time(18, 0), TimeSource.STATED, "Hotel"),
    outbound_arrival_airport=AirportCode("LIS"),
    return_departure_airport=AirportCode("OPO"),
    url="https://www.weroad.it/viaggi/Portogallo-Lisbona-Porto",
)


@pytest.fixture(scope="session")
def make_departure() -> Callable[..., Departure]:
    """Build a valid departure, overriding the given fields."""

    def make(**overrides: Any) -> Departure:
        return replace(A_DEPARTURE, **overrides)

    return make


@pytest.fixture(scope="session")
def make_trip() -> Callable[..., Trip]:
    """Build a valid trip, overriding the given fields."""

    def make(**overrides: Any) -> Trip:
        return replace(A_TRIP, **overrides)

    return make
