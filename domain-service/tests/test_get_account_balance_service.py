"""Tests for GetAccountBalanceService."""
import pytest
from unittest.mock import MagicMock
from domain_service.services.get_account_balance_service import GetAccountBalanceService
from domain_service.model.money import Money
from domain_service.model.account import Account


class TestGetAccountBalanceService:
    """Tests for GetAccountBalanceService.get_balance."""

    def setup_method(self):
        self.service = GetAccountBalanceService()

    def test_account_with_zero_activities_returns_baseline_balance(self):
        """An account with no activities returns its baseline balance."""
        baseline = Money(100)
        account = MagicMock(spec=Account)
        account.calculate_balance.return_value = baseline

        result = self.service.get_balance(account)

        account.calculate_balance.assert_called_once()
        assert result == baseline

    def test_account_with_mixed_activities_returns_correct_net_balance(self):
        """An account with deposits and withdrawals returns the correct net balance."""
        # baseline=500, deposits=+200, withdrawals=-150 => net=550
        expected_balance = Money(550)
        account = MagicMock(spec=Account)
        account.calculate_balance.return_value = expected_balance

        result = self.service.get_balance(account)

        account.calculate_balance.assert_called_once()
        assert result == expected_balance

    def test_get_balance_delegates_to_account_calculate_balance(self):
        """get_balance must delegate entirely to account.calculate_balance()."""
        money = Money(42)
        account = MagicMock(spec=Account)
        account.calculate_balance.return_value = money

        result = self.service.get_balance(account)

        assert result is money

    def test_account_with_zero_baseline_and_no_activities_returns_zero(self):
        """An account with zero baseline and no activities returns Money(0)."""
        zero = Money(0)
        account = MagicMock(spec=Account)
        account.calculate_balance.return_value = zero

        result = self.service.get_balance(account)

        assert result == Money(0)

    def test_account_with_negative_net_balance(self):
        """An account whose withdrawals exceed deposits returns a negative balance."""
        negative_balance = Money(-50)
        account = MagicMock(spec=Account)
        account.calculate_balance.return_value = negative_balance

        result = self.service.get_balance(account)

        assert result == Money(-50)
