"""Pydantic request/response schemas for the REST API."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ActivitySchema(BaseModel):
    """Schema for an activity (used in requests and responses)."""

    id: Optional[int] = None
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: str
    amount: int

    model_config = {"from_attributes": True}


class TransferRequest(BaseModel):
    """Request body for POST /transfer."""

    source_account_id: int
    target_account_id: int
    amount: int = Field(..., gt=0, description="Amount to transfer (must be positive)")
    source_baseline_balance: int
    target_baseline_balance: int
    source_activities: list[dict[str, Any]]
    target_activities: list[dict[str, Any]]


class TransferResponse(BaseModel):
    """Response body for POST /transfer."""

    success: bool
    source_new_activities: list[dict[str, Any]]
    target_new_activities: list[dict[str, Any]]


class BalanceRequest(BaseModel):
    """Request body for POST /balance."""

    account_id: int
    baseline_balance: int
    activities: list[dict[str, Any]]


class BalanceResponse(BaseModel):
    """Response body for POST /balance."""

    balance: int


class ErrorResponse(BaseModel):
    """Error response body."""

    error_code: str
    message: str
