"""
Explicit acceptance criteria verification tests.
These tests map 1-to-1 with the stated acceptance criteria.
"""
import importlib
import sys
import pytest
from unittest.mock import MagicMock

from domain_service.exceptions import ThresholdExceededException
from domain_service.services.send_money_service import SendMoneyService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class Money:
    def __init__(self, amount: int):
        self.amount = amount


class Account:
    def __init__(self, account_id: int):
        self.id = account_id

    def withdraw(self, money, target_id):
        raise NotImplementedError

    def deposit(self, money, source_id):
        raise NotImplementedError


def _reload_config():
    sys.modules.pop("domain_service.config", None)
    return importlib.import_module("domain_service.config")


# ---------------------------------------------------------------------------
# AC1: SendMoneyService defines execute(source_account, target_account, money) -> bool
# ---------------------------------------------------------------------------

class TestAC1_SendMoneyServiceSignature:
    def test_send_money_service_has_execute_method(self):
        """SendMoneyService must have an execute method."""
        service = SendMoneyService(transfer_threshold=10000)
        assert hasattr(service, "execute"), "SendMoneyService must have execute method"
        assert callable(service.execute)

    def test_execute_returns_bool(self):
        """execute() must return a bool."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=100)
        source.withdraw.return_value = True
        target.deposit.return_value = True

        result = service.execute(source, target, money)
        assert isinstance(result, bool)


# ---------------------------------------------------------------------------
# AC2: execute raises ThresholdExceededException if money.amount > transfer_threshold
# ---------------------------------------------------------------------------

class TestAC2_ThresholdExceeded:
    def test_raises_threshold_exceeded_when_amount_greater_than_threshold(self):
        """execute raises ThresholdExceededException if money.amount > transfer_threshold."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=10001)  # strictly greater

        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_does_not_raise_when_amount_equals_threshold(self):
        """execute does NOT raise when money.amount == transfer_threshold (boundary)."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=10000)  # equal, not greater
        source.withdraw.return_value = True
        target.deposit.return_value = True

        # Should not raise
        result = service.execute(source, target, money)
        assert result is True


# ---------------------------------------------------------------------------
# AC3: execute returns False if source_account.withdraw(money, target_account.id) returns False
# ---------------------------------------------------------------------------

class TestAC3_WithdrawReturnsFalse:
    def test_returns_false_when_withdraw_returns_false(self):
        """execute returns False if source_account.withdraw returns False."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)
        source.withdraw.return_value = False

        result = service.execute(source, target, money)

        assert result is False

    def test_withdraw_called_with_money_and_target_id(self):
        """withdraw must be called with (money, target_account.id)."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)
        source.withdraw.return_value = False

        service.execute(source, target, money)

        source.withdraw.assert_called_once_with(money, target.id)


# ---------------------------------------------------------------------------
# AC4: execute calls target_account.deposit(money, source_account.id) and returns True on success
# ---------------------------------------------------------------------------

class TestAC4_DepositOnSuccess:
    def test_returns_true_on_successful_transfer(self):
        """execute returns True when withdraw succeeds."""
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

    def test_deposit_called_with_money_and_source_id(self):
        """deposit must be called with (money, source_account.id)."""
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

    def test_deposit_not_called_when_withdraw_fails(self):
        """deposit must NOT be called if withdraw returns False."""
        service = SendMoneyService(transfer_threshold=10000)
        source = MagicMock(spec=Account)
        source.id = 1
        target = MagicMock(spec=Account)
        target.id = 2
        money = Money(amount=500)
        source.withdraw.return_value = False

        service.execute(source, target, money)

        target.deposit.assert_not_called()


# ---------------------------------------------------------------------------
# AC5: config.py reads TRANSFER_THRESHOLD env var; raises RuntimeError at import
#       time if value is missing or <= 0
# ---------------------------------------------------------------------------

class TestAC5_ConfigValidation:
    def test_missing_env_var_raises_runtime_error_at_import(self, monkeypatch):
        """config.py raises RuntimeError at import time if TRANSFER_THRESHOLD is missing."""
        monkeypatch.delenv("TRANSFER_THRESHOLD", raising=False)
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_negative_value_raises_runtime_error_at_import(self, monkeypatch):
        """config.py raises RuntimeError at import time if TRANSFER_THRESHOLD <= 0 (negative)."""
        monkeypatch.setenv("TRANSFER_THRESHOLD", "-1")
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_zero_value_raises_runtime_error_at_import(self, monkeypatch):
        """config.py raises RuntimeError at import time if TRANSFER_THRESHOLD <= 0 (zero)."""
        monkeypatch.setenv("TRANSFER_THRESHOLD", "0")
        with pytest.raises(RuntimeError, match="TRANSFER_THRESHOLD"):
            _reload_config()

    def test_valid_value_10000_sets_transfer_threshold(self, monkeypatch):
        """config.py correctly reads TRANSFER_THRESHOLD=10000."""
        monkeypatch.setenv("TRANSFER_THRESHOLD", "10000")
        cfg = _reload_config()
        assert cfg.TRANSFER_THRESHOLD == 10000

    def teardown_method(self, method):
        import os
        os.environ.setdefault("TRANSFER_THRESHOLD", "10000")
        sys.modules.pop("domain_service.config", None)
        try:
            importlib.import_module("domain_service.config")
        except RuntimeError:
            pass


# ---------------------------------------------------------------------------
# AC6: TRANSFER_THRESHOLD=10000 pytest exits 0 (verified by running the suite)
# AC7: TRANSFER_THRESHOLD=-1 causes RuntimeError before accepting requests
# ---------------------------------------------------------------------------

class TestAC6_AC7_EnvVarBehavior:
    def test_transfer_threshold_10000_loads_correctly(self, monkeypatch):
        """AC6: With TRANSFER_THRESHOLD=10000, config loads without error."""
        monkeypatch.setenv("TRANSFER_THRESHOLD", "10000")
        cfg = _reload_config()
        assert cfg.TRANSFER_THRESHOLD == 10000

    def test_transfer_threshold_negative_1_raises_runtime_error(self, monkeypatch):
        """AC7: With TRANSFER_THRESHOLD=-1, RuntimeError is raised at import time."""
        monkeypatch.setenv("TRANSFER_THRESHOLD", "-1")
        with pytest.raises(RuntimeError):
            _reload_config()

    def teardown_method(self, method):
        import os
        os.environ.setdefault("TRANSFER_THRESHOLD", "10000")
        sys.modules.pop("domain_service.config", None)
        try:
            importlib.import_module("domain_service.config")
        except RuntimeError:
            pass
