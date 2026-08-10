"""Money value object — a thin Python port of the Java Money class."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    """Immutable value object representing an amount of money."""

    amount: int  # stored as integer (cents / smallest unit)

    # ------------------------------------------------------------------
    # Factory helpers
    # ------------------------------------------------------------------

    @staticmethod
    def of(value: int) -> "Money":
        return Money(amount=value)

    @staticmethod
    def zero() -> "Money":
        return Money(amount=0)

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------

    @staticmethod
    def add(a: "Money", b: "Money") -> "Money":
        return Money(amount=a.amount + b.amount)

    @staticmethod
    def subtract(a: "Money", b: "Money") -> "Money":
        return Money(amount=a.amount - b.amount)

    def plus(self, other: "Money") -> "Money":
        return Money(amount=self.amount + other.amount)

    def minus(self, other: "Money") -> "Money":
        return Money(amount=self.amount - other.amount)

    def negate(self) -> "Money":
        return Money(amount=-self.amount)

    # ------------------------------------------------------------------
    # Predicates
    # ------------------------------------------------------------------

    def is_positive_or_zero(self) -> bool:
        return self.amount >= 0

    def is_negative(self) -> bool:
        return self.amount < 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def is_greater_than_or_equal_to(self, other: "Money") -> bool:
        return self.amount >= other.amount

    def is_greater_than(self, other: "Money") -> bool:
        return self.amount > other.amount

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:  # pragma: no cover
        return f"Money(amount={self.amount})"
