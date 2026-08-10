"""
Python port of the BuckPal domain model.

Mirrors the Java classes:
  - Money
  - Activity
  - ActivityWindow
  - Account
  - ThresholdExceededException
  - InsufficientFundsException
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


# ---------------------------------------------------------------------------
# Money
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Money:
    amount: int  # integer cents / units (mirrors BigInteger in Java)

    def is_positive_or_zero(self) -> bool:
        return self.amount >= 0

    def is_negative(self) -> bool:
        return self.amount < 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def is_greater_than(self, other: "Money") -> bool:
        return self.amount > other.amount

    def negate(self) -> "Money":
        return Money(amount=-self.amount)

    def plus(self, other: "Money") -> "Money":
        return Money(amount=self.amount + other.amount)

    def minus(self, other: "Money") -> "Money":
        return Money(amount=self.amount - other.amount)

    @staticmethod
    def add(a: "Money", b: "Money") -> "Money":
        return Money(amount=a.amount + b.amount)

    @staticmethod
    def of(value: int) -> "Money":
        return Money(amount=value)


# Module-level constant (mirrors Java's Money.ZERO)
MONEY_ZERO = Money(amount=0)


# ---------------------------------------------------------------------------
# Activity
# ---------------------------------------------------------------------------

@dataclass
class Activity:
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    amount: int  # positive integer
    activity_id: Optional[int] = None


# ---------------------------------------------------------------------------
# ActivityWindow
# ---------------------------------------------------------------------------

@dataclass
class ActivityWindow:
    activities: list = field(default_factory=list)  # list[Activity]

    def calculate_balance(self, account_id: int) -> Money:
        deposit_balance = sum(
            a.amount for a in self.activities if a.target_account_id == account_id
        )
        withdrawal_balance = sum(
            a.amount for a in self.activities if a.source_account_id == account_id
        )
        return Money(amount=deposit_balance - withdrawal_balance)

    def add_activity(self, activity: Activity) -> None:
        self.activities.append(activity)

    def get_activities(self) -> list:
        return list(self.activities)


# ---------------------------------------------------------------------------
# Account
# ---------------------------------------------------------------------------

@dataclass
class Account:
    account_id: Optional[int]
    baseline_balance: Money
    activity_window: ActivityWindow

    def calculate_balance(self) -> Money:
        return Money.add(
            self.baseline_balance,
            self.activity_window.calculate_balance(self.account_id),
        )

    def withdraw(self, money: Money, target_account_id: int) -> bool:
        if not self._may_withdraw(money):
            return False
        activity = Activity(
            owner_account_id=self.account_id,
            source_account_id=self.account_id,
            target_account_id=target_account_id,
            timestamp=datetime.now(timezone.utc),
            amount=money.amount,
        )
        self.activity_window.add_activity(activity)
        return True

    def deposit(self, money: Money, source_account_id: int) -> bool:
        activity = Activity(
            owner_account_id=self.account_id,
            source_account_id=source_account_id,
            target_account_id=self.account_id,
            timestamp=datetime.now(timezone.utc),
            amount=money.amount,
        )
        self.activity_window.add_activity(activity)
        return True

    def _may_withdraw(self, money: Money) -> bool:
        return Money.add(self.calculate_balance(), money.negate()).is_positive_or_zero()


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class ThresholdExceededException(Exception):
    """Raised when a transfer amount exceeds the configured threshold."""

    def __init__(self, threshold: Money, actual: Money) -> None:
        super().__init__(
            f"Maximum threshold for transferring money exceeded: "
            f"tried to transfer {actual.amount} but threshold is {threshold.amount}!"
        )
        self.threshold = threshold
        self.actual = actual


class InsufficientFundsException(Exception):
    """Raised when the source account has insufficient funds."""

    def __init__(self, source_account_id: int, amount: Money) -> None:
        super().__init__(
            f"Insufficient funds on account {source_account_id} "
            f"to transfer {amount.amount}."
        )
        self.source_account_id = source_account_id
        self.amount = amount
