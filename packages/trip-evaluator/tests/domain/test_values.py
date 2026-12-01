import re
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.money import Money
from trip_evaluator.domain.values import (
    AgeBracket,
    AirportCode,
    Coordinator,
    DateRange,
    MeetingInfo,
    MoneyPot,
    Place,
    SalesStatus,
    TimeSource,
    TripSlug,
    Unrecognized,
)


class TestDateRange:
    def test_keeps_its_bounds(self) -> None:
        dates = DateRange(date(2027, 4, 2), date(2027, 4, 9))

        assert (dates.start, dates.end) == (date(2027, 4, 2), date(2027, 4, 9))

    def test_counts_days_with_both_ends_included(self) -> None:
        assert DateRange(date(2027, 4, 2), date(2027, 4, 9)).day_count() == 8

    def test_a_single_day_counts_one(self) -> None:
        assert DateRange(date(2027, 4, 2), date(2027, 4, 2)).day_count() == 1

    def test_counts_across_months_and_leap_days(self) -> None:
        assert DateRange(date(2028, 2, 27), date(2028, 3, 1)).day_count() == 4

    def test_rejects_end_before_start(self) -> None:
        with pytest.raises(ValueError, match=r"^end 2027-04-01 is before start 2027-04-02$"):
            DateRange(date(2027, 4, 2), date(2027, 4, 1))

    @pytest.mark.parametrize("field", ["start", "end"])
    def test_nfr_6_2_rejects_datetimes(self, field: str) -> None:
        bounds: dict[str, object] = {"start": date(2027, 4, 2), "end": date(2027, 4, 9)}
        bounds[field] = datetime(2027, 4, 5, tzinfo=UTC)

        with pytest.raises(TypeError, match=f"^{field} must be a date, not datetime$"):
            DateRange(**bounds)  # type: ignore[arg-type]

    def test_rejects_strings(self) -> None:
        with pytest.raises(TypeError, match=r"^start must be a date, not str$"):
            DateRange("2027-04-02", date(2027, 4, 9))  # type: ignore[arg-type]


@given(st.dates(), st.integers(min_value=0, max_value=400))
def test_day_count_is_one_more_than_the_days_between(start: date, gap: int) -> None:
    end = date.fromordinal(min(start.toordinal() + gap, date.max.toordinal()))

    assert DateRange(start, end).day_count() == (end - start).days + 1


class TestPlace:
    def test_keeps_country_code_and_continent(self) -> None:
        place = Place(country="Portogallo", country_code="PT", continent="Europa")

        assert (place.country, place.country_code, place.continent) == (
            "Portogallo",
            "PT",
            "Europa",
        )

    @pytest.mark.parametrize("code", ["pt", "PRT", "P", "", "P1"])
    def test_rejects_a_code_not_iso_alpha_2(self, code: str) -> None:
        message = f"country_code must be an ISO 3166-1 alpha-2 code, got {code!r}"
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            Place(country="Portogallo", country_code=code, continent="Europa")

    @pytest.mark.parametrize("field", ["country", "continent"])
    @pytest.mark.parametrize("blank", ["", "   "])
    def test_rejects_blank_names(self, field: str, blank: str) -> None:
        values = {"country": "Portogallo", "country_code": "PT", "continent": "Europa"}
        values[field] = blank

        with pytest.raises(ValueError, match=f"^{field} must not be blank$"):
            Place(**values)

    def test_rejects_a_name_that_is_not_text(self) -> None:
        with pytest.raises(TypeError, match=r"^country must be a str, not int$"):
            Place(country=7, country_code="PT", continent="Europa")  # type: ignore[arg-type]


class TestAirportCode:
    def test_keeps_an_iata_code(self) -> None:
        assert str(AirportCode("LIS")) == "LIS"

    @pytest.mark.parametrize("code", ["lis", "LI", "LISB", "", "L1S"])
    def test_rejects_anything_but_three_capital_letters(self, code: str) -> None:
        message = f"airport code must be 3 capital letters (IATA), got {code!r}"
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            AirportCode(code)

    def test_rejects_a_code_that_is_not_text(self) -> None:
        with pytest.raises(TypeError, match=r"^airport code must be a str, not int$"):
            AirportCode(123)  # type: ignore[arg-type]


