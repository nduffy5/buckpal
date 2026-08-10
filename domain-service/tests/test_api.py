"""
Tests for the FastAPI domain service application.
Tests cover: POST /transfer, POST /balance, GET /health endpoints.
"""
import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    """Return a TestClient for the FastAPI app."""
    from domain_service.main import app
    return TestClient(app)


def _make_account(account_id: int, baseline_balance: int, activities: list | None = None):
    """Build the dict representation of an Account as expected by the API."""
    return {
        "account_id": account_id,
        "baseline_balance": baseline_balance,
        "activities": activities or [],
    }


def _make_activity(
    activity_id,
    owner_account_id: int,
    source_account_id: int,
    target_account_id: int,
    timestamp: str,
    amount: int,
):
    return {
        "activity_id": activity_id,
        "owner_account_id": owner_account_id,
        "source_account_id": source_account_id,
        "target_account_id": target_account_id,
        "timestamp": timestamp,
        "amount": amount,
    }


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

class TestHealth:
    def test_health_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# POST /transfer – success path
# ---------------------------------------------------------------------------

class TestTransferSuccess:
    def _transfer_payload(self, amount: int = 500):
        source = _make_account(
            account_id=1,
            baseline_balance=1000,
            activities=[],
        )
        target = _make_account(
            account_id=2,
            baseline_balance=0,
            activities=[],
        )
        return {
            "source_account": source,
            "target_account": target,
            "amount": amount,
        }

    def test_transfer_returns_200(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        assert response.status_code == 200

    def test_transfer_success_true(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        body = response.json()
        assert body["success"] is True

    def test_transfer_returns_new_activities(self, client):
        """After a successful transfer two new activities should be returned
        (one withdrawal on the source, one deposit on the target)."""
        response = client.post("/transfer", json=self._transfer_payload(amount=200))
        body = response.json()
        # new_activities contains the activities appended during the transfer
        assert "new_activities" in body
        assert len(body["new_activities"]) == 2

    def test_transfer_activity_amounts_match(self, client):
        amount = 300
        response = client.post("/transfer", json=self._transfer_payload(amount=amount))
        body = response.json()
        amounts = {a["amount"] for a in body["new_activities"]}
        assert amount in amounts

    def test_transfer_activity_accounts(self, client):
        """One activity should be owned by source (1), one by target (2)."""
        response = client.post("/transfer", json=self._transfer_payload(amount=100))
        body = response.json()
        owner_ids = {a["owner_account_id"] for a in body["new_activities"]}
        assert 1 in owner_ids
        assert 2 in owner_ids


# ---------------------------------------------------------------------------
# POST /transfer – insufficient funds
# ---------------------------------------------------------------------------

class TestTransferInsufficientFunds:
    def _transfer_payload(self):
        # source has only 100, trying to transfer 500
        source = _make_account(account_id=1, baseline_balance=100)
        target = _make_account(account_id=2, baseline_balance=0)
        return {
            "source_account": source,
            "target_account": target,
            "amount": 500,
        }

    def test_insufficient_funds_returns_409(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        assert response.status_code == 409

    def test_insufficient_funds_error_code(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        body = response.json()
        assert body["error_code"] == "INSUFFICIENT_FUNDS"


# ---------------------------------------------------------------------------
# POST /transfer – threshold exceeded
# ---------------------------------------------------------------------------

class TestTransferThresholdExceeded:
    def _transfer_payload(self):
        # amount exceeds the configured TRANSFER_THRESHOLD (default 1_000_000)
        source = _make_account(account_id=1, baseline_balance=10_000_000)
        target = _make_account(account_id=2, baseline_balance=0)
        return {
            "source_account": source,
            "target_account": target,
            "amount": 2_000_000,  # above default threshold of 1_000_000
        }

    def test_threshold_exceeded_returns_422(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        assert response.status_code == 422

    def test_threshold_exceeded_error_code(self, client):
        response = client.post("/transfer", json=self._transfer_payload())
        body = response.json()
        assert body["error_code"] == "THRESHOLD_EXCEEDED"


# ---------------------------------------------------------------------------
# POST /transfer – invalid request body (Pydantic validation)
# ---------------------------------------------------------------------------

class TestTransferInvalidBody:
    def test_missing_amount_returns_422(self, client):
        payload = {
            "source_account": _make_account(1, 1000),
            "target_account": _make_account(2, 0),
            # "amount" is missing
        }
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_missing_source_account_returns_422(self, client):
        payload = {
            "target_account": _make_account(2, 0),
            "amount": 100,
        }
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422

    def test_negative_amount_returns_422(self, client):
        payload = {
            "source_account": _make_account(1, 1000),
            "target_account": _make_account(2, 0),
            "amount": -50,
        }
        response = client.post("/transfer", json=payload)
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# POST /balance
# ---------------------------------------------------------------------------

class TestBalance:
    def _balance_payload(self, account_id: int = 1, baseline_balance: int = 1000, activities=None):
        return {
            "account": _make_account(account_id, baseline_balance, activities or [])
        }

    def test_balance_returns_200(self, client):
        response = client.post("/balance", json=self._balance_payload())
        assert response.status_code == 200

    def test_balance_no_activities(self, client):
        """Balance with no activities equals the baseline balance."""
        response = client.post("/balance", json=self._balance_payload(baseline_balance=750))
        body = response.json()
        assert body["balance"] == 750

    def test_balance_with_deposit_activity(self, client):
        """A deposit activity (target == account) increases the balance."""
        activity = _make_activity(
            activity_id=None,
            owner_account_id=1,
            source_account_id=2,
            target_account_id=1,
            timestamp="2024-01-01T10:00:00",
            amount=200,
        )
        payload = self._balance_payload(
            account_id=1,
            baseline_balance=500,
            activities=[activity],
        )
        response = client.post("/balance", json=payload)
        body = response.json()
        assert body["balance"] == 700  # 500 + 200

    def test_balance_with_withdrawal_activity(self, client):
        """A withdrawal activity (source == account) decreases the balance."""
        activity = _make_activity(
            activity_id=None,
            owner_account_id=1,
            source_account_id=1,
            target_account_id=2,
            timestamp="2024-01-01T10:00:00",
            amount=100,
        )
        payload = self._balance_payload(
            account_id=1,
            baseline_balance=500,
            activities=[activity],
        )
        response = client.post("/balance", json=payload)
        body = response.json()
        assert body["balance"] == 400  # 500 - 100

    def test_balance_missing_account_returns_422(self, client):
        response = client.post("/balance", json={})
        assert response.status_code == 422
