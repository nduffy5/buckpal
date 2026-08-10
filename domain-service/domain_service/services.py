"""
Python port of the BuckPal application services.

SendMoneyService  – mirrors Java SendMoneyService
GetAccountBalanceService – mirrors Java GetAccountBalanceService
"""
from __future__ import annotations

from domain_service.domain import (
    Account,
    InsufficientFundsException,
    Money,
    ThresholdExceededException,
)


class SendMoneyService:
    """
    Executes a money transfer between two Account objects.

    Unlike the Java version this service does NOT interact with a database;
    the caller is responsible for loading and persisting accounts.  The
    service mutates the Account objects in-place and returns the new
    activities that were appended so the Java persistence layer can store
    them.
    """

    def __init__(self, transfer_threshold: int) -> None:
        self._threshold = Money.of(transfer_threshold)

    def execute(
        self,
        source_account: Account,
        target_account: Account,
        money: Money,
    ) -> list:
        """
        Transfer *money* from *source_account* to *target_account*.

        Returns the list of new Activity objects that were appended to the
        accounts' activity windows.

        Raises:
            ThresholdExceededException: if *money* exceeds the configured threshold.
            InsufficientFundsException: if *source_account* has insufficient balance.
        """
        self._check_threshold(money)

        # Record the count of activities before the transfer so we can
        # return only the newly added ones.
        source_before = len(source_account.activity_window.activities)
        target_before = len(target_account.activity_window.activities)

        if not source_account.withdraw(money, target_account.account_id):
            raise InsufficientFundsException(source_account.account_id, money)

        target_account.deposit(money, source_account.account_id)

        new_activities = (
            source_account.activity_window.activities[source_before:]
            + target_account.activity_window.activities[target_before:]
        )
        return new_activities

    def _check_threshold(self, money: Money) -> None:
        if money.is_greater_than(self._threshold):
            raise ThresholdExceededException(self._threshold, money)


class GetAccountBalanceService:
    """Calculates the balance of an Account from its state."""

    def get_balance(self, account: Account) -> Money:
        return account.calculate_balance()
