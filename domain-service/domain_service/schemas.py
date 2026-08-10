"""
Pydantic request / response schemas for the FastAPI domain service.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Shared sub-models
# ---------------------------------------------------------------------------

class ActivitySchema(BaseModel):
    """Wire representation of a single Activity."""
    activity_id: Optional[int] = None
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    amount: int


class AccountSchema(BaseModel):
    """Wire representation of an Account (id + baseline + activity window)."""
    account_id: int
    baseline_balance: int
    activities: List[ActivitySchema] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# /transfer
# ---------------------------------------------------------------------------

class TransferRequest(BaseModel):
    source_account: AccountSchema
    target_account: AccountSchema
    amount: int = Field(..., gt=0, description="Amount to transfer (must be positive)")


class TransferResponse(BaseModel):
    success: bool
    new_activities: List[ActivitySchema]


# ---------------------------------------------------------------------------
# /balance
# ---------------------------------------------------------------------------

class BalanceRequest(BaseModel):
    account: AccountSchema


class BalanceResponse(BaseModel):
    balance: int


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    error_code: str
    detail: Optional[str] = None
