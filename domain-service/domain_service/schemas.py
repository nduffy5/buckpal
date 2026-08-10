"""Pydantic schemas for the Python domain-service REST API.

These schemas define the contract between the Java persistence adapter and
the Python service for the two endpoints:

  POST /transfer  – send money between two accounts
  GET  /balance   – calculate the current balance of an account

The Python service is stateless: the Java side sends the full account state
(baseline balance + activity window) in every request, and the Python service
returns the new activities to be persisted by the Java adapter.

Activity list items are flat dicts whose keys match the Activity domain model:
  id                – optional int (database id, None for new activities)
  owner_account_id  – int
  source_account_id – int
  target_account_id – int
  timestamp         – str (ISO-8601 datetime)
  amount            – int
"""

from typing import Any, Dict, List

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# POST /transfer
# ---------------------------------------------------------------------------


class TransferRequest(BaseModel):
    """Request body for POST /transfer."""

    source_account_id: int
    target_account_id: int
    # amount must be strictly positive (> 0)
    amount: int = Field(..., gt=0)
    source_baseline_balance: int
    target_baseline_balance: int
    source_activities: List[Dict[str, Any]]
    target_activities: List[Dict[str, Any]]


class TransferResponse(BaseModel):
    """Response body for POST /transfer."""

    success: bool
    source_new_activities: List[Dict[str, Any]]
    target_new_activities: List[Dict[str, Any]]


# ---------------------------------------------------------------------------
# GET /balance
# ---------------------------------------------------------------------------


class BalanceRequest(BaseModel):
    """Request body / query parameters for GET /balance."""

    account_id: int
    baseline_balance: int
    activities: List[Dict[str, Any]]


class BalanceResponse(BaseModel):
    """Response body for GET /balance."""

    balance: int


# ---------------------------------------------------------------------------
# Error response (used by both endpoints)
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    """Standard error response body."""

    error_code: str
    message: str
