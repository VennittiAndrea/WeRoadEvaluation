from decimal import Decimal

import pytest

from trip_evaluator.domain.percentage import Percentage


@pytest.mark.parametrize("value", ["0", "5", "33.3", "100"])
def test_accepts_values_from_0_to_100(value: str) -> None:
    assert Percentage(Decimal(value)).value == Decimal(value)


@pytest.mark.parametrize("value", ["-0.01", "100.01", "-5", "250"])
def test_rejects_values_outside_0_to_100(value: str) -> None:
    with pytest.raises(ValueError, match=f"^percentage must be between 0 and 100, got {value}$"):
        Percentage(Decimal(value))


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_rejects_non_finite_values(value: str) -> None:
    with pytest.raises(ValueError, match=f"^percentage must be between 0 and 100, got {value}$"):
        Percentage(Decimal(value))


@pytest.mark.parametrize(("value", "type_name"), [(5, "int"), (5.0, "float"), ("5", "str")])
def test_rejects_anything_but_decimal(value: object, type_name: str) -> None:
    with pytest.raises(TypeError, match=f"^percentage must be a Decimal, not {type_name}$"):
        Percentage(value)  # type: ignore[arg-type]


@pytest.mark.parametrize(("value", "text"), [("12.5", "12.5%"), ("1E+1", "10%"), ("-0", "0%")])
def test_formats_as_a_percentage_in_plain_notation(value: str, text: str) -> None:
    assert str(Percentage(Decimal(value))) == text
