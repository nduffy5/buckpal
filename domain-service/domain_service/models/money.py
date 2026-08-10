"""Money domain value object.

Wraps a non-negative integer amount in minor currency units,
mirroring the Java BigInteger-based Money class semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class Money:
    """Immutable value object representing a monetary amount in minor currency units.

    The amount must always be non-negative (>= 0).
    """

    amount: int

    # Class-level constant — not a dataclass field.
    ZERO: ClassVar["Money"]

    def __post_init__(self) -> None:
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
        return cls(value)

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------

    def add(self, other: "Money") -> "Money":
        """Return a new Money equal to self + other."""
        return Money(self.amount + other.amount)

    def subtract(self, other: "Money") -> "Money":
        """Return a new Money equal to self - other.

        Raises:
            ValueError: if the result would be negative.
        """
        result = self.amount - other.amount
        if result < 0:
            raise ValueError(
                f"Cannot subtract {other.amount} from {self.amount}: result would be negative."
            )
        return Money(result)

    # ------------------------------------------------------------------
    # Predicates
    # ------------------------------------------------------------------

    def is_positive_or_zero(self) -> bool:
        """Return True if amount >= 0 (always True for valid Money instances)."""
        return self.amount >= 0

    def is_positive(self) -> bool:
        """Return True if amount > 0."""
        return self.amount > 0

    def is_negative(self) -> bool:
        """Return True if amount < 0 (always False for valid Money instances)."""
        return self.amount < 0

    def is_greater_than_or_equal_to(self, other: "Money") -> bool:
        """Return True if self.amount >= other.amount."""
        return self.amount >= other.amount

    def is_greater_than(self, other: "Money") -> bool:
        """Return True if self.amount > other.amount."""
        return self.amount > other.amount


# Attach the ZERO constant after the class is fully defined.
Money.ZERO = Money(0)
