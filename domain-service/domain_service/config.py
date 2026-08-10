"""
Application configuration.

Reads settings from environment variables at import time so that
misconfiguration is detected immediately (fail-closed).

Environment variables
---------------------
TRANSFER_THRESHOLD : str (required)
    Maximum money transfer amount as a positive integer.
    The application raises :class:`RuntimeError` at startup if this variable
    is absent, non-numeric, or not a positive integer (> 0).

Usage
-----
    from domain_service.config import TRANSFER_THRESHOLD
    service = SendMoneyService(transfer_threshold=TRANSFER_THRESHOLD)
"""

import os

_raw = os.environ.get("TRANSFER_THRESHOLD")

if _raw is None:
    raise RuntimeError(
        "Required environment variable TRANSFER_THRESHOLD is not set. "
        "Set it to a positive integer (e.g. TRANSFER_THRESHOLD=10000)."
    )

try:
    TRANSFER_THRESHOLD: int = int(_raw)
except ValueError:
    raise RuntimeError(
        f"TRANSFER_THRESHOLD must be a positive integer, got: {_raw!r}"
    )

if TRANSFER_THRESHOLD <= 0:
    raise RuntimeError(
        f"TRANSFER_THRESHOLD must be a positive integer (> 0), got: {TRANSFER_THRESHOLD}"
    )
