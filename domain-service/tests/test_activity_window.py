"""Tests for ActivityWindow.calculate_balance business logic."""
import pytest
from datetime import datetime

from domain_service.models.money import Money
from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow


def make_activity(
    owner_account_id: int,
    source_account_id: int,
    target_account_id: int,
    money: Money,
    activity_id: int | None = None,
) -> Activity:
    """Helper to build an Activity with a fixed timestamp."""
    return Activity(
        id=activity_id,
        owner_account_id=owner_account_id,
        source_account_id=source_account_id,
        target_account_id=target_account_id,
        timestamp=datetime(2024, 1, 1, 0, 0, 0),
        money=money,
    )


# ── Acceptance Criteria: Activity model fields ────────────────────────────────

class TestActivityModel:
    """Verify Activity model has all required fields with correct types."""

    def test_activity_has_optional_id_field(self):
        """id is Optional[int] — defaults to None."""
        activity = Activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=3,
            timestamp=datetime(2024, 1, 1),
            money=Money(amount=100),
        )
        assert activity.id is None

    def test_activity_id_can_be_set(self):
        """id can be set to an int."""
        activity = Activity(
            id=42,
            owner_account_id=1,
            source_account_id=2,
            target_account_id=3,
            timestamp=datetime(2024, 1, 1),
            money=Money(amount=100),
        )
        assert activity.id == 42

    def test_activity_owner_account_id_field(self):
        """owner_account_id is an int."""
        activity = Activity(
            owner_account_id=10,
            source_account_id=2,
            target_account_id=3,
            timestamp=datetime(2024, 1, 1),
            money=Money(amount=100),
        )
        assert activity.owner_account_id == 10

    def test_activity_source_account_id_field(self):
        """source_account_id is an int."""
        activity = Activity(
            owner_account_id=1,
            source_account_id=20,
            target_account_id=3,
            timestamp=datetime(2024, 1, 1),
            money=Money(amount=100),
        )
        assert activity.source_account_id == 20

    def test_activity_target_account_id_field(self):
        """target_account_id is an int."""
        activity = Activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=30,
            timestamp=datetime(2024, 1, 1),
            money=Money(amount=100),
        )
        assert activity.target_account_id == 30

    def test_activity_timestamp_field(self):
        """timestamp is a datetime."""
        ts = datetime(2024, 6, 15, 12, 30, 0)
        activity = Activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=3,
            timestamp=ts,
            money=Money(amount=100),
        )
        assert activity.timestamp == ts

    def test_activity_money_field(self):
        """money is a Money instance."""
        m = Money(amount=500)
        activity = Activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=3,
            timestamp=datetime(2024, 1, 1),
            money=m,
        )
        assert activity.money == m


# ── Acceptance Criteria: ActivityWindow model ─────────────────────────────────

class TestActivityWindowModel:
    """Verify ActivityWindow has a list of Activity and calculate_balance method."""

    def test_activity_window_has_activities_list(self):
        """ActivityWindow stores a list of Activity objects."""
        a = make_activity(1, 2, 1, Money(amount=100))
        window = ActivityWindow(activities=[a])
        assert isinstance(window.activities, list)
        assert len(window.activities) == 1
        assert window.activities[0] == a

    def test_activity_window_has_calculate_balance_method(self):
        """ActivityWindow exposes a calculate_balance method."""
        window = ActivityWindow(activities=[])
        assert callable(window.calculate_balance)

    def test_activity_window_activities_mutable(self):
        """ActivityWindow activities list can be extended after construction."""
        window = ActivityWindow(activities=[])
        activity = make_activity(1, 2, 1, Money(amount=150))
        window.activities.append(activity)
        result = window.calculate_balance(1)
        assert result == Money(amount=150)


# ── Acceptance Criteria: calculate_balance logic ──────────────────────────────

class TestActivityWindowCalculateBalance:
    """Tests for ActivityWindow.calculate_balance."""

    def test_empty_window_returns_zero(self):
        """ActivityWindow([]).calculate_balance(1) returns Money(0)."""
        window = ActivityWindow(activities=[])
        result = window.calculate_balance(1)
        assert result == Money(amount=0)

    def test_single_credit_returns_credit_amount(self):
        """A window with one credit of 500 to account 1 returns Money(500) for account 1."""
        activity = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            money=Money(amount=500),
        )
        window = ActivityWindow(activities=[activity])
        result = window.calculate_balance(1)
        assert result == Money(amount=500)

    def test_credit_and_debit_returns_net_balance(self):
        """A window with one credit of 500 and one debit of 200 for account 1 returns Money(300)."""
        credit = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            money=Money(amount=500),
        )
        debit = make_activity(
            owner_account_id=1,
            source_account_id=1,
            target_account_id=2,
            money=Money(amount=200),
        )
        window = ActivityWindow(activities=[credit, debit])
        result = window.calculate_balance(1)
        assert result == Money(amount=300)

    def test_credits_summed_debits_subtracted(self):
        """Credits (target==account_id) are summed; debits (source==account_id) are subtracted."""
        credit1 = make_activity(1, 2, 1, Money(amount=300))
        credit2 = make_activity(1, 3, 1, Money(amount=200))
        debit1 = make_activity(1, 1, 2, Money(amount=100))
        debit2 = make_activity(1, 1, 3, Money(amount=50))
        window = ActivityWindow(activities=[credit1, credit2, debit1, debit2])
        # net = (300 + 200) - (100 + 50) = 350
        assert window.calculate_balance(1) == Money(amount=350)

    def test_only_debits_returns_negative_balance(self):
        """Activities where account is only source result in negative balance."""
        debit = make_activity(1, 1, 2, Money(amount=300))
        window = ActivityWindow(activities=[debit])
        result = window.calculate_balance(1)
        assert result == Money(amount=-300)

    def test_multiple_credits_summed(self):
        """Multiple credits to account 1 are summed correctly."""
        credit1 = make_activity(1, 2, 1, Money(amount=100))
        credit2 = make_activity(1, 3, 1, Money(amount=250))
        window = ActivityWindow(activities=[credit1, credit2])
        result = window.calculate_balance(1)
        assert result == Money(amount=350)

    def test_unrelated_activities_ignored(self):
        """Activities not involving account 1 do not affect its balance."""
        unrelated = make_activity(2, 2, 3, Money(amount=999))
        window = ActivityWindow(activities=[unrelated])
        result = window.calculate_balance(1)
        assert result == Money(amount=0)

    def test_java_example_account1(self):
        """Replicates the Java ActivityWindowTest.calculatesBalance for account1."""
        # account1 sends 999 to account2
        # account1 sends 1 to account2
        # account2 sends 500 to account1
        # net for account1: +500 - 999 - 1 = -500
        a1 = make_activity(1, 1, 2, Money(amount=999))
        a2 = make_activity(1, 1, 2, Money(amount=1))
        a3 = make_activity(2, 2, 1, Money(amount=500))
        window = ActivityWindow(activities=[a1, a2, a3])
        assert window.calculate_balance(1) == Money(amount=-500)
        assert window.calculate_balance(2) == Money(amount=500)

    def test_activity_with_optional_id(self):
        """Activity can be created with or without an id."""
        activity_with_id = make_activity(1, 2, 1, Money(amount=100), activity_id=42)
        activity_without_id = make_activity(1, 2, 1, Money(amount=100), activity_id=None)
        window = ActivityWindow(activities=[activity_with_id, activity_without_id])
        result = window.calculate_balance(1)
        assert result == Money(amount=200)
