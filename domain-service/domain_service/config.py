"""Application configuration loaded from environment variables.

Fails closed: raises RuntimeError at import time if TRANSFER_THRESHOLD is
absent, non-integer, or not a positive integer.
"""
import os

_raw = os.environ.get("TRANSFER_THRESHOLD")

if _raw is None:
    raise RuntimeError(
        "TRANSFER_THRESHOLD environment variable is required but was not set. "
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
        f"TRANSFER_THRESHOLD must be a positive integer, got: {TRANSFER_THRESHOLD}"
    )
