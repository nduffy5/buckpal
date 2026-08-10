"""Money domain value object.

Wraps a non-negative integer amount (minor currency units) and provides
add, subtract, and comparison operations. Immutable by design.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    """Immutable value object representing a monetary amount in minor currency units."""

    amount: int

    # Class-level constant — defined after the class body via a class variable
    # assignment so that it can reference the class itself.

    def __post_init__(self) -> None:
        if not isinstance(self.amount, int):
            raise TypeError(f"amount must be an int, got {type(self.amount)!r}")
        if self.amount < 0:
            raise ValueError(
                f"Money amount must be non-negative, got {self.amount}"
            )

    # ------------------------------------------------------------------
    # Factory
    # ------------------------------------------------------------------

    @classmethod
    def of(cls, value: int) -> "Money":
        """Create a Money instance from an integer value (minor currency units)."""
        return cls(amount=value)

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------

    def add(self, other: "Money") -> "Money":
        """Return a new Money whose amount is self + other."""
        return Money(amount=self.amount + other.amount)

    def subtract(self, other: "Money") -> "Money":
        """Return a new Money whose amount is self - other.

        Raises ValueError if the result would be negative.
        """
        result = self.amount - other.amount
        if result < 0:
            raise ValueError(
                f"Cannot subtract {other.amount} from {self.amount}: "
                "result would be negative"
            )
        return Money(amount=result)

    # ------------------------------------------------------------------
    # Comparisons / predicates
    # ------------------------------------------------------------------

    def is_positive_or_zero(self) -> bool:
        """Return True if amount >= 0 (always True given the invariant, but explicit)."""
        return self.amount >= 0

    def is_positive(self) -> bool:
        """Return True if amount > 0."""
        return self.amount > 0

    def is_negative(self) -> bool:
        """Return True if amount < 0 (always False given the invariant)."""
        return self.amount < 0

    def is_greater_than_or_equal_to(self, other: "Money") -> bool:
        """Return True if self.amount >= other.amount."""
        return self.amount >= other.amount

    def is_greater_than(self, other: "Money") -> bool:
        """Return True if self.amount > other.amount."""
        return self.amount > other.amount


# Class-level ZERO constant (must be defined after the class so Money exists)
Money.ZERO = Money.of(0)  # type: ignore[attr-defined]
