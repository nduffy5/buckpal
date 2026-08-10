"""Tests for ActivityWindow.calculate_balance business logic."""
from datetime import datetime

import pytest

from domain_service.models.money import Money
from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow


def make_activity(
    owner_account_id: int,
    source_account_id: int,
    target_account_id: int,
    amount: int,
    activity_id: int | None = None,
) -> Activity:
    """Helper to build an Activity with a fixed timestamp."""
    return Activity(
        id=activity_id,
        owner_account_id=owner_account_id,
        source_account_id=source_account_id,
        target_account_id=target_account_id,
        timestamp=datetime(2024, 1, 1, 12, 0, 0),
        money=Money(amount=amount),
    )


# ── Acceptance criteria: Activity model fields ────────────────────────────────

class TestActivityModel:
    def test_activity_has_optional_id_field(self):
        """id is optional and defaults to None."""
        a = make_activity(1, 2, 1, 100)
        assert a.id is None

    def test_activity_id_can_be_set(self):
        """id can be provided as an int."""
        a = make_activity(1, 2, 1, 100, activity_id=7)
        assert a.id == 7

    def test_activity_owner_account_id(self):
        a = make_activity(owner_account_id=5, source_account_id=2, target_account_id=3, amount=10)
        assert a.owner_account_id == 5

    def test_activity_source_account_id(self):
        a = make_activity(owner_account_id=1, source_account_id=9, target_account_id=3, amount=10)
        assert a.source_account_id == 9

    def test_activity_target_account_id(self):
        a = make_activity(owner_account_id=1, source_account_id=2, target_account_id=8, amount=10)
        assert a.target_account_id == 8

    def test_activity_timestamp_is_datetime(self):
        a = make_activity(1, 2, 1, 100)
        assert isinstance(a.timestamp, datetime)

    def test_activity_money_is_money(self):
        a = make_activity(1, 2, 1, 250)
        assert isinstance(a.money, Money)
        assert a.money == Money(amount=250)


# ── Acceptance criteria: ActivityWindow.calculate_balance ─────────────────────

class TestActivityWindowCalculateBalance:
    def test_empty_window_returns_zero(self):
        """ActivityWindow([]).calculate_balance(1) returns Money(0)."""
        window = ActivityWindow(activities=[])
        assert window.calculate_balance(1) == Money(amount=0)

    def test_empty_window_via_positional_list(self):
        """Constructing with an empty list also returns Money(0)."""
        window = ActivityWindow(activities=[])
        result = window.calculate_balance(1)
        assert result == Money(amount=0)

    def test_single_credit_returns_credit_amount(self):
        """A single deposit of 500 to account 1 should return Money(500)."""
        activity = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            amount=500,
        )
        window = ActivityWindow(activities=[activity])
        assert window.calculate_balance(1) == Money(amount=500)

    def test_credit_and_debit_returns_net_balance(self):
        """Credit of 500 and debit of 200 for account 1 should return Money(300)."""
        credit = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            amount=500,
        )
        debit = make_activity(
            owner_account_id=1,
            source_account_id=1,
            target_account_id=2,
            amount=200,
        )
        window = ActivityWindow(activities=[credit, debit])
        assert window.calculate_balance(1) == Money(amount=300)

    def test_only_debits_returns_negative_balance(self):
        """A debit of 100 from account 1 should return Money(-100)."""
        debit = make_activity(
            owner_account_id=1,
            source_account_id=1,
            target_account_id=2,
            amount=100,
        )
        window = ActivityWindow(activities=[debit])
        assert window.calculate_balance(1) == Money(amount=-100)

    def test_unrelated_activities_do_not_affect_balance(self):
        """Activities between other accounts should not affect account 1's balance."""
        unrelated = make_activity(
            owner_account_id=2,
            source_account_id=2,
            target_account_id=3,
            amount=999,
        )
        window = ActivityWindow(activities=[unrelated])
        assert window.calculate_balance(1) == Money(amount=0)

    def test_multiple_credits_are_summed(self):
        """Two credits of 300 and 200 to account 1 should return Money(500)."""
        credit1 = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            amount=300,
        )
        credit2 = make_activity(
            owner_account_id=1,
            source_account_id=3,
            target_account_id=1,
            amount=200,
        )
        window = ActivityWindow(activities=[credit1, credit2])
        assert window.calculate_balance(1) == Money(amount=500)

    def test_activity_with_optional_id(self):
        """Activity can be created with an explicit id."""
        activity = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            amount=100,
            activity_id=42,
        )
        assert activity.id == 42
        window = ActivityWindow(activities=[activity])
        assert window.calculate_balance(1) == Money(amount=100)

    def test_activity_without_id_defaults_to_none(self):
        """Activity id defaults to None when not provided."""
        activity = make_activity(
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            amount=50,
        )
        assert activity.id is None

    def test_calculate_balance_returns_money_type(self):
        """calculate_balance always returns a Money instance."""
        window = ActivityWindow(activities=[])
        result = window.calculate_balance(99)
        assert isinstance(result, Money)

    def test_calculate_balance_credits_only_matching_target(self):
        """Only activities where target_account_id == account_id are credited."""
        credit_to_1 = make_activity(1, 2, 1, 400)
        credit_to_3 = make_activity(3, 2, 3, 100)
        window = ActivityWindow(activities=[credit_to_1, credit_to_3])
        assert window.calculate_balance(1) == Money(amount=400)
        assert window.calculate_balance(3) == Money(amount=100)

    def test_calculate_balance_debits_only_matching_source(self):
        """Only activities where source_account_id == account_id are debited."""
        debit_from_1 = make_activity(1, 1, 2, 150)
        debit_from_3 = make_activity(3, 3, 2, 50)
        window = ActivityWindow(activities=[debit_from_1, debit_from_3])
        assert window.calculate_balance(1) == Money(amount=-150)
        assert window.calculate_balance(3) == Money(amount=-50)
