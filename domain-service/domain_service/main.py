"""FastAPI application for the BuckPal domain service.

Exposes:
  POST /transfer  – execute a money transfer
  POST /balance   – calculate account balance
  GET  /health    – liveness probe
"""
from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from domain_service.config import TRANSFER_THRESHOLD
from domain_service.exceptions import InsufficientFundsException, ThresholdExceededException
from domain_service.schemas import (
    BalanceRequest,
    BalanceResponse,
    ErrorResponse,
    TransferRequest,
    TransferResponse,
)
from domain_service.services import GetAccountBalanceService, SendMoneyService

# ---------------------------------------------------------------------------
# Structured JSON logging
# ---------------------------------------------------------------------------


class _JsonFormatter(logging.Formatter):
    """Emit log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_JsonFormatter())
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers = [handler]


_configure_logging()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

app = FastAPI(title="BuckPal Domain Service")

# Dependency instances (created once at startup)
_send_money_service = SendMoneyService(transfer_threshold=TRANSFER_THRESHOLD)
_get_balance_service = GetAccountBalanceService()


# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(ThresholdExceededException)
async def threshold_exceeded_handler(
    request: Request, exc: ThresholdExceededException
) -> JSONResponse:
    logger.warning("ThresholdExceededException: %s", exc)
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error_code="THRESHOLD_EXCEEDED",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(InsufficientFundsException)
async def insufficient_funds_handler(
    request: Request, exc: InsufficientFundsException
) -> JSONResponse:
    logger.warning("InsufficientFundsException: %s", exc)
    return JSONResponse(
        status_code=409,
        content=ErrorResponse(
            error_code="INSUFFICIENT_FUNDS",
            message=str(exc),
        ).model_dump(),
    )


# ---------------------------------------------------------------------------
# Request logging middleware
# ---------------------------------------------------------------------------


@app.middleware("http")
async def log_requests(request: Request, call_next):  # type: ignore[no-untyped-def]
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "method=%s path=%s status=%d duration_ms=%.1f",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}


@app.post("/transfer", response_model=TransferResponse)
async def transfer(body: TransferRequest) -> TransferResponse:
    """Execute a money transfer between two accounts.

    The caller provides the full account state (baseline balance + activity
    window) for both accounts.  The service validates the transfer, performs
    it in-memory, and returns only the *new* activities that were created so
    the Java persistence layer can store them.

    Raises HTTP 422 (THRESHOLD_EXCEEDED) or HTTP 409 (INSUFFICIENT_FUNDS)
    on domain errors.
    """
    source_new, target_new = _send_money_service.execute(
        source_account_id=body.source_account_id,
        target_account_id=body.target_account_id,
        amount=body.amount,
        source_baseline_balance=body.source_baseline_balance,
        target_baseline_balance=body.target_baseline_balance,
        source_activities=body.source_activities,
        target_activities=body.target_activities,
    )

    return TransferResponse(
        success=True,
        source_new_activities=[a.to_dict() for a in source_new],
        target_new_activities=[a.to_dict() for a in target_new],
    )


@app.post("/balance", response_model=BalanceResponse)
async def balance(body: BalanceRequest) -> BalanceResponse:
    """Calculate the balance of an account given its current state."""
    calculated = _get_balance_service.calculate_balance(
        account_id=body.account_id,
        baseline_balance=body.baseline_balance,
        activities=body.activities,
    )
    return BalanceResponse(balance=calculated)
