import re
from decimal import Decimal

import pytest

from trip_evaluator.domain.criteria.always_applied import BookableStatus
from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.registry import (
    ALWAYS_APPLIED_CRITERIA,
    DEPARTURE_CRITERIA,
    TRIP_CRITERIA,
)
from trip_evaluator.domain.criteria.sections import SectionError
from trip_evaluator.domain.values import SalesStatus


def test_fr_2_8_keys_are_the_configuration_section_names() -> None:
    assert set(DEPARTURE_CRITERIA) == {"discount"}
    assert set(TRIP_CRITERIA) == set()
    assert set(ALWAYS_APPLIED_CRITERIA) == {"sales_status"}


def test_a_key_names_one_criterion_only() -> None:
    departure, trip, always = (
        DEPARTURE_CRITERIA.keys(),
        TRIP_CRITERIA.keys(),
        ALWAYS_APPLIED_CRITERIA.keys(),
    )

    assert not departure & trip
    assert not departure & always
    assert not trip & always


def test_the_registries_cannot_be_changed_at_run_time() -> None:
    with pytest.raises(TypeError):
        DEPARTURE_CRITERIA["price"] = DEPARTURE_CRITERIA["discount"]  # type: ignore[index]


class TestDiscount:
    def test_fr_2_1_builds_from_the_yaml_section(self) -> None:
        assert DEPARTURE_CRITERIA["discount"].from_section({"min_percent": 20}) == MinDiscount(
            Decimal(20)
        )

    def test_fr_6_2_rejects_a_minimum_outside_0_to_100(self) -> None:
        message = "min_percent: must be between 0 and 100, got 120"
        with pytest.raises(SectionError, match=f"^{re.escape(message)}$"):
            DEPARTURE_CRITERIA["discount"].from_section({"min_percent": 120})

    def test_fr_6_2_requires_the_minimum(self) -> None:
        with pytest.raises(SectionError, match=r"^min_percent: required$"):
            DEPARTURE_CRITERIA["discount"].from_section({})


class TestSalesStatus:
    def test_fr_1_2_an_absent_section_gives_the_default(self) -> None:
        assert ALWAYS_APPLIED_CRITERIA["sales_status"].from_section({}) == BookableStatus()

    def test_fr_1_2_builds_from_the_yaml_section(self) -> None:
        built = ALWAYS_APPLIED_CRITERIA["sales_status"].from_section({"include": ["CONFIRMED"]})

        assert built == BookableStatus(frozenset({SalesStatus.CONFIRMED}))
