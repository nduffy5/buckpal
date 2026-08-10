"""ActivityWindow domain model."""
from dataclasses import dataclass, field
from typing import List

from domain_service.models.activity import Activity
from domain_service.models.money import Money


@dataclass
class ActivityWindow:
    """A window of account activities."""

    activities: List[Activity] = field(default_factory=list)

    def calculate_balance(self, account_id: int) -> Money:
        """
        Calculate the net balance contribution of this window for the given account.

        Credits (activities where account is the target) are positive;
        debits (activities where account is the source) are negative.
        """
        deposit_balance = sum(
            (a.money.amount for a in self.activities if a.target_account_id == account_id),
            0,
        )
        withdrawal_balance = sum(
            (a.money.amount for a in self.activities if a.source_account_id == account_id),
            0,
        )
        return Money(deposit_balance - withdrawal_balance)

    def add_activity(self, activity: Activity) -> None:
        """Append an activity to this window."""
        self.activities.append(activity)
