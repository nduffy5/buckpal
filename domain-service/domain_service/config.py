"""Application configuration."""
import os

# Default transfer threshold matches the Java MoneyTransferProperties default
TRANSFER_THRESHOLD: int = int(os.environ.get("TRANSFER_THRESHOLD", 1_000_000))
