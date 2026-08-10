"""ActivityWindow domain model."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from domain_service.models.activity import Activity
from domain_service.models.money import Money


@dataclass
class ActivityWindow:
    """A window of account activities.

    Holds a list of Activity objects and can calculate the net balance
    contribution for a given account.
    """

    activities: List[Activity] = field(default_factory=list)

    def calculate_balance(self, account_id: int) -> Money:
        """Return the net balance contribution of this window for account_id.

        Credits (activities where target_account_id == account_id) are positive;
        debits (activities where source_account_id == account_id) are negative.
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
