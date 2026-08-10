"""
Tests for SendMoneyService.

Run with:
    TRANSFER_THRESHOLD=10000 pytest tests/test_send_money_service.py -v
"""

import pytest
from unittest.mock import MagicMock, call

from domain_service.exceptions import ThresholdExceededException
from domain_service.services.send_money_service import SendMoneyService


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

class Money:
    """Minimal Money value-object used in tests (mirrors the domain model)."""

    def __init__(self, amount: int):
        self.amount = amount

    def __repr__(self):
        return f"Money({self.amount})"


def make_account(account_id: int) -> MagicMock:
    """Return a mock Account whose .id attribute is set."""
    account = MagicMock()
    account.id = account_id
    return account


# ---------------------------------------------------------------------------
# Threshold exceeded
# ---------------------------------------------------------------------------

class TestThresholdExceeded:
    """execute() must raise ThresholdExceededException when money.amount > threshold."""

    def test_raises_when_amount_equals_threshold_plus_one(self):
        threshold = 10_000
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(threshold + 1)

        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_raises_when_amount_far_exceeds_threshold(self):
        threshold = 500
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(999_999)

        with pytest.raises(ThresholdExceededException):
            service.execute(source, target, money)

    def test_does_not_raise_when_amount_equals_threshold(self):
        """Boundary: amount == threshold should NOT raise."""
        threshold = 10_000
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(threshold)

        # withdraw returns False → execute returns False, but no exception
        source.withdraw.return_value = False
        result = service.execute(source, target, money)
        assert result is False

    def test_does_not_raise_when_amount_below_threshold(self):
        threshold = 10_000
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(1)

        source.withdraw.return_value = True
        target.deposit.return_value = True
        result = service.execute(source, target, money)
        assert result is True


# ---------------------------------------------------------------------------
# Withdrawal failure
# ---------------------------------------------------------------------------

class TestWithdrawalFailure:
    """execute() must return False when source_account.withdraw() returns False."""

    def test_returns_false_when_withdraw_fails(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(100)

        source.withdraw.return_value = False

        result = service.execute(source, target, money)

        assert result is False

    def test_deposit_not_called_when_withdraw_fails(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(100)

        source.withdraw.return_value = False

        service.execute(source, target, money)

        target.deposit.assert_not_called()

    def test_withdraw_called_with_correct_args_on_failure(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(100)

        source.withdraw.return_value = False

        service.execute(source, target, money)

        source.withdraw.assert_called_once_with(money, target.id)


# ---------------------------------------------------------------------------
# Successful transfer
# ---------------------------------------------------------------------------

class TestSuccessfulTransfer:
    """execute() must call deposit and return True when withdraw succeeds."""

    def test_returns_true_on_success(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        result = service.execute(source, target, money)

        assert result is True

    def test_withdraw_called_with_correct_args_on_success(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        service.execute(source, target, money)

        source.withdraw.assert_called_once_with(money, target.id)

    def test_deposit_called_with_correct_args(self):
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(500)

        source.withdraw.return_value = True
        target.deposit.return_value = True

        service.execute(source, target, money)

        target.deposit.assert_called_once_with(money, source.id)

    def test_deposit_called_after_successful_withdraw(self):
        """Verify ordering: withdraw must precede deposit."""
        service = SendMoneyService(transfer_threshold=10_000)
        source = make_account(10)
        target = make_account(20)
        money = Money(500)

        call_order = []
        source.withdraw.side_effect = lambda m, tid: call_order.append("withdraw") or True
        target.deposit.side_effect = lambda m, sid: call_order.append("deposit") or True

        service.execute(source, target, money)

        assert call_order == ["withdraw", "deposit"]


# ---------------------------------------------------------------------------
# ThresholdExceededException attributes
# ---------------------------------------------------------------------------

class TestThresholdExceededExceptionAttributes:
    """ThresholdExceededException should carry threshold and actual amount."""

    def test_exception_carries_threshold(self):
        threshold = 1_000
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(5_000)

        with pytest.raises(ThresholdExceededException) as exc_info:
            service.execute(source, target, money)

        assert exc_info.value.threshold == threshold

    def test_exception_carries_actual_amount(self):
        threshold = 1_000
        service = SendMoneyService(transfer_threshold=threshold)
        source = make_account(1)
        target = make_account(2)
        money = Money(5_000)

        with pytest.raises(ThresholdExceededException) as exc_info:
            service.execute(source, target, money)

        assert exc_info.value.actual == 5_000
