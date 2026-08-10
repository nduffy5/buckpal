"""Tests for SendMoneyService domain logic."""
import importlib
import sys
import pytest
from unittest.mock import MagicMock

from domain_service.exceptions import ThresholdExceededException
from domain_service.services.send_money_service import SendMoneyService


class Money:
    """Minimal Money stub for testing."""

    def __init__(self, amount: int):
        self.amount = amount

    def __repr__(self):
        return f"Money({self.amount})"


class Account:
    """Minimal Account stub for testing."""

    def __init__(self, account_id: int):
        self.id = account_id

    def withdraw(self, money, target_id):
        raise NotImplementedError

    def deposit(self, money, source_id):
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Threshold enforcement
# ---------------------------------------------------------------------------

class TestThresholdEnforcement:
    """execute() raises ThresholdExceededException when money.amount > threshold."""

    def test_raises_when_amount_exceeds_threshold(self):
        service = SendMoneyService(transfer_threshold=1000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=1001)

        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_raises_when_amount_equals_threshold_plus_one(self):
        service = SendMoneyService(transfer_threshold=500)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=501)

        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_does_not_raise_when_amount_equals_threshold(self):
        """Exactly at the threshold should NOT raise (only strictly greater triggers it)."""
        service = SendMoneyService(transfer_threshold=1000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=1000)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        # Should not raise
        result = service.execute(source, target, money)
        assert result is True

    def test_does_not_raise_when_amount_below_threshold(self):
        service = SendMoneyService(transfer_threshold=1000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=999)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        result = service.execute(source, target, money)
        assert result is True


# ---------------------------------------------------------------------------
# Withdrawal failure
# ---------------------------------------------------------------------------

class TestWithdrawalFailure:
    """execute() returns False when source_account.withdraw() returns False."""

    def test_returns_false_when_withdraw_fails(self):
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=300)

        source.withdraw.return_value = False

        result = service.execute(source, target, money)

        assert result is False

    def test_deposit_not_called_when_withdraw_fails(self):
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=300)

        source.withdraw.return_value = False

        service.execute(source, target, money)

        target.deposit.assert_not_called()


# ---------------------------------------------------------------------------
# Successful transfer
# ---------------------------------------------------------------------------

class TestSuccessfulTransfer:
    """execute() calls deposit and returns True on success."""

    def test_returns_true_on_success(self):
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        result = service.execute(source, target, money)

        assert result is True

    def test_withdraw_called_with_correct_args(self):
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        service.execute(source, target, money)

        source.withdraw.assert_called_once_with(money, target.id)

    def test_deposit_called_with_correct_args(self):
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        service.execute(source, target, money)

        target.deposit.assert_called_once_with(money, source.id)


# ---------------------------------------------------------------------------
# Config validation (tested via direct import of config module)
# ---------------------------------------------------------------------------

def _reload_config():
    """Force a fresh load of domain_service.config, bypassing sys.modules cache."""
    sys.modules.pop("domain_service.config", None)
    return importlib.import_module("domain_service.config")


class TestConfigValidation:
    """config.py raises RuntimeError at import time for bad TRANSFER_THRESHOLD."""

    def test_missing_env_var_raises_runtime_error(self, monkeypatch):
        monkeypatch.delenv("TRANSFER_THRESHOLD", raising=False)
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_negative_value_raises_runtime_error(self, monkeypatch):
        monkeypatch.setenv("TRANSFER_THRESHOLD", "-1")
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_zero_value_raises_runtime_error(self, monkeypatch):
        monkeypatch.setenv("TRANSFER_THRESHOLD", "0")
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_valid_value_sets_transfer_threshold(self, monkeypatch):
        monkeypatch.setenv("TRANSFER_THRESHOLD", "10000")
        cfg = _reload_config()
        assert cfg.TRANSFER_THRESHOLD == 10000

    def test_non_integer_value_raises_runtime_error(self, monkeypatch):
        monkeypatch.setenv("TRANSFER_THRESHOLD", "abc")
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def teardown_method(self, method):
        """Restore a valid config module after each test so other imports work."""
        import os
        os.environ.setdefault("TRANSFER_THRESHOLD", "10000")
        sys.modules.pop("domain_service.config", None)
        try:
            importlib.import_module("domain_service.config")
        except RuntimeError:
            pass
