import re
from collections.abc import Callable
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.framework import ACCEPTED, REJECTED, CatalogQueryHint
from trip_evaluator.domain.entities import Departure
from trip_evaluator.domain.percentage import Percentage

type DepartureFactory = Callable[..., Departure]

percents = st.one_of(
    st.integers(min_value=0, max_value=100).map(Decimal),
    st.decimals(min_value=0, max_value=100, places=2),
)


def with_discount(make_departure: DepartureFactory, percent: str | None) -> Departure:
    return make_departure(discount=None if percent is None else Percentage(Decimal(percent)))


class TestMinDiscount:
    def test_fr_2_1_no_discount_never_matches(self, make_departure: DepartureFactory) -> None:
        assert MinDiscount(Decimal(10)).evaluate(with_discount(make_departure, None)) == REJECTED

    def test_fr_2_1_below_the_minimum_does_not_match(
        self, make_departure: DepartureFactory
    ) -> None:
        assert MinDiscount(Decimal(20)).evaluate(with_discount(make_departure, "19.9")) == REJECTED

    def test_fr_2_1_equal_to_the_minimum_matches(self, make_departure: DepartureFactory) -> None:
        assert MinDiscount(Decimal(20)).evaluate(with_discount(make_departure, "20")) == ACCEPTED

    def test_fr_2_1_above_the_minimum_matches(self, make_departure: DepartureFactory) -> None:
        assert MinDiscount(Decimal(20)).evaluate(with_discount(make_departure, "35")) == ACCEPTED

    def test_fr_2_1_a_zero_threshold_matches_any_discount(
        self, make_departure: DepartureFactory
    ) -> None:
        assert MinDiscount(Decimal(0)).evaluate(with_discount(make_departure, "0.1")) == ACCEPTED

    def test_fr_2_1_a_zero_threshold_still_needs_a_discount(
        self, make_departure: DepartureFactory
    ) -> None:
        criterion = MinDiscount(Decimal(0))

        assert criterion.evaluate(with_discount(make_departure, None)) == REJECTED
        assert criterion.evaluate(with_discount(make_departure, "0")) == REJECTED

    def test_fr_2_1_a_full_threshold_matches_only_a_full_discount(
        self, make_departure: DepartureFactory
    ) -> None:
        criterion = MinDiscount(Decimal(100))

        assert criterion.evaluate(with_discount(make_departure, "100")) == ACCEPTED
        assert criterion.evaluate(with_discount(make_departure, "99.9")) == REJECTED

    @pytest.mark.parametrize("threshold", ["-1", "100.5", "NaN"])
    def test_rejects_a_threshold_outside_0_to_100(self, threshold: str) -> None:
        message = f"min_percent must be between 0 and 100, got {threshold}"
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            MinDiscount(Decimal(threshold))

    def test_rejects_a_float_threshold(self) -> None:
        with pytest.raises(TypeError, match=r"^min_percent must be a Decimal, not float$"):
            MinDiscount(20.0)  # type: ignore[arg-type]

    def test_hints_that_only_discounted_departures_are_needed(self) -> None:
        assert MinDiscount(Decimal(20)).hint() == CatalogQueryHint(discounted_only=True)


@given(threshold=percents, discount=st.one_of(st.none(), percents))
def test_fr_2_1_matches_exactly_a_discount_at_least_the_threshold(
    make_departure: DepartureFactory, threshold: Decimal, discount: Decimal | None
) -> None:
    departure = make_departure(discount=None if discount is None else Percentage(discount))
    expected = discount is not None and discount > 0 and discount >= threshold

    assert MinDiscount(threshold).evaluate(departure).matched is expected
