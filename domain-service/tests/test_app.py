"""
Functional tests for the FastAPI application.

These run without Docker and verify that the /health endpoint
and the send-money endpoint behave correctly.
"""
import os
import pytest

# Ensure TRANSFER_THRESHOLD is set before importing the app
os.environ.setdefault("TRANSFER_THRESHOLD", "10000")

from fastapi.testclient import TestClient
from domain_service.main import app, TRANSFER_THRESHOLD

client = TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_ok_status(self):
        response = client.get("/health")
        assert response.json() == {"status": "ok"}


class TestSendMoneyEndpoint:
    def test_valid_transfer_returns_success(self):
        response = client.post(
            "/accounts/send",
            json={"source_account_id": 1, "target_account_id": 2, "amount": 100},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_transfer_exceeding_threshold_returns_422(self):
        over_threshold = TRANSFER_THRESHOLD + 1
        response = client.post(
            "/accounts/send",
            json={
                "source_account_id": 1,
                "target_account_id": 2,
                "amount": over_threshold,
            },
        )
        assert response.status_code == 422

    def test_transfer_at_threshold_is_accepted(self):
        response = client.post(
            "/accounts/send",
            json={
                "source_account_id": 1,
                "target_account_id": 2,
                "amount": TRANSFER_THRESHOLD,
            },
        )
        assert response.status_code == 200

    def test_negative_amount_returns_400(self):
        response = client.post(
            "/accounts/send",
            json={"source_account_id": 1, "target_account_id": 2, "amount": -50},
        )
        assert response.status_code == 400
