"""Activity domain model — a money transfer between accounts."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from domain_service.models.money import Money


class Activity(BaseModel):
    """Immutable value object representing a single money transfer activity."""

    model_config = {"frozen": True}

    id: Optional[int] = None
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    money: Money
