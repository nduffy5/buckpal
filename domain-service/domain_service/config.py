"""
Configuration for the domain service.
Reads TRANSFER_THRESHOLD from environment variables with a sensible default.
"""
import os

# Maximum amount that can be transferred in a single transaction.
# Mirrors the Java MoneyTransferProperties default of 1_000_000.
TRANSFER_THRESHOLD: int = int(os.environ.get("TRANSFER_THRESHOLD", 1_000_000))
