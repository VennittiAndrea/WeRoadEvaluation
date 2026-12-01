import re
from dataclasses import dataclass
from decimal import Decimal

import pytest

from trip_evaluator.domain.criteria.framework import ACCEPTED, Criterion, Verdict
from trip_evaluator.domain.criteria.sections import (
    CriterionEntry,
    Parameter,
    SectionError,
    number,
    percentage,
    sales_statuses,
)
from trip_evaluator.domain.values import SalesStatus


@dataclass(frozen=True)
class Window(Criterion[int]):
    low: Decimal
    high: Decimal = Decimal(100)

    def __post_init__(self) -> None:
        if self.high < self.low:
            msg = "high must not be below low"
            raise ValueError(msg)

    def evaluate(self, subject: int) -> Verdict:
        return ACCEPTED


WINDOW = CriterionEntry(
    Window, {"low": Parameter(number), "high": Parameter(number, required=False)}
)


def raises_section_error(text: str) -> pytest.RaisesExc[SectionError]:
    return pytest.raises(SectionError, match=f"^{re.escape(text)}$")


class TestCriterionEntry:
    def test_builds_the_criterion_from_converted_values(self) -> None:
        assert WINDOW.from_section({"low": 5, "high": 7.5}) == Window(Decimal(5), Decimal("7.5"))

    def test_an_optional_parameter_may_be_left_out(self) -> None:
        assert WINDOW.from_section({"low": 5}) == Window(Decimal(5))

    def test_a_missing_optional_parameter_does_not_skip_the_next_ones(self) -> None:
        optional_first = CriterionEntry(
            Window, {"high": Parameter(number, required=False), "low": Parameter(number)}
        )

        assert optional_first.from_section({"low": 5}) == Window(Decimal(5))

    def test_fr_6_2_a_missing_required_parameter_is_named(self) -> None:
        with raises_section_error("low: required") as caught:
            WINDOW.from_section({"high": 7})

        assert (caught.value.key, caught.value.reason) == ("low", "required")

    def test_fr_6_2_an_unknown_key_is_named_with_the_expected_ones(self) -> None:
        with raises_section_error("lowest: unknown key, expected one of high, low"):
            WINDOW.from_section({"low": 5, "lowest": 1})

    def test_fr_6_2_a_value_that_cannot_be_converted_is_named(self) -> None:
        with raises_section_error("high: must be a number, not str"):
            WINDOW.from_section({"low": 5, "high": "seven"})

    def test_fr_6_2_a_rule_broken_across_parameters_has_no_key(self) -> None:
        with raises_section_error("high must not be below low") as caught:
            WINDOW.from_section({"low": 9, "high": 7})

        assert caught.value.key is None

    @pytest.mark.parametrize(("section", "type_name"), [(20, "int"), (["low"], "list")])
    def test_fr_6_2_a_section_must_be_a_mapping(self, section: object, type_name: str) -> None:
        with raises_section_error(f"must be a mapping of keys, not {type_name}"):
            WINDOW.from_section(section)

    def test_parameters_cannot_be_changed_after_registration(self) -> None:
        table = {"low": Parameter(number)}
        entry = CriterionEntry(Window, table)
        table["high"] = Parameter(number)

        assert set(entry.parameters) == {"low"}
        with pytest.raises(TypeError):
            entry.parameters["high"] = Parameter(number)  # type: ignore[index]


class TestNumber:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(20, Decimal(20)), (12.5, Decimal("12.5")), (0.1, Decimal("0.1")), (Decimal(3), 3)],
    )
    def test_converts_numbers_exactly(self, raw: object, expected: Decimal) -> None:
        converted = number(raw)

        assert converted == expected
        assert isinstance(converted, Decimal)

    @pytest.mark.parametrize(
        ("raw", "type_name"), [(True, "bool"), ("20", "str"), (None, "NoneType")]
    )
    def test_rejects_anything_but_a_number(self, raw: object, type_name: str) -> None:
        with pytest.raises(TypeError, match=f"^must be a number, not {type_name}$"):
            number(raw)


class TestPercentage:
    @pytest.mark.parametrize("raw", [0, 20, 12.5, 100])
    def test_accepts_0_to_100(self, raw: float) -> None:
        assert percentage(raw) == Decimal(str(raw))

    @pytest.mark.parametrize(
        ("raw", "shown"),
        [(-1, "-1"), (100.5, "100.5"), (float("nan"), "NaN"), (float("inf"), "Infinity")],
    )
    def test_rejects_values_outside_0_to_100(self, raw: float, shown: str) -> None:
        with pytest.raises(ValueError, match=f"^must be between 0 and 100, got {shown}$"):
            percentage(raw)


class TestSalesStatuses:
    def test_converts_a_list_of_status_names(self) -> None:
        assert sales_statuses(["CONFIRMED", "ALMOST_FULL", "CONFIRMED"]) == frozenset(
            {SalesStatus.CONFIRMED, SalesStatus.ALMOST_FULL}
        )

    @pytest.mark.parametrize("raw", ["CONFIRMED", 5, None])
    def test_rejects_anything_but_a_list(self, raw: object) -> None:
        message = f"must be a list of sales statuses, not {type(raw).__name__}"
        with pytest.raises(TypeError, match=f"^{message}$"):
            sales_statuses(raw)

    @pytest.mark.parametrize("name", ["confirmed", "SOLD_OUT", 5, ["CONFIRMED"]])
    def test_rejects_an_unknown_status(self, name: object) -> None:
        message = (
            f"unknown sales status {name!r}, expected one of "
            "PLANNED, CONFIRMED, ALMOST_FULL, WAITING_LIST"
        )
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            sales_statuses(["PLANNED", name])

    def test_rejects_an_empty_list(self) -> None:
        with pytest.raises(ValueError, match=r"^must name at least one sales status$"):
            sales_statuses([])


def test_section_error_without_a_key_shows_only_the_reason() -> None:
    error = SectionError(None, "broken")

    assert (str(error), error.key, error.reason) == ("broken", None, "broken")
