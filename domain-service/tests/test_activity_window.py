"""Tests for ActivityWindow.calculate_balance business logic."""
import pytest
from datetime import datetime
from domain_service.models.money import Money
from domain_service.models.activity import Activity
from domain_service.models.activity_window import ActivityWindow


def make_activity(owner_id: int, source_id: int, target_id: int, amount: int) -> Activity:
    return Activity(
        owner_account_id=owner_id,
        source_account_id=source_id,
        target_account_id=target_id,
        timestamp=datetime(2024, 1, 1, 12, 0, 0),
        money=Money(amount),
    )


class TestActivityWindowCalculateBalance:
    def test_empty_window_returns_zero(self):
        window = ActivityWindow([])
        result = window.calculate_balance(1)
        assert result == Money(0)

    def test_single_credit_returns_credit_amount(self):
        # Activity where account 1 is the target (credit)
        activity = make_activity(owner_id=1, source_id=2, target_id=1, amount=500)
        window = ActivityWindow([activity])
        result = window.calculate_balance(1)
        assert result == Money(500)

    def test_credit_and_debit_returns_net_balance(self):
        # Credit of 500 to account 1
        credit = make_activity(owner_id=1, source_id=2, target_id=1, amount=500)
        # Debit of 200 from account 1
        debit = make_activity(owner_id=1, source_id=1, target_id=2, amount=200)
        window = ActivityWindow([credit, debit])
        result = window.calculate_balance(1)
        assert result == Money(300)

    def test_only_debit_returns_negative_balance(self):
        debit = make_activity(owner_id=1, source_id=1, target_id=2, amount=100)
        window = ActivityWindow([debit])
        result = window.calculate_balance(1)
        assert result == Money(-100)

    def test_unrelated_activities_do_not_affect_balance(self):
        # Activity between accounts 2 and 3 — account 1 not involved
        unrelated = make_activity(owner_id=2, source_id=2, target_id=3, amount=999)
        window = ActivityWindow([unrelated])
        result = window.calculate_balance(1)
        assert result == Money(0)

    def test_multiple_credits_summed(self):
        credit1 = make_activity(owner_id=1, source_id=2, target_id=1, amount=100)
        credit2 = make_activity(owner_id=1, source_id=3, target_id=1, amount=200)
        credit3 = make_activity(owner_id=1, source_id=4, target_id=1, amount=300)
        window = ActivityWindow([credit1, credit2, credit3])
        result = window.calculate_balance(1)
        assert result == Money(600)

    def test_activity_with_optional_id(self):
        # Activity with explicit id
        activity = Activity(
            id=42,
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            timestamp=datetime(2024, 6, 15, 8, 30, 0),
            money=Money(750),
        )
        window = ActivityWindow([activity])
        result = window.calculate_balance(1)
        assert result == Money(750)

    def test_activity_without_id_defaults_to_none(self):
        activity = make_activity(owner_id=1, source_id=2, target_id=1, amount=50)
        assert activity.id is None

    def test_activity_window_activities_list_accessible(self):
        activity = make_activity(owner_id=1, source_id=2, target_id=1, amount=100)
        window = ActivityWindow([activity])
        assert len(window.activities) == 1
        assert window.activities[0] == activity
