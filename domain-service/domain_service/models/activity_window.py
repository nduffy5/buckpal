"""ActivityWindow — a thin Python port of the Java ActivityWindow class."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from domain_service.models.money import Money
from domain_service.models.activity import Activity


@dataclass
class ActivityWindow:
    """A window of account activities."""

    activities: List[Activity] = field(default_factory=list)

    # ------------------------------------------------------------------
    # Timestamps
    # ------------------------------------------------------------------

    def get_start_timestamp(self) -> datetime:
        if not self.activities:
            raise ValueError("ActivityWindow is empty")
        return min(a.timestamp for a in self.activities)

    def get_end_timestamp(self) -> datetime:
        if not self.activities:
            raise ValueError("ActivityWindow is empty")
        return max(a.timestamp for a in self.activities)

    # ------------------------------------------------------------------
    # Balance calculation
    # ------------------------------------------------------------------

    def calculate_balance(self, account_id: "AccountId") -> Money:  # type: ignore[name-defined]
        """
        Calculates the net balance contribution of this window for *account_id*.

        Deposits (activities where account_id is the target) are positive;
        withdrawals (activities where account_id is the source) are negative.
        """
        deposit_balance = Money.zero()
        for activity in self.activities:
            if activity.target_account_id == account_id:
                deposit_balance = Money.add(deposit_balance, activity.money)

        withdrawal_balance = Money.zero()
        for activity in self.activities:
            if activity.source_account_id == account_id:
                withdrawal_balance = Money.add(withdrawal_balance, activity.money)

        return Money.add(deposit_balance, withdrawal_balance.negate())

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    def add_activity(self, activity: Activity) -> None:
        self.activities.append(activity)