class TestTripSlug:
    @pytest.mark.parametrize(
        "slug",
        [
            "Brasile-Backpack-Salvador-Rio",
            "peru",
            "Tour-2027",
            "namibia-zimbabwe-botswana--weroadx",  # a real slug seen on 2026-11-29
        ],
    )
    def test_keeps_a_weroad_slug(self, slug: str) -> None:
        assert str(TripSlug(slug)) == slug

    @pytest.mark.parametrize("slug", ["", "-", "-peru", "peru-", "perù", "pe ru", "pe/ru"])
    def test_rejects_a_malformed_slug(self, slug: str) -> None:
        message = (
            "trip slug must be letters, digits and hyphens, starting and ending with a "
            f"letter or digit, got {slug!r}"
        )
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            TripSlug(slug)


class TestMoneyPot:
    def test_fr_3_1_keeps_amount_approximation_and_source_text(self) -> None:
        pot = MoneyPot(
            amount=Money(Decimal(210), "EUR"),
            approximate=True,
            source_text="circa 210 euro",
        )

        assert pot.amount == Money(Decimal(210), "EUR")
        assert pot.approximate
        assert pot.source_text == "circa 210 euro"

    def test_fr_3_4_an_unextracted_amount_is_empty(self) -> None:
        pot = MoneyPot(amount=None, approximate=False, source_text="da definire")

        assert pot.amount is None

    def test_an_absent_amount_cannot_be_approximate(self) -> None:
        with pytest.raises(ValueError, match=r"^only an amount can be approximate$"):
            MoneyPot(amount=None, approximate=True, source_text="circa")

    def test_rejects_a_negative_amount(self) -> None:
        with pytest.raises(
            ValueError, match=r"^money pot amount must not be negative, got -1 EUR$"
        ):
            MoneyPot(amount=Money(Decimal(-1), "EUR"), approximate=False, source_text="-1")

    def test_rejects_blank_source_text(self) -> None:
        with pytest.raises(ValueError, match=r"^money pot text must not be blank$"):
            MoneyPot(amount=None, approximate=False, source_text=" ")

    def test_rejects_an_approximation_flag_that_is_not_a_bool(self) -> None:
        with pytest.raises(TypeError, match=r"^approximate must be a bool, not str$"):
            MoneyPot(amount=None, approximate="no", source_text="x")  # type: ignore[arg-type]

    def test_rejects_an_amount_that_is_not_money(self) -> None:
        with pytest.raises(TypeError, match=r"^money pot amount must be Money or None, not int$"):
            MoneyPot(amount=210, approximate=False, source_text="210")  # type: ignore[arg-type]

    def test_accepts_a_zero_amount(self) -> None:
        pot = MoneyPot(amount=Money(Decimal(0), "EUR"), approximate=False, source_text="0 euro")

        assert pot.amount == Money(Decimal(0), "EUR")


class TestMeetingInfo:
    def test_fr_3_2_keeps_time_its_source_and_place(self) -> None:
        meeting = MeetingInfo(time(18, 0), TimeSource.STATED, "Hotel Lisboa")

        assert meeting.time == time(18, 0)
        assert meeting.time_source is TimeSource.STATED
        assert meeting.place == "Hotel Lisboa"

    def test_the_place_may_be_unknown(self) -> None:
        assert MeetingInfo(time(18, 0), TimeSource.ASSUMED, None).place is None

    def test_rejects_a_blank_place(self) -> None:
        with pytest.raises(ValueError, match=r"^meeting place must not be blank$"):
            MeetingInfo(time(18, 0), TimeSource.STATED, " ")

    def test_nfr_6_2_rejects_a_time_with_a_time_zone(self) -> None:
        with pytest.raises(
            ValueError,
            match=r"^meeting time must be destination-local, without a time zone: 18:00:00\+00:00$",
        ):
            MeetingInfo(time(18, 0, tzinfo=UTC), TimeSource.STATED, None)

    def test_rejects_a_time_that_is_not_a_time(self) -> None:
        with pytest.raises(TypeError, match=r"^meeting time must be a time, not str$"):
            MeetingInfo("18:00", TimeSource.STATED, None)  # type: ignore[arg-type]

    def test_rejects_a_time_source_that_is_not_one(self) -> None:
        with pytest.raises(TypeError, match=r"^time source must be TimeSource, not str$"):
            MeetingInfo(time(18, 0), "stated", None)  # type: ignore[arg-type]

    def test_time_sources_name_where_the_time_came_from(self) -> None:
        assert [source.value for source in TimeSource] == ["stated", "assumed"]


