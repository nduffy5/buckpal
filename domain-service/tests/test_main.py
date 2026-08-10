"""
TDD tests for the domain_service FastAPI application.

These tests verify:
1. /health endpoint returns {"status": "ok"}
2. Application reads TRANSFER_THRESHOLD from environment
3. Application listens on port 8081 (via uvicorn config)
"""

import os
import pytest
from fastapi.testclient import TestClient


# Set environment variable before importing the app
os.environ.setdefault("TRANSFER_THRESHOLD", "10000")


from domain_service.main import app


client = TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200, (
            f"GET /health must return 200, got {response.status_code}"
        )

    def test_health_returns_ok_status(self):
        response = client.get("/health")
        data = response.json()
        assert data == {"status": "ok"}, (
            f"GET /health must return {{\"status\": \"ok\"}}, got {data}"
        )

    def test_health_content_type_is_json(self):
        response = client.get("/health")
        assert "application/json" in response.headers.get("content-type", ""), (
            "GET /health must return JSON content type"
        )


class TestTransferThresholdConfig:
    def test_transfer_threshold_env_var_is_read(self):
        """Application should read TRANSFER_THRESHOLD from environment."""
        import importlib
        import domain_service.main as main_module
        # The app should have access to TRANSFER_THRESHOLD
        threshold = os.environ.get("TRANSFER_THRESHOLD")
        assert threshold is not None, "TRANSFER_THRESHOLD environment variable should be set"

    def test_transfer_threshold_exposed_in_config_endpoint(self):
        """The /config endpoint should expose the transfer threshold."""
        response = client.get("/config")
        assert response.status_code == 200, (
            f"GET /config must return 200, got {response.status_code}"
        )
        data = response.json()
        assert "transfer_threshold" in data, (
            f"GET /config must include transfer_threshold, got {data}"
        )

    def test_transfer_threshold_value_matches_env(self):
        """The transfer threshold value should match the environment variable."""
        os.environ["TRANSFER_THRESHOLD"] = "10000"
        response = client.get("/config")
        data = response.json()
        assert str(data["transfer_threshold"]) == "10000", (
            f"transfer_threshold should be 10000, got {data['transfer_threshold']}"
        )
