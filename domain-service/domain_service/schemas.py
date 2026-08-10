"""
REST API request/response schemas for the Python domain service.

These Pydantic models define the contract between the Java persistence adapter
and the Python domain service. The Python service is stateless: the Java side
sends the full account state (baseline balance + activities) in each request,
the Python service computes the result and returns new activities to be
persisted by the Java adapter.

Activity list items are flat dicts matching the Activity model fields:
  - id               (int | None)  – None for new, unsaved activities
  - owner_account_id (int)
  - source_account_id (int)
  - target_account_id (int)
  - timestamp        (str)         – ISO-8601 datetime string
  - amount           (int)
"""

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# POST /transfer
# ---------------------------------------------------------------------------

class TransferRequest(BaseModel):
    """Request body for POST /transfer.

    The caller must supply the full state of both accounts so that the
    stateless Python service can compute the transfer outcome.
    """

    source_account_id: int
    target_account_id: int
    amount: int = Field(..., gt=0, description="Transfer amount; must be strictly positive")
    source_baseline_balance: int
    target_baseline_balance: int
    source_activities: list[dict[str, Any]]
    target_activities: list[dict[str, Any]]


class TransferResponse(BaseModel):
    """Response body for POST /transfer.

    On success the caller receives the new activities that must be persisted
    for each account.  On failure ``success`` is False and the activity lists
    are empty.
    """

    success: bool
    source_new_activities: list[dict[str, Any]]
    target_new_activities: list[dict[str, Any]]


# ---------------------------------------------------------------------------
# GET /balance
# ---------------------------------------------------------------------------

class BalanceRequest(BaseModel):
    """Request body for GET /balance (sent as query params or JSON body).

    The caller supplies the full account state so the Python service can
    compute the current balance as a pure function.
    """

    account_id: int
    baseline_balance: int
    activities: list[dict[str, Any]]


class BalanceResponse(BaseModel):
    """Response body for GET /balance."""

    balance: int


# ---------------------------------------------------------------------------
# Error envelope
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    """Standard error envelope returned on 4xx / 5xx responses."""

    error_code: str
    message: str
