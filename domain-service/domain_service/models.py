"""Domain model classes mirroring the Java hexagonal architecture domain layer."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Activity:
    """A money transfer activity between accounts."""

    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    amount: int
    id: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "owner_account_id": self.owner_account_id,
            "source_account_id": self.source_account_id,
            "target_account_id": self.target_account_id,
            "timestamp": self.timestamp.isoformat(),
            "amount": self.amount,
        }


@dataclass
class ActivityWindow:
    """A window of account activities."""

    activities: list[Activity] = field(default_factory=list)

    def calculate_balance(self, account_id: int) -> int:
        deposit_balance = sum(
            a.amount for a in self.activities if a.target_account_id == account_id
        )
        withdrawal_balance = sum(
            a.amount for a in self.activities if a.source_account_id == account_id
        )
        return deposit_balance - withdrawal_balance

    def add_activity(self, activity: Activity) -> None:
        self.activities.append(activity)

    def get_activities(self) -> list[Activity]:
        return list(self.activities)


@dataclass
class Account:
    """An account that holds a certain amount of money.

    An Account object only contains a window of the latest account activities.
    The total balance is the sum of a baseline balance (valid before the first
    activity in the window) and the sum of the activity values.
    """

    id: Optional[int]
    baseline_balance: int
    activity_window: ActivityWindow

    @classmethod
    def with_id(
        cls,
        account_id: int,
        baseline_balance: int,
        activity_window: ActivityWindow,
    ) -> "Account":
        return cls(id=account_id, baseline_balance=baseline_balance, activity_window=activity_window)

    @classmethod
    def without_id(
        cls,
        baseline_balance: int,
        activity_window: ActivityWindow,
    ) -> "Account":
        return cls(id=None, baseline_balance=baseline_balance, activity_window=activity_window)

    def calculate_balance(self) -> int:
        return self.baseline_balance + self.activity_window.calculate_balance(self.id)

    def withdraw(self, amount: int, target_account_id: int) -> bool:
        if not self._may_withdraw(amount):
            return False
        activity = Activity(
            owner_account_id=self.id,
            source_account_id=self.id,
            target_account_id=target_account_id,
            timestamp=datetime.now(),
            amount=amount,
        )
        self.activity_window.add_activity(activity)
        return True

    def deposit(self, amount: int, source_account_id: int) -> bool:
        activity = Activity(
            owner_account_id=self.id,
            source_account_id=source_account_id,
            target_account_id=self.id,
            timestamp=datetime.now(),
            amount=amount,
        )
        self.activity_window.add_activity(activity)
        return True

    def _may_withdraw(self, amount: int) -> bool:
        return (self.calculate_balance() - amount) >= 0
