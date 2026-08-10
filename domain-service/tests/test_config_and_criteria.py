"""
Additional verification tests for acceptance criteria:

1. config.py raises RuntimeError at import time when TRANSFER_THRESHOLD is missing
2. config.py raises RuntimeError at import time when TRANSFER_THRESHOLD <= 0
3. config.py correctly reads TRANSFER_THRESHOLD when valid
4. SendMoneyService.execute signature matches (source_account, target_account, money) -> bool
5. execute raises ThresholdExceededException if money.amount > transfer_threshold
6. execute returns False if source_account.withdraw(money, target_account.id) returns False
7. execute calls target_account.deposit(money, source_account.id) and returns True on success
"""

import importlib
import os
import subprocess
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


def make_account(account_id: int) -> MagicMock:
    account = MagicMock()
    account.id = account_id
    return account


# ---------------------------------------------------------------------------
# Criterion: config.py raises RuntimeError at import time if TRANSFER_THRESHOLD
# is missing or <= 0
# ---------------------------------------------------------------------------

class TestConfigRuntimeErrors:
    """Verify config.py fails fast with RuntimeError on bad env vars."""

    def _import_config_with_env(self, env: dict) -> subprocess.CompletedProcess:
        """Run a subprocess that imports config.py with the given environment."""
        code = (
            "import sys; sys.path.insert(0, '.'); "
            "from domain_service import config"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, **env},
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        )
        return result

    def test_raises_runtime_error_when_env_var_missing(self):
        """config.py must raise RuntimeError if TRANSFER_THRESHOLD is not set."""
        env = {k: v for k, v in os.environ.items() if k != "TRANSFER_THRESHOLD"}
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); from domain_service import config"],
            env=env,
            capture_output=True,
            text=True,
            cwd="/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-1/repo/domain-service",
        )
        assert result.returncode != 0, "Expected non-zero exit when TRANSFER_THRESHOLD is missing"
        assert "RuntimeError" in result.stderr, (
            f"Expected RuntimeError in stderr, got: {result.stderr}"
        )

    def test_raises_runtime_error_when_threshold_is_negative(self):
        """config.py must raise RuntimeError if TRANSFER_THRESHOLD=-1."""
        env = {**os.environ, "TRANSFER_THRESHOLD": "-1"}
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); from domain_service import config"],
            env=env,
            capture_output=True,
            text=True,
            cwd="/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-1/repo/domain-service",
        )
        assert result.returncode != 0, "Expected non-zero exit when TRANSFER_THRESHOLD=-1"
        assert "RuntimeError" in result.stderr, (
            f"Expected RuntimeError in stderr, got: {result.stderr}"
        )

    def test_raises_runtime_error_when_threshold_is_zero(self):
        """config.py must raise RuntimeError if TRANSFER_THRESHOLD=0."""
        env = {**os.environ, "TRANSFER_THRESHOLD": "0"}
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); from domain_service import config"],
            env=env,
            capture_output=True,
            text=True,
            cwd="/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-1/repo/domain-service",
        )
        assert result.returncode != 0, "Expected non-zero exit when TRANSFER_THRESHOLD=0"
        assert "RuntimeError" in result.stderr, (
            f"Expected RuntimeError in stderr, got: {result.stderr}"
        )

    def test_raises_runtime_error_when_threshold_is_non_numeric(self):
        """config.py must raise RuntimeError if TRANSFER_THRESHOLD is not a number."""
        env = {**os.environ, "TRANSFER_THRESHOLD": "abc"}
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); from domain_service import config"],
            env=env,
            capture_output=True,
            text=True,
            cwd="/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-1/repo/domain-service",
        )
        assert result.returncode != 0, "Expected non-zero exit when TRANSFER_THRESHOLD=abc"
        assert "RuntimeError" in result.stderr, (
            f"Expected RuntimeError in stderr, got: {result.stderr}"
        )

    def test_succeeds_when_threshold_is_valid(self):
        """config.py must succeed and expose TRANSFER_THRESHOLD when valid."""
        env = {**os.environ, "TRANSFER_THRESHOLD": "10000"}
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); "
             "from domain_service import config; "
             "assert config.TRANSFER_THRESHOLD == 10000, f'Got {config.TRANSFER_THRESHOLD}'"],
            env=env,
            capture_output=True,
            text=True,
            cwd="/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-1/repo/domain-service",
        )
        assert result.returncode == 0, (
            f"Expected success with TRANSFER_THRESHOLD=10000, got stderr: {result.stderr}"
        )


# ---------------------------------------------------------------------------
# Criterion: SendMoneyService.execute signature
# ---------------------------------------------------------------------------

class TestSendMoneyServiceSignature:
    """Verify execute() has the correct signature."""

    def test_execute_method_exists(self):
        service = SendMoneyService(transfer_threshold=10_000)
        assert hasattr(service, "execute"), "SendMoneyService must have an 'execute' method"
        assert callable(service.execute)

    def test_execute_accepts_source_target_money(self):
        """execute(source_account, target_account, money) must be callable."""
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(100)
        source.withdraw.return_value = True
        target.deposit.return_value = True
        result = service.execute(source, target, money)
        assert isinstance(result, bool)

    def test_execute_returns_bool(self):
        """execute() must return a bool."""
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(100)
        source.withdraw.return_value = True
        target.deposit.return_value = True
        result = service.execute(source, target, money)
        assert result is True

    def test_execute_returns_false_type(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(100)
        source.withdraw.return_value = False
        result = service.execute(source, target, money)
        assert result is False


# ---------------------------------------------------------------------------
# Criterion: ThresholdExceededException raised when money.amount > threshold
# ---------------------------------------------------------------------------

class TestThresholdExceededCriterion:
    def test_raises_when_amount_strictly_greater(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(10_001)
        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_does_not_raise_when_amount_equal_to_threshold(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(10_000)
        source.withdraw.return_value = True
        target.deposit.return_value = True
        result = service.execute(source, target, money)
        assert result is True


# ---------------------------------------------------------------------------
# Criterion: execute returns False if withdraw returns False
# ---------------------------------------------------------------------------

class TestWithdrawReturnsFalse:
    def test_returns_false_when_withdraw_returns_false(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(500)
        source.withdraw.return_value = False
        result = service.execute(source, target, money)
        assert result is False

    def test_withdraw_called_with_money_and_target_id(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(500)
        source.withdraw.return_value = False
        service.execute(source, target, money)
        source.withdraw.assert_called_once_with(money, target.id)


# ---------------------------------------------------------------------------
# Criterion: execute calls deposit and returns True on success
# ---------------------------------------------------------------------------

class TestDepositCalledOnSuccess:
    def test_deposit_called_with_money_and_source_id(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(500)
        source.withdraw.return_value = True
        target.deposit.return_value = True
        service.execute(source, target, money)
        target.deposit.assert_called_once_with(money, source.id)

    def test_returns_true_after_deposit(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(500)
        source.withdraw.return_value = True
        target.deposit.return_value = True
        result = service.execute(source, target, money)
        assert result is True

    def test_deposit_not_called_when_withdraw_fails(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(1)
        target = make_account(2)
        money = Money(500)
        source.withdraw.return_value = False
        service.execute(source, target, money)
        target.deposit.assert_not_called()