class TestAgeBracket:
    @pytest.mark.parametrize("age", [18, 21, 25])
    def test_fr_2_9_contains_ages_bounds_included(self, age: int) -> None:
        assert AgeBracket(18, 25).contains(age)

    @pytest.mark.parametrize("age", [17, 26])
    def test_fr_2_9_excludes_ages_outside(self, age: int) -> None:
        assert not AgeBracket(18, 25).contains(age)

    def test_a_one_year_bracket_is_allowed(self) -> None:
        assert AgeBracket(30, 30).contains(30)

    def test_rejects_youngest_above_oldest(self) -> None:
        with pytest.raises(ValueError, match=r"^age bracket 26-25 is reversed$"):
            AgeBracket(26, 25)

    def test_rejects_negative_ages(self) -> None:
        with pytest.raises(ValueError, match=r"^age bracket -1-25 has a negative age$"):
            AgeBracket(-1, 25)

    def test_accepts_zero_as_youngest(self) -> None:
        assert AgeBracket(0, 25).contains(0)

    @pytest.mark.parametrize(
        ("youngest", "oldest", "message"),
        [
            (18.0, 25, "youngest age must be an int, not float"),
            (True, 25, "youngest age must be an int, not bool"),
            (18, "25", "oldest age must be an int, not str"),
        ],
    )
    def test_rejects_ages_that_are_not_whole_numbers(
        self, youngest: object, oldest: object, message: str
    ) -> None:
        with pytest.raises(TypeError, match=f"^{message}$"):
            AgeBracket(youngest, oldest)  # type: ignore[arg-type]

    def test_formats_like_weroad(self) -> None:
        assert str(AgeBracket(18, 25)) == "18-25"


def test_fr_1_2_sales_statuses_are_the_codes_weroad_uses() -> None:
    assert [status.value for status in SalesStatus] == [
        "PLANNED",
        "CONFIRMED",
        "ALMOST_FULL",
        "WAITING_LIST",
    ]


class TestUnrecognized:
    def test_keeps_the_source_value_verbatim(self) -> None:
        assert Unrecognized(" over-60 ").raw == " over-60 "

    def test_formats_as_the_source_value(self) -> None:
        assert str(Unrecognized("SOLD_OUT")) == "SOLD_OUT"

    def test_an_empty_source_value_is_kept(self) -> None:
        assert Unrecognized("").raw == ""

    def test_rejects_a_source_value_that_is_not_text(self) -> None:
        with pytest.raises(TypeError, match=r"^unrecognised value must be a str, not int$"):
            Unrecognized(60)  # type: ignore[arg-type]


class TestCoordinator:
    def test_fr_3_6_keeps_name_and_instagram_link(self) -> None:
        coordinator = Coordinator("Giulia Esempio", "https://www.instagram.com/giulia.esempio")

        assert coordinator.full_name == "Giulia Esempio"
        assert coordinator.instagram_url == "https://www.instagram.com/giulia.esempio"

    def test_the_instagram_link_is_optional(self) -> None:
        assert Coordinator("Giulia Esempio", None).instagram_url is None

    def test_rejects_a_blank_name(self) -> None:
        with pytest.raises(ValueError, match=r"^coordinator name must not be blank$"):
            Coordinator(" ", None)

    def test_nfr_8_4_repr_hides_name_and_link(self) -> None:
        coordinator = Coordinator("Giulia Esempio", "https://www.instagram.com/giulia.esempio")

        assert repr(coordinator) == "Coordinator(full_name=<hidden>, instagram_url=<hidden>)"

    def test_repr_shows_that_no_link_was_published(self) -> None:
        assert repr(Coordinator("Giulia Esempio", None)) == (
            "Coordinator(full_name=<hidden>, instagram_url=None)"
        )

    def test_rejects_a_blank_link(self) -> None:
        with pytest.raises(ValueError, match=r"^instagram link must not be blank$"):
            Coordinator("Giulia Esempio", "")
