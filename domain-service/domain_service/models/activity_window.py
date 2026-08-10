"""ActivityWindow domain model — a window of account activities."""
from __future__ import annotations

from typing import List

from pydantic import BaseModel

from domain_service.models.activity import Activity
from domain_service.models.money import Money


class ActivityWindow(BaseModel):
    """Mutable collection of Activity records with balance computation."""

    activities: List[Activity] = []

    def __init__(self, activities: List[Activity] = None, **data):
        if activities is not None:
            data["activities"] = activities
        super().__init__(**data)

    def calculate_balance(self, account_id: int) -> Money:
        """
        Compute the net balance contribution for the given account within
        this window: sum of credits (target == account_id) minus sum of
        debits (source == account_id).
        """
        deposit_balance = Money(0)
        for activity in self.activities:
            if activity.target_account_id == account_id:
                deposit_balance = deposit_balance.add(activity.money)

        withdrawal_balance = Money(0)
        for activity in self.activities:
            if activity.source_account_id == account_id:
                withdrawal_balance = withdrawal_balance.add(activity.money)

        return deposit_balance.add(withdrawal_balance.negate())
