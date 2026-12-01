from collections.abc import Callable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.criteria.always_applied import (
    DEFAULT_BOOKABLE_STATUSES,
    AgeFits,
    BookableStatus,
)
from trip_evaluator.domain.criteria.framework import ACCEPTED, NO_HINT, REJECTED, Verdict
from trip_evaluator.domain.diagnostics import RunWarning, Stage
from trip_evaluator.domain.entities import Departure, Traveller
from trip_evaluator.domain.values import AgeBracket, SalesStatus, Unrecognized

type DepartureFactory = Callable[..., Departure]


class TestAgeFits:
    def test_fr_2_9_an_age_inside_the_bracket_fits(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(age_bracket=AgeBracket(25, 35))

        assert AgeFits(Traveller(30)).evaluate(departure) == ACCEPTED

    @pytest.mark.parametrize("bracket", [AgeBracket(18, 25), AgeBracket(25, 35)])
    def test_fr_2_9_both_bounds_are_included(
        self, make_departure: DepartureFactory, bracket: AgeBracket
    ) -> None:
        departure = make_departure(age_bracket=bracket)

        assert AgeFits(Traveller(25)).evaluate(departure) == ACCEPTED

    @pytest.mark.parametrize("age", [24, 36])
    def test_fr_2_9_an_age_outside_the_bracket_does_not_fit(
        self, make_departure: DepartureFactory, age: int
    ) -> None:
        departure = make_departure(age_bracket=AgeBracket(25, 35))

        assert AgeFits(Traveller(age)).evaluate(departure) == REJECTED

    def test_fr_2_9_no_bracket_is_open_to_all_ages(self, make_departure: DepartureFactory) -> None:
        departure = make_departure(age_bracket=None)

        assert AgeFits(Traveller(70)).evaluate(departure) == ACCEPTED

    def test_fr_2_9_an_unknown_bracket_is_kept_with_a_warning(
        self, make_departure: DepartureFactory
    ) -> None:
        departure = make_departure(id="tour-7", age_bracket=Unrecognized("over-60"))

        assert AgeFits(Traveller(30)).evaluate(departure) == Verdict(
            matched=True,
            warnings=(
                RunWarning(
                    Stage.SELECTION,
                    "tour-7",
                    "age bracket 'over-60' not recognised: kept, check it on weroad.it",
                ),
            ),
        )

    def test_has_no_server_hint(self) -> None:
        assert AgeFits(Traveller(30)).hint() == NO_HINT


@given(
    age=st.integers(min_value=0, max_value=120),
    youngest=st.integers(min_value=0, max_value=120),
    span=st.integers(min_value=0, max_value=30),
)
def test_fr_2_9_fits_exactly_the_ages_inside_the_bracket(
    make_departure: DepartureFactory, age: int, youngest: int, span: int
) -> None:
    departure = make_departure(age_bracket=AgeBracket(youngest, youngest + span))

    assert AgeFits(Traveller(age)).evaluate(departure).matched is (
        youngest <= age <= youngest + span
    )


class TestBookableStatus:
    def test_fr_1_2_by_default_excludes_only_the_waiting_list(self) -> None:
        assert BookableStatus().include == DEFAULT_BOOKABLE_STATUSES
        assert frozenset(SalesStatus) - DEFAULT_BOOKABLE_STATUSES == {SalesStatus.WAITING_LIST}

    @pytest.mark.parametrize(
        ("status", "expected"),
        [
            (SalesStatus.PLANNED, ACCEPTED),
            (SalesStatus.CONFIRMED, ACCEPTED),
            (SalesStatus.ALMOST_FULL, ACCEPTED),
            (SalesStatus.WAITING_LIST, REJECTED),
        ],
    )
    def test_fr_1_2_default_verdict_for_each_known_status(
        self, make_departure: DepartureFactory, status: SalesStatus, expected: Verdict
    ) -> None:
        assert BookableStatus().evaluate(make_departure(sales_status=status)) == expected

    def test_fr_1_2_the_include_list_is_configurable(
        self, make_departure: DepartureFactory
    ) -> None:
        only_confirmed = BookableStatus(frozenset({SalesStatus.CONFIRMED}))

        assert only_confirmed.evaluate(make_departure(sales_status=SalesStatus.CONFIRMED)) == (
            ACCEPTED
        )
        assert only_confirmed.evaluate(make_departure(sales_status=SalesStatus.PLANNED)) == (
            REJECTED
        )

    def test_fr_1_2_an_unknown_status_is_kept_with_a_warning(
        self, make_departure: DepartureFactory
    ) -> None:
        departure = make_departure(id="tour-9", sales_status=Unrecognized("SOLD_OUT"))

        assert BookableStatus().evaluate(departure) == Verdict(
            matched=True,
            warnings=(
                RunWarning(
                    Stage.SELECTION,
                    "tour-9",
                    "sales status 'SOLD_OUT' not recognised: kept, check it on weroad.it",
                ),
            ),
        )

    def test_rejects_an_include_list_that_is_not_a_frozenset(self) -> None:
        with pytest.raises(TypeError, match=r"^include must be frozenset, not set$"):
            BookableStatus({SalesStatus.PLANNED})  # type: ignore[arg-type]

    def test_rejects_an_include_list_of_plain_text(self) -> None:
        with pytest.raises(
            TypeError, match=r"^include must hold SalesStatus values, got 'planned'$"
        ):
            BookableStatus(frozenset({"planned"}))  # type: ignore[arg-type]

    def test_rejects_an_empty_include_list(self) -> None:
        with pytest.raises(ValueError, match=r"^include must name at least one sales status$"):
            BookableStatus(frozenset())

    def test_has_no_server_hint(self) -> None:
        assert BookableStatus().hint() == NO_HINT
