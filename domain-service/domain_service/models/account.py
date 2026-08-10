"""Account domain model — a thin Python port of the Java Account class."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from domain_service.models.money import Money
from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow


@dataclass(frozen=True)
class AccountId:
    """Strongly-typed wrapper for an account's primary key."""

    value: int


@dataclass
class Account:
    """
    An account that holds a certain amount of money.

    Only a window of the latest activities is kept in memory.  The total
    balance is the sum of the *baseline_balance* (valid before the first
    activity in the window) and the net of all activities in the window.
    """

    _id: Optional[AccountId]
    baseline_balance: Money
    activity_window: ActivityWindow

    # ------------------------------------------------------------------
    # Factory helpers (mirror Java's static factory methods)
    # ------------------------------------------------------------------

    @classmethod
    def without_id(
        cls,
        baseline_balance: Money,
        activity_window: ActivityWindow,
    ) -> "Account":
        """Create a new, not-yet-persisted Account (no ID)."""
        return cls(_id=None, baseline_balance=baseline_balance, activity_window=activity_window)

    @classmethod
    def with_id(
        cls,
        account_id: AccountId,
        baseline_balance: Money,
        activity_window: ActivityWindow,
    ) -> "Account":
        """Reconstitute a persisted Account from storage."""
        return cls(_id=account_id, baseline_balance=baseline_balance, activity_window=activity_window)

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    def get_id(self) -> Optional[AccountId]:
        return self._id

    # ------------------------------------------------------------------
    # Balance
    # ------------------------------------------------------------------

    def calculate_balance(self) -> Money:
        """
        Calculates the total balance by adding the activity-window net to
        the baseline balance.
        """
        return Money.add(
            self.baseline_balance,
            self.activity_window.calculate_balance(self._id),
        )

    # ------------------------------------------------------------------
    # Transfers
    # ------------------------------------------------------------------

    def withdraw(self, money: Money, target_account_id: AccountId) -> bool:
        """
        Tries to withdraw *money* from this account.

        Returns True on success, False if the account has insufficient funds.
        """
        if not self._may_withdraw(money):
            return False

        activity = Activity(
            owner_account_id=self._id,
            source_account_id=self._id,
            target_account_id=target_account_id,
            timestamp=datetime.now(),
            money=money,
        )
        self.activity_window.add_activity(activity)
        return True

    def deposit(self, money: Money, source_account_id: AccountId) -> bool:
        """Deposits *money* into this account.  Always succeeds."""
        activity = Activity(
            owner_account_id=self._id,
            source_account_id=source_account_id,
            target_account_id=self._id,
            timestamp=datetime.now(),
            money=money,
        )
        self.activity_window.add_activity(activity)
        return True

    def _may_withdraw(self, money: Money) -> bool:
        return Money.add(self.calculate_balance(), money.negate()).is_positive_or_zero()
