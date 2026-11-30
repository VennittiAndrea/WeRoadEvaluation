from decimal import Decimal

import pytest

from trip_evaluator.domain.criteria.discount import MinDiscount
from trip_evaluator.domain.criteria.registry import DEPARTURE_CRITERIA, TRIP_CRITERIA


def test_fr_2_8_keys_are_the_configuration_section_names() -> None:
    assert dict(DEPARTURE_CRITERIA) == {"discount": MinDiscount}
    assert dict(TRIP_CRITERIA) == {}


def test_fr_2_8_a_registered_criterion_is_built_from_its_parameters() -> None:
    assert DEPARTURE_CRITERIA["discount"](min_percent=Decimal(20)) == MinDiscount(Decimal(20))


def test_a_key_names_one_criterion_only() -> None:
    assert not DEPARTURE_CRITERIA.keys() & TRIP_CRITERIA.keys()


def test_the_registries_cannot_be_changed_at_run_time() -> None:
    with pytest.raises(TypeError):
        DEPARTURE_CRITERIA["price"] = MinDiscount  # type: ignore[index]
