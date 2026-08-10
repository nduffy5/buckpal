"""
Tests for GetAccountBalanceService.

Covers:
- Account with zero activities returns baseline balance
- Account with mixed activities returns correct net balance
"""
import pytest
from datetime import datetime
from domain_service.models.money import Money
from domain_service.models.activity import Activity, ActivityId
from domain_service.models.activity_window import ActivityWindow
from domain_service.models.account import Account, AccountId
from domain_service.services.get_account_balance_service import GetAccountBalanceService


class TestGetAccountBalanceService:
    """Tests for GetAccountBalanceService.get_balance()"""

    def setup_method(self):
        self.service = GetAccountBalanceService()

    def test_account_with_zero_activities_returns_baseline_balance(self):
        """An account with no activities should return its baseline balance."""
        baseline = Money.of(500)
        account = Account.without_id(
            baseline_balance=baseline,
            activity_window=ActivityWindow(activities=[]),
        )

        result = self.service.get_balance(account)

        assert result == baseline

    def test_account_with_mixed_activities_returns_correct_net_balance(self):
        """
        An account with deposits and withdrawals should return the correct net balance.

        Setup:
          - baseline balance: 1000
          - deposit of 200 (target = account_1)
          - withdrawal of 50 (source = account_1)
          Expected balance: 1000 + 200 - 50 = 1150
        """
        account_id = AccountId(value=1)
        other_id = AccountId(value=2)
        baseline = Money.of(1000)
        ts = datetime(2024, 1, 1, 12, 0, 0)

        deposit = Activity(
            owner_account_id=account_id,
            source_account_id=other_id,
            target_account_id=account_id,
            timestamp=ts,
            money=Money.of(200),
        )
        withdrawal = Activity(
            owner_account_id=account_id,
            source_account_id=account_id,
            target_account_id=other_id,
            timestamp=ts,
            money=Money.of(50),
        )

        account = Account.with_id(
            account_id=account_id,
            baseline_balance=baseline,
            activity_window=ActivityWindow(activities=[deposit, withdrawal]),
        )

        result = self.service.get_balance(account)

        assert result == Money.of(1150)
