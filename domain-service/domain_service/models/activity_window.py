"""ActivityWindow domain model — a sliding window of account activities."""
from __future__ import annotations

from typing import List

from pydantic import BaseModel

from domain_service.models.activity import Activity
from domain_service.models.money import Money


class ActivityWindow(BaseModel):
    """A mutable window of :class:`Activity` records.

    The window is the primary vehicle for computing an account's balance
    contribution from its recent activity history.
    """

    activities: List[Activity] = []

    def calculate_balance(self, account_id: int) -> Money:
        """Return the net balance contribution for *account_id* within this window.

        Credits (activities where ``target_account_id == account_id``) are
        summed, then debits (activities where ``source_account_id == account_id``)
        are subtracted.  An empty window returns ``Money(amount=0)``.
        """
        deposit_balance = sum(
            (a.money.amount for a in self.activities if a.target_account_id == account_id),
            start=0,
        )
        withdrawal_balance = sum(
            (a.money.amount for a in self.activities if a.source_account_id == account_id),
            start=0,
        )
        return Money(amount=deposit_balance - withdrawal_balance)

    def add_activity(self, activity: Activity) -> None:
        """Append *activity* to this window."""
        self.activities.append(activity)
