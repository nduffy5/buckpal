"""Money value object — a frozen (immutable) Pydantic model."""
from pydantic import BaseModel


class Money(BaseModel):
    """Represents a monetary amount as an integer (e.g. cents or whole units)."""

    model_config = {"frozen": True}

    amount: int

    @classmethod
    def zero(cls) -> "Money":
        return cls(amount=0)

    def add(self, other: "Money") -> "Money":
        return Money(amount=self.amount + other.amount)

    def subtract(self, other: "Money") -> "Money":
        return Money(amount=self.amount - other.amount)

    def negate(self) -> "Money":
        return Money(amount=-self.amount)

    def is_positive_or_zero(self) -> bool:
        return self.amount >= 0

    def is_negative(self) -> bool:
        return self.amount < 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def __add__(self, other: "Money") -> "Money":
        return self.add(other)

    def __sub__(self, other: "Money") -> "Money":
        return self.subtract(other)

    def __neg__(self) -> "Money":
        return self.negate()
