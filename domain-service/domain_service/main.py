"""
BuckPal Domain Service
======================
A lightweight FastAPI service that exposes the BuckPal money-transfer
domain logic over HTTP.  The maximum transfer threshold is injected via
the TRANSFER_THRESHOLD environment variable (default: 1_000_000).
"""
from __future__ import annotations

import os
from decimal import Decimal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TRANSFER_THRESHOLD: int = int(os.environ.get("TRANSFER_THRESHOLD", "1000000"))

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(title="BuckPal Domain Service", version="1.0.0")


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

@app.get("/health")
def health() -> dict:
    """Liveness probe – always returns 200 {"status": "ok"}."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------

class SendMoneyRequest(BaseModel):
    source_account_id: int
    target_account_id: int
    amount: int


class SendMoneyResponse(BaseModel):
    success: bool
    message: str = ""


# ---------------------------------------------------------------------------
# Send-money endpoint
# ---------------------------------------------------------------------------

@app.post("/accounts/send", response_model=SendMoneyResponse)
def send_money(request: SendMoneyRequest) -> SendMoneyResponse:
    """
    Transfer *amount* from *source_account_id* to *target_account_id*.

    Raises HTTP 422 when the amount exceeds TRANSFER_THRESHOLD.
    """
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    if request.amount > TRANSFER_THRESHOLD:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Transfer amount {request.amount} exceeds the maximum "
                f"allowed threshold of {TRANSFER_THRESHOLD}"
            ),
        )

    # In a full implementation this would delegate to the domain layer and
    # a persistence adapter.  For this service skeleton the business rule
    # (threshold check) is the primary concern.
    return SendMoneyResponse(success=True, message="Transfer accepted")
