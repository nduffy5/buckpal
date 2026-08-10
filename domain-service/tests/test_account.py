"""Tests for the Account domain model."""
import pytest
from domain_service.models.account import Account
from domain_service.models.activity_window import ActivityWindow
from domain_service.models.activity import Activity
from domain_service.models.money import Money


def make_account(account_id: int, baseline_balance: Money, activity_window: ActivityWindow) -> Account:
    return Account(id=account_id, baseline_balance=baseline_balance, activity_window=activity_window)


def make_empty_window() -> ActivityWindow:
    return ActivityWindow(activities=[])


class TestCalculateBalance:
    def test_calculate_balance_sums_baseline_and_window(self):
        """calculate_balance returns baseline_balance + activity_window.calculate_balance(account.id)."""
        account_id = 1
        # Two credit activities of 999 and 1 targeting account 1
        activities = [
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(999),
            ),
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(1),
            ),
        ]
        account = make_account(
            account_id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities=activities),
        )

        balance = account.calculate_balance()

        assert balance == Money(1555)

    def test_calculate_balance_with_empty_window(self):
        """With no activities, balance equals baseline_balance."""
        account = make_account(
            account_id=1,
            baseline_balance=Money(100),
            activity_window=make_empty_window(),
        )
        assert account.calculate_balance() == Money(100)


class TestWithdraw:
    def _make_account_with_balance_1555(self) -> Account:
        account_id = 1
        activities = [
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(999),
            ),
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(1),
            ),
        ]
        return make_account(
            account_id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities=activities),
        )

    def test_withdrawal_succeeds_when_sufficient_balance(self):
        """withdraw returns True when balance is sufficient."""
        account = self._make_account_with_balance_1555()
        target_account_id = 99

        success = account.withdraw(Money(555), target_account_id)

        assert success is True

    def test_withdrawal_adds_debit_activity(self):
        """Successful withdraw appends a debit Activity to the window."""
        account = self._make_account_with_balance_1555()
        initial_count = len(account.activity_window.activities)

        account.withdraw(Money(555), 99)

        assert len(account.activity_window.activities) == initial_count + 1

    def test_withdrawal_reduces_balance(self):
        """Successful withdraw reduces balance by the withdrawn amount."""
        account = self._make_account_with_balance_1555()

        account.withdraw(Money(555), 99)

        assert account.calculate_balance() == Money(1000)

    def test_withdrawal_debit_activity_has_correct_fields(self):
        """Debit activity has owner=self.id, source=self.id, target=target_account_id."""
        account_id = 1
        target_account_id = 99
        account = self._make_account_with_balance_1555()

        account.withdraw(Money(555), target_account_id)

        new_activity = account.activity_window.activities[-1]
        assert new_activity.owner_account_id == account_id
        assert new_activity.source_account_id == account_id
        assert new_activity.target_account_id == target_account_id
        assert new_activity.money == Money(555)

    def test_withdrawal_fails_when_insufficient_balance(self):
        """withdraw returns False when balance would go negative."""
        account = self._make_account_with_balance_1555()

        success = account.withdraw(Money(1556), 99)

        assert success is False

    def test_withdrawal_failure_does_not_modify_window(self):
        """Failed withdraw does not add any activity to the window."""
        account = self._make_account_with_balance_1555()
        initial_count = len(account.activity_window.activities)

        account.withdraw(Money(1556), 99)

        assert len(account.activity_window.activities) == initial_count

    def test_withdrawal_failure_does_not_change_balance(self):
        """Failed withdraw leaves balance unchanged."""
        account = self._make_account_with_balance_1555()

        account.withdraw(Money(1556), 99)

        assert account.calculate_balance() == Money(1555)

    def test_withdraw_exactly_full_balance_returns_true(self):
        """Withdrawing exactly the full balance returns True."""
        account = self._make_account_with_balance_1555()

        success = account.withdraw(Money(1555), 99)

        assert success is True

    def test_withdraw_exactly_full_balance_leaves_zero(self):
        """Withdrawing exactly the full balance leaves balance at zero."""
        account = self._make_account_with_balance_1555()

        account.withdraw(Money(1555), 99)

        assert account.calculate_balance() == Money(0)

    def test_withdraw_more_than_balance_returns_false(self):
        """Withdrawing more than the balance returns False."""
        account = self._make_account_with_balance_1555()

        success = account.withdraw(Money(1556), 99)

        assert success is False

    def test_withdraw_more_than_balance_does_not_modify_window(self):
        """Withdrawing more than the balance does not modify the activity window."""
        account = self._make_account_with_balance_1555()
        initial_count = len(account.activity_window.activities)

        account.withdraw(Money(1556), 99)

        assert len(account.activity_window.activities) == initial_count


class TestDeposit:
    def _make_account_with_balance_1555(self) -> Account:
        account_id = 1
        activities = [
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(999),
            ),
            Activity(
                owner_account_id=account_id,
                source_account_id=99,
                target_account_id=account_id,
                money=Money(1),
            ),
        ]
        return make_account(
            account_id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities=activities),
        )

    def test_deposit_always_returns_true(self):
        """deposit always returns True."""
        account = self._make_account_with_balance_1555()

        success = account.deposit(Money(445), 99)

        assert success is True

    def test_deposit_adds_credit_activity(self):
        """deposit appends a credit Activity to the window."""
        account = self._make_account_with_balance_1555()
        initial_count = len(account.activity_window.activities)

        account.deposit(Money(445), 99)

        assert len(account.activity_window.activities) == initial_count + 1

    def test_deposit_increases_balance(self):
        """deposit increases balance by the deposited amount."""
        account = self._make_account_with_balance_1555()

        account.deposit(Money(445), 99)

        assert account.calculate_balance() == Money(2000)

    def test_deposit_credit_activity_has_correct_fields(self):
        """Credit activity has owner=self.id, source=source_account_id, target=self.id."""
        account_id = 1
        source_account_id = 99
        account = self._make_account_with_balance_1555()

        account.deposit(Money(445), source_account_id)

        new_activity = account.activity_window.activities[-1]
        assert new_activity.owner_account_id == account_id
        assert new_activity.source_account_id == source_account_id
        assert new_activity.target_account_id == account_id
        assert new_activity.money == Money(445)

    def test_deposit_zero_amount(self):
        """Depositing zero is valid and leaves balance unchanged."""
        account = self._make_account_with_balance_1555()

        success = account.deposit(Money(0), 99)

        assert success is True
        assert account.calculate_balance() == Money(1555)
