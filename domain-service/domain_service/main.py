"""
FastAPI application for the BuckPal domain service.

Endpoints
---------
POST /transfer  – execute a money transfer between two accounts
POST /balance   – calculate the balance of an account
GET  /health    – liveness probe
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from domain_service.config import TRANSFER_THRESHOLD
from domain_service.domain import (
    Account,
    Activity,
    ActivityWindow,
    InsufficientFundsException,
    Money,
    ThresholdExceededException,
)
from domain_service.schemas import (
    AccountSchema,
    ActivitySchema,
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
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
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(title="BuckPal Domain Service")


# ---------------------------------------------------------------------------
# Dependency factories
# ---------------------------------------------------------------------------

def get_send_money_service() -> SendMoneyService:
    return SendMoneyService(transfer_threshold=TRANSFER_THRESHOLD)


def get_balance_service() -> GetAccountBalanceService:
    return GetAccountBalanceService()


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
            detail=str(exc),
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
            detail=str(exc),
        ).model_dump(),
    )


# ---------------------------------------------------------------------------
# Helpers: schema <-> domain conversion
# ---------------------------------------------------------------------------

def _account_from_schema(schema: AccountSchema) -> Account:
    activities = [
        Activity(
            activity_id=a.activity_id,
            owner_account_id=a.owner_account_id,
            source_account_id=a.source_account_id,
            target_account_id=a.target_account_id,
            timestamp=a.timestamp,
            amount=a.amount,
        )
        for a in schema.activities
    ]
    return Account(
        account_id=schema.account_id,
        baseline_balance=Money.of(schema.baseline_balance),
        activity_window=ActivityWindow(activities=activities),
    )


def _activity_to_schema(activity: Activity) -> ActivitySchema:
    return ActivitySchema(
        activity_id=activity.activity_id,
        owner_account_id=activity.owner_account_id,
        source_account_id=activity.source_account_id,
        target_account_id=activity.target_account_id,
        timestamp=activity.timestamp,
        amount=activity.amount,
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
async def health() -> dict:
    logger.info("Health check requested")
    return {"status": "ok"}


@app.post("/transfer", response_model=TransferResponse)
async def transfer(request: TransferRequest) -> TransferResponse:
    logger.info(
        "Transfer requested: source=%s target=%s amount=%s",
        request.source_account.account_id,
        request.target_account.account_id,
        request.amount,
    )

    service = get_send_money_service()

    source_account = _account_from_schema(request.source_account)
    target_account = _account_from_schema(request.target_account)
    money = Money.of(request.amount)

    # May raise ThresholdExceededException or InsufficientFundsException –
    # both are handled by the registered exception handlers above.
    new_activities = service.execute(source_account, target_account, money)

    activity_schemas = [_activity_to_schema(a) for a in new_activities]

    logger.info("Transfer succeeded, %d new activities", len(activity_schemas))
    return TransferResponse(success=True, new_activities=activity_schemas)


@app.post("/balance", response_model=BalanceResponse)
async def balance(request: BalanceRequest) -> BalanceResponse:
    logger.info(
        "Balance requested for account=%s", request.account.account_id
    )

    service = get_balance_service()
    account = _account_from_schema(request.account)
    calculated = service.get_balance(account)

    logger.info("Balance calculated: %s", calculated.amount)
    return BalanceResponse(balance=calculated.amount)
