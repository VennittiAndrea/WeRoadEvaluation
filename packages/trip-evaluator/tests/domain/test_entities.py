import re
from collections.abc import Callable
from decimal import Decimal

import pytest

from trip_evaluator.domain.entities import Departure, Traveller, Trip
from trip_evaluator.domain.money import CurrencyMismatchError, Money
from trip_evaluator.domain.values import AgeBracket, Coordinator, SalesStatus, Unrecognized

type DepartureFactory = Callable[..., Departure]
type TripFactory = Callable[..., Trip]


class TestDeparture:
    def test_keeps_what_the_catalogue_says(self, make_departure: DepartureFactory) -> None:
        coordinator = Coordinator("Giulia Esempio", None)

        departure = make_departure(
            promotion="Black Friday!",
            sales_status=SalesStatus.ALMOST_FULL,
            age_bracket=AgeBracket(25, 35),
            coordinator=coordinator,
        )

        assert departure.promotion == "Black Friday!"
        assert departure.sales_status is SalesStatus.ALMOST_FULL
        assert departure.age_bracket == AgeBracket(25, 35)
        assert departure.coordinator == coordinator

    def test_nfr_8_4_repr_does_not_reveal_the_coordinator(
        self, make_departure: DepartureFactory
    ) -> None:
        departure = make_departure(coordinator=Coordinator("Giulia Esempio", "https://ig/giulia"))

        assert "Giulia" not in repr(departure)
        assert "ig/giulia" not in repr(departure)

    def test_fr_1_2_keeps_an_unrecognized_status(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(sales_status=Unrecognized("SOLD_OUT"))

        assert departure.sales_status == Unrecognized("SOLD_OUT")

    def test_fr_2_9_keeps_an_unrecognized_age_bracket(
        self, make_departure: DepartureFactory
    ) -> None:
        departure = make_departure(age_bracket=Unrecognized("over-60"))

        assert departure.age_bracket == Unrecognized("over-60")

    def test_may_have_no_discount(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(discount=None, base_price=Money(Decimal(1709), "EUR"))

        assert departure.discount is None

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_rejects_a_blank_id(self, make_departure: DepartureFactory, blank: str) -> None:
        with pytest.raises(ValueError, match=r"^departure id must not be blank$"):
            make_departure(id=blank)

    def test_rejects_a_blank_promotion(self, make_departure: DepartureFactory) -> None:
        with pytest.raises(ValueError, match=r"^promotion must not be blank$"):
            make_departure(promotion=" ")

    def test_nfr_6_1_rejects_prices_in_different_currencies(
        self, make_departure: DepartureFactory
    ) -> None:
        with pytest.raises(CurrencyMismatchError, match=r"^cannot combine EUR with USD$"):
            make_departure(base_price=Money(Decimal(1799), "USD"))

    def test_rejects_a_negative_price(self, make_departure: DepartureFactory) -> None:
        with pytest.raises(ValueError, match=r"^price must not be negative, got -1 EUR$"):
            make_departure(price=Money(Decimal(-1), "EUR"))

    def test_rejects_a_negative_base_price(self, make_departure: DepartureFactory) -> None:
        with pytest.raises(ValueError, match=r"^base price must not be negative, got -1 EUR$"):
            make_departure(base_price=Money(Decimal(-1), "EUR"))

    def test_a_free_departure_is_allowed(self, make_departure: DepartureFactory) -> None:
        free = Money(Decimal(0), "EUR")

        assert make_departure(price=free, base_price=free).price == free

    @pytest.mark.parametrize(
        ("field", "value", "message"),
        [
            ("trip_slug", "Portogallo", "trip_slug must be TripSlug, not str"),
            ("dates", ("2027-04-02", "2027-04-09"), "dates must be DateRange, not tuple"),
            ("price", Decimal(1709), "price must be Money, not Decimal"),
            ("base_price", 1799, "base_price must be Money, not int"),
            ("discount", Decimal(5), "discount must be Percentage or None, not Decimal"),
            (
                "sales_status",
                "PLANNED",
                "sales_status must be SalesStatus or Unrecognized, not str",
            ),
            (
                "age_bracket",
                "18-25",
                "age_bracket must be AgeBracket, Unrecognized or None, not str",
            ),
            ("coordinator", "Giulia", "coordinator must be Coordinator or None, not str"),
        ],
    )
    def test_rejects_a_field_of_the_wrong_type(
        self, make_departure: DepartureFactory, field: str, value: object, message: str
    ) -> None:
        with pytest.raises(TypeError, match=f"^{re.escape(message)}$"):
            make_departure(**{field: value})


class TestTrip:
    def test_fr_3_3_keeps_the_destination_airports(self, make_trip: TripFactory) -> None:
        trip = make_trip()

        assert str(trip.outbound_arrival_airport) == "LIS"
        assert str(trip.return_departure_airport) == "OPO"

    def test_fr_3_4_unextracted_details_are_empty(self, make_trip: TripFactory) -> None:
        trip = make_trip(
            money_pot=None,
            meeting=None,
            outbound_arrival_airport=None,
            return_departure_airport=None,
        )

        assert trip.money_pot is None
        assert trip.meeting is None
        assert trip.outbound_arrival_airport is None
        assert trip.return_departure_airport is None

    @pytest.mark.parametrize("days", [0, -3])
    def test_rejects_a_length_below_one_day(self, make_trip: TripFactory, days: int) -> None:
        with pytest.raises(ValueError, match=f"^a trip lasts at least one day, got {days}$"):
            make_trip(days=days)

    def test_a_one_day_trip_is_allowed(self, make_trip: TripFactory) -> None:
        assert make_trip(days=1).days == 1

    def test_rejects_a_length_that_is_not_a_whole_number(self, make_trip: TripFactory) -> None:
        with pytest.raises(TypeError, match=r"^trip days must be an int, not float$"):
            make_trip(days=8.0)

    @pytest.mark.parametrize(("field", "label"), [("title", "trip title"), ("url", "trip url")])
    def test_rejects_blank_text(self, make_trip: TripFactory, field: str, label: str) -> None:
        with pytest.raises(ValueError, match=f"^{label} must not be blank$"):
            make_trip(**{field: " "})

    @pytest.mark.parametrize(
        ("field", "value", "message"),
        [
            ("slug", "Portogallo", "slug must be TripSlug, not str"),
            ("place", "Portogallo", "place must be Place, not str"),
            ("money_pot", Decimal(210), "money_pot must be MoneyPot or None, not Decimal"),
            ("meeting", "18:00", "meeting must be MeetingInfo or None, not str"),
            (
                "outbound_arrival_airport",
                "LIS",
                "outbound_arrival_airport must be AirportCode or None, not str",
            ),
            (
                "return_departure_airport",
                "OPO",
                "return_departure_airport must be AirportCode or None, not str",
            ),
        ],
    )
    def test_rejects_a_field_of_the_wrong_type(
        self, make_trip: TripFactory, field: str, value: object, message: str
    ) -> None:
        with pytest.raises(TypeError, match=f"^{re.escape(message)}$"):
            make_trip(**{field: value})


class TestTraveller:
    @pytest.mark.parametrize("age", [0, 18, 32, 99])
    def test_keeps_the_age(self, age: int) -> None:
        assert Traveller(age).age == age

    def test_rejects_a_negative_age(self) -> None:
        with pytest.raises(ValueError, match=r"^traveller age must not be negative, got -1$"):
            Traveller(-1)

    @pytest.mark.parametrize(("age", "type_name"), [(32.0, "float"), ("32", "str"), (True, "bool")])
    def test_rejects_an_age_that_is_not_a_whole_number(self, age: object, type_name: str) -> None:
        with pytest.raises(TypeError, match=f"^traveller age must be an int, not {type_name}$"):
            Traveller(age)  # type: ignore[arg-type]
