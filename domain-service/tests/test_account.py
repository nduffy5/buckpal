"""Tests for the Account domain model."""
import pytest
from domain_service.models.account import Account
from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow
from domain_service.models.money import Money


def make_activity(owner_id, source_id, target_id, amount):
    """Helper to create an Activity with the given parameters."""
    return Activity(
        owner_account_id=owner_id,
        source_account_id=source_id,
        target_account_id=target_id,
        money=Money(amount),
    )


def default_account(account_id=1, baseline=555, activities=None):
    """Build a default Account for testing."""
    if activities is None:
        activities = []
    window = ActivityWindow(activities)
    return Account(id=account_id, baseline_balance=Money(baseline), activity_window=window)


# ---------------------------------------------------------------------------
# calculate_balance
# ---------------------------------------------------------------------------

class TestCalculateBalance:
    def test_balance_equals_baseline_plus_window(self):
        """calculate_balance returns baseline + activity_window balance."""
        account_id = 1
        # Two credit activities targeting this account
        activities = [
            make_activity(account_id, 99, account_id, 999),
            make_activity(account_id, 99, account_id, 1),
        ]
        account = Account(
            id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities),
        )
        assert account.calculate_balance() == Money(1555)

    def test_balance_with_no_activities(self):
        """calculate_balance with empty window equals baseline."""
        account = Account(
            id=1,
            baseline_balance=Money(100),
            activity_window=ActivityWindow([]),
        )
        assert account.calculate_balance() == Money(100)

    def test_balance_with_debit_activities(self):
        """calculate_balance subtracts debit activities."""
        account_id = 1
        activities = [
            make_activity(account_id, account_id, 99, 200),  # debit 200
        ]
        account = Account(
            id=account_id,
            baseline_balance=Money(500),
            activity_window=ActivityWindow(activities),
        )
        assert account.calculate_balance() == Money(300)


# ---------------------------------------------------------------------------
# withdraw
# ---------------------------------------------------------------------------

class TestWithdraw:
    def test_withdrawal_succeeds_when_sufficient_balance(self):
        """withdraw returns True when balance is sufficient."""
        account_id = 1
        activities = [
            make_activity(account_id, 99, account_id, 999),
            make_activity(account_id, 99, account_id, 1),
        ]
        account = Account(
            id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities),
        )
        # balance = 1555, withdraw 555 → remaining 1000
        success = account.withdraw(Money(555), target_account_id=99)

        assert success is True
        assert len(account.activity_window.activities) == 3
        assert account.calculate_balance() == Money(1000)

    def test_withdrawal_fails_when_insufficient_balance(self):
        """withdraw returns False when balance would go negative."""
        account_id = 1
        activities = [
            make_activity(account_id, 99, account_id, 999),
            make_activity(account_id, 99, account_id, 1),
        ]
        account = Account(
            id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities),
        )
        # balance = 1555, try to withdraw 1556 → should fail
        success = account.withdraw(Money(1556), target_account_id=99)

        assert success is False
        assert len(account.activity_window.activities) == 2
        assert account.calculate_balance() == Money(1555)

    def test_withdrawal_of_exact_balance_succeeds(self):
        """Withdrawing exactly the full balance returns True and leaves balance at zero."""
        account_id = 1
        account = Account(
            id=account_id,
            baseline_balance=Money(1000),
            activity_window=ActivityWindow([]),
        )
        success = account.withdraw(Money(1000), target_account_id=99)

        assert success is True
        assert account.calculate_balance() == Money(0)

    def test_withdrawal_more_than_balance_returns_false(self):
        """Withdrawing more than the balance returns False and does not modify the window."""
        account_id = 1
        account = Account(
            id=account_id,
            baseline_balance=Money(500),
            activity_window=ActivityWindow([]),
        )
        original_activity_count = len(account.activity_window.activities)
        success = account.withdraw(Money(501), target_account_id=99)

        assert success is False
        assert len(account.activity_window.activities) == original_activity_count

    def test_withdrawal_creates_debit_activity_with_correct_fields(self):
        """Successful withdraw appends a debit Activity with correct owner/source/target."""
        account_id = 1
        target_id = 99
        account = Account(
            id=account_id,
            baseline_balance=Money(1000),
            activity_window=ActivityWindow([]),
        )
        account.withdraw(Money(100), target_account_id=target_id)

        new_activity = account.activity_window.activities[-1]
        assert new_activity.owner_account_id == account_id
        assert new_activity.source_account_id == account_id
        assert new_activity.target_account_id == target_id
        assert new_activity.money == Money(100)

    def test_withdrawal_zero_amount_succeeds(self):
        """Withdrawing zero always succeeds (balance stays non-negative)."""
        account = Account(
            id=1,
            baseline_balance=Money(0),
            activity_window=ActivityWindow([]),
        )
        success = account.withdraw(Money(0), target_account_id=2)
        assert success is True


# ---------------------------------------------------------------------------
# deposit
# ---------------------------------------------------------------------------

class TestDeposit:
    def test_deposit_always_returns_true(self):
        """deposit always returns True."""
        account = Account(
            id=1,
            baseline_balance=Money(555),
            activity_window=ActivityWindow([]),
        )
        success = account.deposit(Money(445), source_account_id=99)
        assert success is True

    def test_deposit_increases_balance(self):
        """deposit increases the account balance."""
        account_id = 1
        activities = [
            make_activity(account_id, 99, account_id, 999),
            make_activity(account_id, 99, account_id, 1),
        ]
        account = Account(
            id=account_id,
            baseline_balance=Money(555),
            activity_window=ActivityWindow(activities),
        )
        # balance = 1555, deposit 445 → 2000
        success = account.deposit(Money(445), source_account_id=99)

        assert success is True
        assert len(account.activity_window.activities) == 3
        assert account.calculate_balance() == Money(2000)

    def test_deposit_creates_credit_activity_with_correct_fields(self):
        """deposit appends a credit Activity with correct owner/source/target."""
        account_id = 1
        source_id = 99
        account = Account(
            id=account_id,
            baseline_balance=Money(0),
            activity_window=ActivityWindow([]),
        )
        account.deposit(Money(200), source_account_id=source_id)

        new_activity = account.activity_window.activities[-1]
        assert new_activity.owner_account_id == account_id
        assert new_activity.source_account_id == source_id
        assert new_activity.target_account_id == account_id
        assert new_activity.money == Money(200)

    def test_deposit_on_zero_balance_account(self):
        """deposit on a zero-balance account works correctly."""
        account = Account(
            id=1,
            baseline_balance=Money(0),
            activity_window=ActivityWindow([]),
        )
        success = account.deposit(Money(100), source_account_id=2)
        assert success is True
        assert account.calculate_balance() == Money(100)
