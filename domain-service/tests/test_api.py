"""Tests for the FastAPI application endpoints."""
import pytest
from fastapi.testclient import TestClient

from domain_service.main import app

client = TestClient(app, raise_server_exceptions=False)

# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

SAMPLE_ACTIVITY = {
    "id": 1,
    "owner_account_id": 10,
    "source_account_id": 10,
    "target_account_id": 20,
    "timestamp": "2024-01-01T00:00:00",
    "amount": 500,
}


def make_transfer_payload(
    source_account_id=10,
    target_account_id=20,
    amount=100,
    source_baseline_balance=1000,
    target_baseline_balance=500,
    source_activities=None,
    target_activities=None,
):
    return {
        "source_account_id": source_account_id,
        "target_account_id": target_account_id,
        "amount": amount,
        "source_baseline_balance": source_baseline_balance,
        "target_baseline_balance": target_baseline_balance,
        "source_activities": source_activities if source_activities is not None else [],
        "target_activities": target_activities if target_activities is not None else [],
    }


def make_balance_payload(
    account_id=10,
    baseline_balance=1000,
    activities=None,
):
    return {
        "account_id": account_id,
        "baseline_balance": baseline_balance,
        "activities": activities if activities is not None else [],
    }


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------


class TestHealthEndpoint:
    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_status_ok(self):
        response = client.get("/health")
        data = response.json()
        assert data == {"status": "ok"}

    def test_health_content_type_json(self):
        response = client.get("/health")
        assert "application/json" in response.headers["content-type"]


# ---------------------------------------------------------------------------
# POST /transfer – success cases
# ---------------------------------------------------------------------------


