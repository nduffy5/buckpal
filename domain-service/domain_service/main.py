"""
BuckPal Domain Service

A FastAPI microservice exposing domain logic for the BuckPal hexagonal
architecture example. Reads TRANSFER_THRESHOLD from the environment so
the value can be injected at runtime without rebuilding the image.
"""

import os
from fastapi import FastAPI

app = FastAPI(title="BuckPal Domain Service")

# Read configuration from environment at startup
TRANSFER_THRESHOLD = int(os.environ.get("TRANSFER_THRESHOLD", "1000"))


@app.get("/health")
async def health() -> dict:
    """Liveness / readiness probe used by Docker HEALTHCHECK and orchestrators."""
    return {"status": "ok"}


@app.get("/config")
async def config() -> dict:
    """Expose runtime configuration so callers can inspect injected values."""
    return {"transfer_threshold": TRANSFER_THRESHOLD}
