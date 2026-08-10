"""Money value object."""
from __future__ import annotations


class Money:
    """Represents a monetary amount as an integer value."""

    ZERO: "Money"

    def __init__(self, amount: int) -> None:
        self._amount = int(amount)

    @property
    def amount(self) -> int:
        return self._amount

    def is_positive_or_zero(self) -> bool:
        return self._amount >= 0

    def is_negative(self) -> bool:
        return self._amount < 0

    def is_positive(self) -> bool:
        return self._amount > 0

    def is_greater_than_or_equal_to(self, other: "Money") -> bool:
        return self._amount >= other._amount

    def is_greater_than(self, other: "Money") -> bool:
        return self._amount > other._amount

    def negate(self) -> "Money":
        return Money(-self._amount)

    def plus(self, other: "Money") -> "Money":
        return Money(self._amount + other._amount)

    def minus(self, other: "Money") -> "Money":
        return Money(self._amount - other._amount)

    @staticmethod
    def add(a: "Money", b: "Money") -> "Money":
        return Money(a._amount + b._amount)

    @staticmethod
    def subtract(a: "Money", b: "Money") -> "Money":
        return Money(a._amount - b._amount)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return self._amount == other._amount

    def __repr__(self) -> str:
        return f"Money({self._amount})"

    def __hash__(self) -> int:
        return hash(self._amount)


Money.ZERO = Money(0)
