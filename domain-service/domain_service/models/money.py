"""Money value object."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    """Represents a monetary amount as an integer (e.g. cents)."""

    amount: int

    def is_positive_or_zero(self) -> bool:
        return self.amount >= 0

    def is_negative(self) -> bool:
        return self.amount < 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def negate(self) -> "Money":
        return Money(-self.amount)

    def __add__(self, other: "Money") -> "Money":
        return Money(self.amount + other.amount)

    def __sub__(self, other: "Money") -> "Money":
        return Money(self.amount - other.amount)

    def __repr__(self) -> str:
        return f"Money({self.amount})"
