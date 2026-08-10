"""Domain services implementing the use cases."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from domain_service.exceptions import InsufficientFundsException, ThresholdExceededException
from domain_service.models import Account, Activity, ActivityWindow


def _activity_from_dict(data: dict) -> Activity:
    """Convert a dict (from request payload) to an Activity domain object."""
    ts = data["timestamp"]
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts)
    return Activity(
        id=data.get("id"),
        owner_account_id=data["owner_account_id"],
        source_account_id=data["source_account_id"],
        target_account_id=data["target_account_id"],
        timestamp=ts,
        amount=data["amount"],
    )


class SendMoneyService:
    """Service that executes a money transfer between two accounts.

    This is a pure domain service – it does not touch any persistence layer.
    The caller is responsible for providing fully-hydrated Account objects and
    for persisting the new activities returned after a successful transfer.
    """

    def __init__(self, transfer_threshold: int) -> None:
        self._threshold = transfer_threshold

    def execute(
        self,
        source_account_id: int,
        target_account_id: int,
        amount: int,
        source_baseline_balance: int,
        target_baseline_balance: int,
        source_activities: list[dict],
        target_activities: list[dict],
    ) -> tuple[list[Activity], list[Activity]]:
        """Execute the transfer and return (source_new_activities, target_new_activities).

        Raises:
            ThresholdExceededException: if amount > transfer_threshold.
            InsufficientFundsException: if source account has insufficient balance.
        """
        # 1. Check threshold
        if amount > self._threshold:
            raise ThresholdExceededException(threshold=self._threshold, actual=amount)

        # 2. Reconstruct Account objects from the request payload
        src_window = ActivityWindow(
            activities=[_activity_from_dict(a) for a in source_activities]
        )
        tgt_window = ActivityWindow(
            activities=[_activity_from_dict(a) for a in target_activities]
        )

        source_account = Account.with_id(
            account_id=source_account_id,
            baseline_balance=source_baseline_balance,
            activity_window=src_window,
        )
        target_account = Account.with_id(
            account_id=target_account_id,
            baseline_balance=target_baseline_balance,
            activity_window=tgt_window,
        )

        # 3. Record the count of existing activities so we can identify new ones
        src_before = len(src_window.activities)
        tgt_before = len(tgt_window.activities)

        # 4. Perform the transfer
        if not source_account.withdraw(amount, target_account_id):
            raise InsufficientFundsException(
                account_id=source_account_id,
                required=amount,
                available=source_account.calculate_balance(),
            )

        target_account.deposit(amount, source_account_id)

        # 5. Extract only the NEW activities (appended after the transfer)
        source_new = src_window.activities[src_before:]
        target_new = tgt_window.activities[tgt_before:]

        return source_new, target_new


class GetAccountBalanceService:
    """Service that calculates the balance of an account from its state."""

    def calculate_balance(
        self,
        account_id: int,
        baseline_balance: int,
        activities: list[dict],
    ) -> int:
        """Calculate and return the account balance."""
        window = ActivityWindow(
            activities=[_activity_from_dict(a) for a in activities]
        )
        account = Account.with_id(
            account_id=account_id,
            baseline_balance=baseline_balance,
            activity_window=window,
        )
        return account.calculate_balance()