class TestTransferSuccess:
    def test_transfer_returns_200(self):
        payload = make_transfer_payload()
        response = client.post("/transfer", json=payload)
        assert response.status_code == 200

    def test_transfer_response_success_true(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert data["success"] is True

    def test_transfer_response_has_new_activities(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert "source_new_activities" in data
        assert "target_new_activities" in data

    def test_transfer_creates_one_new_activity_per_account(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        # Each account gets exactly one new activity from the transfer
        assert len(data["source_new_activities"]) == 1
        assert len(data["target_new_activities"]) == 1

    def test_transfer_new_activity_has_correct_amount(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=250,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert data["source_new_activities"][0]["amount"] == 250
        assert data["target_new_activities"][0]["amount"] == 250

    def test_transfer_with_existing_activities_in_payload(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=2000,
            target_baseline_balance=300,
            source_activities=[SAMPLE_ACTIVITY],
            target_activities=[SAMPLE_ACTIVITY],
        )
        response = client.post("/transfer", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_transfer_new_activities_only_contains_new_ones(self):
        """The response should only contain the NEW activities, not the existing ones."""
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=2000,
            target_baseline_balance=300,
            source_activities=[SAMPLE_ACTIVITY],
            target_activities=[SAMPLE_ACTIVITY],
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        # Only the new activity from this transfer, not the pre-existing one
        assert len(data["source_new_activities"]) == 1
        assert len(data["target_new_activities"]) == 1

    def test_transfer_source_activity_has_correct_accounts(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        src_activity = data["source_new_activities"][0]
        assert src_activity["source_account_id"] == 10
        assert src_activity["target_account_id"] == 20

    def test_transfer_target_activity_has_correct_accounts(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        tgt_activity = data["target_new_activities"][0]
        assert tgt_activity["source_account_id"] == 10
        assert tgt_activity["target_account_id"] == 20


# ---------------------------------------------------------------------------
# POST /transfer – insufficient funds (HTTP 409)
# ---------------------------------------------------------------------------


class TestTransferInsufficientFunds:
    def test_insufficient_funds_returns_409(self):
        # Source has 100 but tries to send 500
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=500,
            source_baseline_balance=100,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        assert response.status_code == 409

    def test_insufficient_funds_error_code(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=500,
            source_baseline_balance=100,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert data["error_code"] == "INSUFFICIENT_FUNDS"

    def test_insufficient_funds_has_message(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=500,
            source_baseline_balance=100,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)

    def test_zero_balance_insufficient_for_any_transfer(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=1,
            source_baseline_balance=0,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        assert response.status_code == 409


# ---------------------------------------------------------------------------
# POST /transfer – threshold exceeded (HTTP 422)
# ---------------------------------------------------------------------------


class TestTransferThresholdExceeded:
    def test_threshold_exceeded_returns_422(self):
        # Default threshold is 1_000_000; send more than that
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=2_000_000,
            source_baseline_balance=10_000_000,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_threshold_exceeded_error_code(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=2_000_000,
            source_baseline_balance=10_000_000,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert data["error_code"] == "THRESHOLD_EXCEEDED"

    def test_threshold_exceeded_has_message(self):
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=2_000_000,
            source_baseline_balance=10_000_000,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)

    def test_exactly_at_threshold_succeeds(self):
        # Exactly at threshold (1_000_000) should succeed
        payload = make_transfer_payload(
            source_account_id=10,
            target_account_id=20,
            amount=1_000_000,
            source_baseline_balance=10_000_000,
            target_baseline_balance=0,
        )
        response = client.post("/transfer", json=payload)
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# POST /transfer – invalid request body (HTTP 422 from Pydantic)
# ---------------------------------------------------------------------------


class TestTransferInvalidRequest:
    def test_missing_amount_returns_422(self):
        payload = {
            "source_account_id": 10,
            "target_account_id": 20,
            "source_baseline_balance": 1000,
            "target_baseline_balance": 500,
            "source_activities": [],
            "target_activities": [],
        }
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_negative_amount_returns_422(self):
        payload = make_transfer_payload(amount=-100)
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_zero_amount_returns_422(self):
        payload = make_transfer_payload(amount=0)
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_missing_source_account_id_returns_422(self):
        payload = {
            "target_account_id": 20,
            "amount": 100,
            "source_baseline_balance": 1000,
            "target_baseline_balance": 500,
            "source_activities": [],
            "target_activities": [],
        }
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_empty_body_returns_422(self):
        response = client.post("/transfer", json={})
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# POST /balance – success cases
# ---------------------------------------------------------------------------


class TestBalanceSuccess:
    def test_balance_returns_200(self):
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=1000,
            activities=[],
        )
        response = client.post("/balance", json=payload)
        assert response.status_code == 200

    def test_balance_with_no_activities(self):
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=1000,
            activities=[],
        )
        response = client.post("/balance", json=payload)
        data = response.json()
        assert data["balance"] == 1000

    def test_balance_with_deposit_activity(self):
        # Account 10 receives 500 from account 99
        activity = {
            "id": None,
            "owner_account_id": 10,
            "source_account_id": 99,
            "target_account_id": 10,
            "timestamp": "2024-01-01T00:00:00",
            "amount": 500,
        }
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=1000,
            activities=[activity],
        )
        response = client.post("/balance", json=payload)
        data = response.json()
        assert data["balance"] == 1500

    def test_balance_with_withdrawal_activity(self):
        # Account 10 sends 200 to account 99
        activity = {
            "id": None,
            "owner_account_id": 10,
            "source_account_id": 10,
            "target_account_id": 99,
            "timestamp": "2024-01-01T00:00:00",
            "amount": 200,
        }
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=1000,
            activities=[activity],
        )
        response = client.post("/balance", json=payload)
        data = response.json()
        assert data["balance"] == 800

    def test_balance_with_multiple_activities(self):
        # Account 10: baseline=1000, +500 deposit, -200 withdrawal => 1300
        deposit = {
            "id": None,
            "owner_account_id": 10,
            "source_account_id": 99,
            "target_account_id": 10,
            "timestamp": "2024-01-01T00:00:00",
            "amount": 500,
        }
        withdrawal = {
            "id": None,
            "owner_account_id": 10,
            "source_account_id": 10,
            "target_account_id": 99,
            "timestamp": "2024-01-02T00:00:00",
            "amount": 200,
        }
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=1000,
            activities=[deposit, withdrawal],
        )
        response = client.post("/balance", json=payload)
        data = response.json()
        assert data["balance"] == 1300

    def test_balance_response_has_balance_field(self):
        payload = make_balance_payload()
        response = client.post("/balance", json=payload)
        data = response.json()
        assert "balance" in data

    def test_balance_zero_baseline_no_activities(self):
        payload = make_balance_payload(
            account_id=10,
            baseline_balance=0,
            activities=[],
        )
        response = client.post("/balance", json=payload)
        data = response.json()
        assert data["balance"] == 0


# ---------------------------------------------------------------------------
# POST /balance – invalid request body (HTTP 422 from Pydantic)
# ---------------------------------------------------------------------------


class TestBalanceInvalidRequest:
    def test_missing_account_id_returns_422(self):
        payload = {
            "baseline_balance": 1000,
            "activities": [],
        }
        response = client.post("/balance", json=payload)
        assert response.status_code == 422

    def test_missing_baseline_balance_returns_422(self):
        payload = {
            "account_id": 10,
            "activities": [],
        }
        response = client.post("/balance", json=payload)
        assert response.status_code == 422

    def test_empty_body_returns_422(self):
        response = client.post("/balance", json={})
        assert response.status_code == 422
