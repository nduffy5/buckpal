"""Activity value object — a frozen (immutable) Pydantic model.

Represents a money transfer activity between accounts.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from domain_service.models.money import Money


class Activity(BaseModel):
    """A money transfer activity between accounts.

    This is a value object: once created it is immutable (frozen).

    Fields
    ------
    id:
        Optional surrogate identifier assigned by the persistence layer.
        ``None`` for new, unsaved activities.
    owner_account_id:
        The account that owns / records this activity.
    source_account_id:
        The account that was debited (money leaves this account).
    target_account_id:
        The account that was credited (money arrives at this account).
    timestamp:
        When the transfer took place.
    money:
        The amount transferred.
    """

    model_config = {"frozen": True}

    id: Optional[int] = None
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    money: Money
