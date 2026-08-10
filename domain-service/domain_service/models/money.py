"""Money value object."""
from pydantic import BaseModel


class Money(BaseModel, frozen=True):
    """Immutable value object representing a monetary amount."""

    amount: int

    def __add__(self, other: "Money") -> "Money":
        return Money(amount=self.amount + other.amount)

    def __sub__(self, other: "Money") -> "Money":
        return Money(amount=self.amount - other.amount)

    def negate(self) -> "Money":
        return Money(amount=-self.amount)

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

    @classmethod
    def zero(cls) -> "Money":
        return cls(amount=0)
