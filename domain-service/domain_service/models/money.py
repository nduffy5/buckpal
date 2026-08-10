"""Money value object."""
from pydantic import BaseModel


class Money(BaseModel):
    """Immutable value object representing an amount of money."""

    model_config = {"frozen": True}

    amount: int

    def __init__(self, amount: int = 0, **data):
        super().__init__(amount=amount, **data)

    def add(self, other: "Money") -> "Money":
        return Money(self.amount + other.amount)

    def subtract(self, other: "Money") -> "Money":
        return Money(self.amount - other.amount)

    def negate(self) -> "Money":
        return Money(-self.amount)

    def is_positive_or_zero(self) -> bool:
        return self.amount >= 0

    def is_negative(self) -> bool:
        return self.amount < 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Money):
            return self.amount == other.amount
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self.amount)

    def __repr__(self) -> str:
        return f"Money({self.amount})"
