"""Tests for REST API request/response schemas."""
import pytest
from pydantic import ValidationError

from domain_service.schemas import (
    TransferRequest,
    TransferResponse,
    BalanceRequest,
    BalanceResponse,
    ErrorResponse,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SAMPLE_ACTIVITY = {
    "id": 1,
    "owner_account_id": 10,
    "source_account_id": 10,
    "target_account_id": 20,
    "timestamp": "2024-01-01T00:00:00",
    "amount": 500,
}


# ---------------------------------------------------------------------------
# TransferRequest – valid inputs
# ---------------------------------------------------------------------------


class TestTransferRequestValid:
    def test_minimal_valid_request(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
            source_activities=[],
            target_activities=[],
        )
        assert req.source_account_id == 1
        assert req.target_account_id == 2
        assert req.amount == 100
        assert req.source_baseline_balance == 1000
        assert req.target_baseline_balance == 500
        assert req.source_activities == []
        assert req.target_activities == []

    def test_request_with_activities(self):
        req = TransferRequest(
            source_account_id=10,
            target_account_id=20,
            amount=250,
            source_baseline_balance=2000,
            target_baseline_balance=300,
            source_activities=[SAMPLE_ACTIVITY],
            target_activities=[SAMPLE_ACTIVITY],
        )
        assert len(req.source_activities) == 1
        assert len(req.target_activities) == 1

    def test_amount_of_one_is_valid(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=1,
            source_baseline_balance=0,
            target_baseline_balance=0,
            source_activities=[],
            target_activities=[],
        )
        assert req.amount == 1

    def test_field_types_are_int(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=50,
            source_baseline_balance=100,
            target_baseline_balance=200,
            source_activities=[],
            target_activities=[],
        )
        assert isinstance(req.source_account_id, int)
        assert isinstance(req.target_account_id, int)
        assert isinstance(req.amount, int)
        assert isinstance(req.source_baseline_balance, int)
        assert isinstance(req.target_baseline_balance, int)

    def test_source_activities_is_list(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=50,
            source_baseline_balance=100,
            target_baseline_balance=200,
            source_activities=[SAMPLE_ACTIVITY],
            target_activities=[],
        )
        assert isinstance(req.source_activities, list)
        assert isinstance(req.target_activities, list)


# ---------------------------------------------------------------------------
# TransferRequest – invalid inputs (amount <= 0)
# ---------------------------------------------------------------------------


class TestTransferRequestInvalid:
    def test_amount_zero_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc_info:
            TransferRequest(
                source_account_id=1,
                target_account_id=2,
                amount=0,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                source_activities=[],
                target_activities=[],
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_amount_negative_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc_info:
            TransferRequest(
                source_account_id=1,
                target_account_id=2,
                amount=-100,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                source_activities=[],
                target_activities=[],
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("amount",) for e in errors)

    def test_missing_source_account_id_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferRequest(
                target_account_id=2,
                amount=100,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                source_activities=[],
                target_activities=[],
            )

    def test_missing_amount_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferRequest(
                source_account_id=1,
                target_account_id=2,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                source_activities=[],
                target_activities=[],
            )

    def test_missing_source_activities_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferRequest(
                source_account_id=1,
                target_account_id=2,
                amount=100,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                target_activities=[],
            )

    def test_missing_target_activities_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferRequest(
                source_account_id=1,
                target_account_id=2,
                amount=100,
                source_baseline_balance=1000,
                target_baseline_balance=500,
                source_activities=[],
            )


# ---------------------------------------------------------------------------
# TransferResponse
# ---------------------------------------------------------------------------


class TestTransferResponse:
    def test_success_true_with_empty_activities(self):
        resp = TransferResponse(
            success=True,
            source_new_activities=[],
            target_new_activities=[],
        )
        assert resp.success is True
        assert resp.source_new_activities == []
        assert resp.target_new_activities == []

    def test_success_false(self):
        resp = TransferResponse(
            success=False,
            source_new_activities=[],
            target_new_activities=[],
        )
        assert resp.success is False

    def test_with_activity_dicts(self):
        resp = TransferResponse(
            success=True,
            source_new_activities=[SAMPLE_ACTIVITY],
            target_new_activities=[SAMPLE_ACTIVITY],
        )
        assert len(resp.source_new_activities) == 1
        assert len(resp.target_new_activities) == 1
        assert isinstance(resp.source_new_activities[0], dict)
        assert isinstance(resp.target_new_activities[0], dict)

    def test_missing_success_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferResponse(
                source_new_activities=[],
                target_new_activities=[],
            )

    def test_missing_source_new_activities_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferResponse(
                success=True,
                target_new_activities=[],
            )

    def test_missing_target_new_activities_raises_validation_error(self):
        with pytest.raises(ValidationError):
            TransferResponse(
                success=True,
                source_new_activities=[],
            )

    def test_source_new_activities_is_list_of_dicts(self):
        resp = TransferResponse(
            success=True,
            source_new_activities=[SAMPLE_ACTIVITY],
            target_new_activities=[],
        )
        assert isinstance(resp.source_new_activities, list)
        for item in resp.source_new_activities:
            assert isinstance(item, dict)


# ---------------------------------------------------------------------------
# BalanceRequest
# ---------------------------------------------------------------------------


class TestBalanceRequest:
    def test_valid_balance_request(self):
        req = BalanceRequest(
            account_id=42,
            baseline_balance=1000,
            activities=[SAMPLE_ACTIVITY],
        )
        assert req.account_id == 42
        assert req.baseline_balance == 1000
        assert len(req.activities) == 1

    def test_empty_activities(self):
        req = BalanceRequest(
            account_id=1,
            baseline_balance=0,
            activities=[],
        )
        assert req.activities == []

    def test_field_types(self):
        req = BalanceRequest(
            account_id=5,
            baseline_balance=200,
            activities=[],
        )
        assert isinstance(req.account_id, int)
        assert isinstance(req.baseline_balance, int)
        assert isinstance(req.activities, list)

    def test_missing_account_id_raises_validation_error(self):
        with pytest.raises(ValidationError):
            BalanceRequest(
                baseline_balance=1000,
                activities=[],
            )

    def test_missing_baseline_balance_raises_validation_error(self):
        with pytest.raises(ValidationError):
            BalanceRequest(
                account_id=1,
                activities=[],
            )

    def test_missing_activities_raises_validation_error(self):
        with pytest.raises(ValidationError):
            BalanceRequest(
                account_id=1,
                baseline_balance=1000,
            )


# ---------------------------------------------------------------------------
# BalanceResponse
# ---------------------------------------------------------------------------


class TestBalanceResponse:
    def test_valid_balance_response(self):
        resp = BalanceResponse(balance=750)
        assert resp.balance == 750

    def test_zero_balance(self):
        resp = BalanceResponse(balance=0)
        assert resp.balance == 0

    def test_negative_balance(self):
        resp = BalanceResponse(balance=-100)
        assert resp.balance == -100

    def test_balance_is_int(self):
        resp = BalanceResponse(balance=42)
        assert isinstance(resp.balance, int)

    def test_missing_balance_raises_validation_error(self):
        with pytest.raises(ValidationError):
            BalanceResponse()


# ---------------------------------------------------------------------------
# ErrorResponse
# ---------------------------------------------------------------------------


class TestErrorResponse:
    def test_valid_error_response(self):
        err = ErrorResponse(error_code="INSUFFICIENT_FUNDS", message="Not enough money")
        assert err.error_code == "INSUFFICIENT_FUNDS"
        assert err.message == "Not enough money"

    def test_fields_are_strings(self):
        err = ErrorResponse(error_code="NOT_FOUND", message="Account not found")
        assert isinstance(err.error_code, str)
        assert isinstance(err.message, str)

    def test_missing_error_code_raises_validation_error(self):
        with pytest.raises(ValidationError):
            ErrorResponse(message="Something went wrong")

    def test_missing_message_raises_validation_error(self):
        with pytest.raises(ValidationError):
            ErrorResponse(error_code="SOME_ERROR")

    def test_empty_strings_are_valid(self):
        err = ErrorResponse(error_code="", message="")
        assert err.error_code == ""
        assert err.message == ""


# ---------------------------------------------------------------------------
# Serialisation round-trip (model_dump / JSON)
# ---------------------------------------------------------------------------


class TestSerialization:
    def test_transfer_request_model_dump(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
            source_activities=[SAMPLE_ACTIVITY],
            target_activities=[],
        )
        data = req.model_dump()
        assert data["source_account_id"] == 1
        assert data["amount"] == 100
        assert isinstance(data["source_activities"], list)

    def test_transfer_response_model_dump(self):
        resp = TransferResponse(
            success=True,
            source_new_activities=[SAMPLE_ACTIVITY],
            target_new_activities=[],
        )
        data = resp.model_dump()
        assert data["success"] is True
        assert isinstance(data["source_new_activities"], list)

    def test_balance_response_model_dump(self):
        resp = BalanceResponse(balance=999)
        data = resp.model_dump()
        assert data["balance"] == 999

    def test_error_response_model_dump(self):
        err = ErrorResponse(error_code="ERR", message="msg")
        data = err.model_dump()
        assert data["error_code"] == "ERR"
        assert data["message"] == "msg"

    def test_transfer_request_json_roundtrip(self):
        req = TransferRequest(
            source_account_id=1,
            target_account_id=2,
            amount=100,
            source_baseline_balance=1000,
            target_baseline_balance=500,
            source_activities=[],
            target_activities=[],
        )
        json_str = req.model_dump_json()
        req2 = TransferRequest.model_validate_json(json_str)
        assert req2.amount == req.amount
        assert req2.source_account_id == req.source_account_id
