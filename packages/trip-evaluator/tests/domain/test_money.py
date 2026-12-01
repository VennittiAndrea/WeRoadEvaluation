import re
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from trip_evaluator.domain.money import CurrencyMismatchError, Money

# Decimal arithmetic is exact within its 28-digit context; prices are far below that.
realistic_amounts = st.decimals(min_value=-(10**9), max_value=10**9, places=2)


def eur(amount: str) -> Money:
    return Money(Decimal(amount), "EUR")


class TestConstruction:
    def test_keeps_amount_and_currency(self) -> None:
        money = Money(Decimal("1709.50"), "EUR")

        assert money.amount == Decimal("1709.50")
        assert money.currency == "EUR"

    @pytest.mark.parametrize(
        ("amount", "type_name"), [(1709.5, "float"), (1709, "int"), ("1709", "str"), (True, "bool")]
    )
    def test_nfr_6_1_rejects_anything_but_decimal(self, amount: object, type_name: str) -> None:
        with pytest.raises(TypeError, match=f"^amount must be a Decimal, not {type_name}$"):
            Money(amount, "EUR")  # type: ignore[arg-type]

    @pytest.mark.parametrize("amount", ["NaN", "sNaN", "Infinity", "-Infinity"])
    def test_rejects_non_realistic_amounts(self, amount: str) -> None:
        message = f"amount must be finite, got {Decimal(amount)}"
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            Money(Decimal(amount), "EUR")

    @pytest.mark.parametrize("currency", ["eur", "EU", "EURO", "", "E1R", " EUR"])
    def test_rejects_currency_not_an_iso_code(self, currency: str) -> None:
        message = f"currency must be an ISO 4217 code such as EUR, got {currency!r}"
        with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
            Money(Decimal(1), currency)

    def test_rejects_a_currency_that_is_not_text(self) -> None:
        with pytest.raises(TypeError, match=r"^currency must be a str, not NoneType$"):
            Money(Decimal(1), None)  # type: ignore[arg-type]

    def test_equal_amounts_with_different_scale_are_equal(self) -> None:
        assert eur("10") == eur("10.00")
        assert hash(eur("10")) == hash(eur("10.00"))

    def test_same_amount_in_different_currencies_is_not_equal(self) -> None:
        assert eur("10") != Money(Decimal(10), "USD")


class TestArithmetic:
    def test_adds_amounts(self) -> None:
        assert eur("1709.50") + eur("210") == eur("1919.50")

    def test_subtracts_amounts(self) -> None:
        assert eur("1799") - eur("1709") == eur("90")

    def test_subtraction_can_go_negative(self) -> None:
        assert eur("10") - eur("15") == eur("-5")

    @pytest.mark.parametrize("operation", [Money.__add__, Money.__sub__])
    def test_nfr_6_1_refuses_mixed_currencies(self, operation: object) -> None:
        with pytest.raises(CurrencyMismatchError, match=r"^cannot combine EUR with USD$"):
            operation(eur("1"), Money(Decimal(1), "USD"))  # type: ignore[operator]

    @pytest.mark.parametrize("other", [1, Decimal(1), 1.0, "1"])
    def test_refuses_plain_numbers(self, other: object) -> None:
        with pytest.raises(TypeError):
            eur("1") + other
        with pytest.raises(TypeError):
            eur("1") - other


class TestOrdering:
    def test_compares_amounts(self) -> None:
        cheap, dear = eur("1709"), eur("1799")

        assert cheap < dear
        assert cheap <= dear
        assert dear > cheap
        assert dear >= cheap
        assert not dear < cheap
        assert not dear <= cheap
        assert not cheap > dear
        assert not cheap >= dear

    def test_equal_amounts_are_both_at_most_and_at_least(self) -> None:
        assert eur("10") <= eur("10.00")
        assert eur("10") >= eur("10.00")
        assert not eur("10") < eur("10.00")
        assert not eur("10") > eur("10.00")

    @pytest.mark.parametrize("operation", [Money.__lt__, Money.__le__, Money.__gt__, Money.__ge__])
    def test_nfr_6_1_refuses_comparison_across_currencies(self, operation: object) -> None:
        with pytest.raises(CurrencyMismatchError):
            operation(eur("1"), Money(Decimal(1), "USD"))  # type: ignore[operator]

    @pytest.mark.parametrize("operation", [Money.__lt__, Money.__le__, Money.__gt__, Money.__ge__])
    def test_does_not_compare_with_plain_numbers(self, operation: object) -> None:
        assert operation(eur("1"), Decimal(2)) is NotImplemented  # type: ignore[operator]

    def test_comparison_with_a_plain_number_raises(self) -> None:
        with pytest.raises(TypeError):
            assert eur("1") < 2


def test_mismatch_error_names_both_currencies() -> None:
    error = CurrencyMismatchError("EUR", "USD")

    assert (error.left, error.right) == ("EUR", "USD")
    assert str(error) == "cannot combine EUR with USD"


@pytest.mark.parametrize(
    ("amount", "text"),
    [("1709.50", "1709.50 EUR"), ("1E+3", "1000 EUR"), ("-5", "-5 EUR"), ("-0", "0 EUR")],
)
def test_formats_amount_then_currency_in_plain_notation(amount: str, text: str) -> None:
    assert str(eur(amount)) == text


# Property tests are module-level: Hypothesis rejects a test method whose class is
# instantiated again when the suite reruns in one process (mutmut, pytest --count).
@given(realistic_amounts, realistic_amounts)
def test_addition_is_commutative(a: Decimal, b: Decimal) -> None:
    assert Money(a, "EUR") + Money(b, "EUR") == Money(b, "EUR") + Money(a, "EUR")


@given(realistic_amounts, realistic_amounts)
def test_subtraction_undoes_addition(a: Decimal, b: Decimal) -> None:
    assert Money(a, "EUR") + Money(b, "EUR") - Money(b, "EUR") == Money(a, "EUR")
