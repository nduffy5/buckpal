"""Account domain model."""
from __future__ import annotations

from dataclasses import dataclass

from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow
from domain_service.models.money import Money


@dataclass
class Account:
    """An account that holds a baseline balance and an ActivityWindow.

    The total balance is the sum of the baseline_balance and the net
    balance contribution of the activity_window for this account.

    Attributes:
        id: Unique identifier for the account.
        baseline_balance: The balance before the first activity in the window.
        activity_window: The window of latest activities on this account.
    """

    id: int
    baseline_balance: Money
    activity_window: ActivityWindow

    def calculate_balance(self) -> Money:
        """Return the total balance: baseline_balance + activity_window balance."""
        return self.baseline_balance + self.activity_window.calculate_balance(self.id)

    def _may_withdraw(self, money: Money) -> bool:
        """Return True if withdrawing *money* would not make the balance negative."""
        return (self.calculate_balance() + money.negate()).is_positive_or_zero()

    def withdraw(self, money: Money, target_account_id: int) -> bool:
        """Attempt to withdraw *money* to *target_account_id*.

        Returns:
            True if the withdrawal succeeded (balance remains non-negative),
            False if the balance would go negative (activity window unchanged).
        """
        if not self._may_withdraw(money):
            return False

        debit = Activity(
            owner_account_id=self.id,
            source_account_id=self.id,
            target_account_id=target_account_id,
            money=money,
        )
        self.activity_window.add_activity(debit)
        return True

    def deposit(self, money: Money, source_account_id: int) -> bool:
        """Deposit *money* from *source_account_id* into this account.

        Always succeeds.

        Returns:
            True always.
        """
        credit = Activity(
            owner_account_id=self.id,
            source_account_id=source_account_id,
            target_account_id=self.id,
            money=money,
        )
        self.activity_window.add_activity(credit)
        return True
