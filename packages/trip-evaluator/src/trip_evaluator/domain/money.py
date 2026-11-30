"""Amounts of money with an explicit currency (NFR-6.1)."""

import re
from dataclasses import dataclass
from decimal import Decimal

from trip_evaluator.domain._checks import require_decimal

_CURRENCY_CODE = re.compile(r"[A-Z]{3}")


class CurrencyMismatchError(ValueError):
    """Two amounts in different currencies were combined or compared."""

    def __init__(self, left: str, right: str) -> None:
        """Record the two currencies involved."""
        super().__init__(f"cannot combine {left} with {right}")
        self.left = left
        self.right = right


@dataclass(frozen=True, slots=True)
class Money:
    """An exact amount in one currency.

    Amounts are `Decimal` only, so binary floating-point rounding never reaches a
    price. Arithmetic and ordering are defined only between amounts in the same
    currency. Results are exact while they fit the `decimal` context precision
    (28 significant digits by default), far beyond any price.

    Attributes:
        amount: The amount, finite, possibly negative (a difference of prices).
        currency: The ISO 4217 code, such as `EUR`.
    """

    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        """Reject floats, non-finite amounts and malformed currency codes."""
        require_decimal(self.amount, "amount")
        if not self.amount.is_finite():
            msg = f"amount must be finite, got {self.amount}"
            raise ValueError(msg)
        if _CURRENCY_CODE.fullmatch(self.currency) is None:
            msg = f"currency must be an ISO 4217 code such as EUR, got {self.currency!r}"
            raise ValueError(msg)

    def __add__(self, other: object) -> "Money":
        """Return the sum of two amounts in the same currency."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: object) -> "Money":
        """Return the difference of two amounts in the same currency."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __lt__(self, other: object) -> bool:
        """Return whether this amount is smaller than `other`."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount < other.amount

    def __le__(self, other: object) -> bool:
        """Return whether this amount is at most `other`."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: object) -> bool:
        """Return whether this amount is larger than `other`."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: object) -> bool:
        """Return whether this amount is at least `other`."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount >= other.amount

    def __str__(self) -> str:
        """Format as `1709.50 EUR`."""
        return f"{self.amount} {self.currency}"

    def _require_same_currency(self, other: "Money") -> None:
        if other.currency != self.currency:
            raise CurrencyMismatchError(self.currency, other.currency)
