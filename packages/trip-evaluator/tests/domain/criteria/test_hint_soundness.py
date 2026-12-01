"""FR-2.7: a server hint may only drop departures the criterion would drop anyway."""

from collections.abc import Callable
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.criteria.framework import CatalogQueryHint, Criterion
from trip_evaluator.domain.criteria.registry import (
    ALWAYS_APPLIED_CRITERIA,
    DEPARTURE_CRITERIA,
    TRIP_CRITERIA,
)
from trip_evaluator.domain.entities import Departure
from trip_evaluator.domain.percentage import Percentage
from trip_evaluator.domain.values import AgeBracket, SalesStatus, Unrecognized

type DepartureFactory = Callable[..., Departure]

percent_values = st.one_of(
    st.integers(min_value=0, max_value=100),
    st.decimals(min_value=0, max_value=100, places=2),
)

# One strategy of valid YAML sections per registry key: a new criterion needs one.
DEPARTURE_SECTIONS = {
    "discount": st.fixed_dictionaries({"min_percent": percent_values}),
    "sales_status": st.fixed_dictionaries(
        {},
        optional={
            "include": st.lists(
                st.sampled_from([status.value for status in SalesStatus]), min_size=1
            )
        },
    ),
}

registered_departure_criteria = st.sampled_from(
    sorted({**DEPARTURE_CRITERIA, **ALWAYS_APPLIED_CRITERIA}.items())
).flatmap(lambda item: DEPARTURE_SECTIONS[item[0]].map(item[1].from_section))

departure_fields = st.fixed_dictionaries(
    {
        "discount": st.one_of(
            st.none(), percent_values.map(lambda value: Percentage(Decimal(value)))
        ),
        "sales_status": st.one_of(st.sampled_from(SalesStatus), st.just(Unrecognized("SOLD_OUT"))),
        "age_bracket": st.sampled_from([None, AgeBracket(18, 25), Unrecognized("over-60")]),
    }
)


def server_returns(hint: CatalogQueryHint, departure: Departure) -> bool:
    """What a server honouring every field of `hint` would let through."""
    discounted = departure.discount is not None and departure.discount.value > 0
    return discounted or not hint.discounted_only


def test_every_registered_criterion_has_a_section_strategy() -> None:
    assert set(DEPARTURE_SECTIONS) == set(DEPARTURE_CRITERIA) | set(ALWAYS_APPLIED_CRITERIA)
    assert not TRIP_CRITERIA, "trip criteria need their own soundness property"


@given(registered_departure_criteria, departure_fields)
def test_fr_2_7_a_kept_departure_is_never_hidden_by_the_hint(
    make_departure: DepartureFactory,
    criterion: Criterion[Departure],
    fields: dict[str, object],
) -> None:
    departure = make_departure(**fields)

    if criterion.evaluate(departure).matched:
        assert server_returns(criterion.hint(), departure)
