"""Account domain model."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow
from domain_service.models.money import Money


@dataclass
class Account:
    """
    An account that holds a certain amount of money.

    An Account object only contains a window of the latest account activities.
    The total balance of the account is the sum of a baseline balance that was
    valid before the first activity in the window and the sum of the activity
    values within the window.
    """

    id: int
    baseline_balance: Money
    activity_window: ActivityWindow

    def calculate_balance(self) -> Money:
        """Return baseline_balance + activity_window.calculate_balance(self.id)."""
        return self.baseline_balance + self.activity_window.calculate_balance(self.id)

    def withdraw(self, money: Money, target_account_id: int) -> bool:
        """
        Try to withdraw *money* from this account to *target_account_id*.

        Returns True and appends a debit Activity if the balance would remain
        non-negative; returns False without modifying the window otherwise.
        """
        if not self._may_withdraw(money):
            return False

        activity = Activity(
            owner_account_id=self.id,
            source_account_id=self.id,
            target_account_id=target_account_id,
            money=money,
            timestamp=datetime.now(),
        )
        self.activity_window.add_activity(activity)
        return True

    def deposit(self, money: Money, source_account_id: int) -> bool:
        """
        Deposit *money* from *source_account_id* into this account.

        Always appends a credit Activity and returns True.
        """
        activity = Activity(
            owner_account_id=self.id,
            source_account_id=source_account_id,
            target_account_id=self.id,
            money=money,
            timestamp=datetime.now(),
        )
        self.activity_window.add_activity(activity)
        return True

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _may_withdraw(self, money: Money) -> bool:
        """Return True if withdrawing *money* would leave the balance >= 0."""
        return (self.calculate_balance() + money.negate()).is_positive_or_zero()
