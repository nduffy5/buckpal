"""Activity domain model — a money transfer between accounts."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from domain_service.models.money import Money


class Activity(BaseModel, frozen=True):
    """Immutable value object representing a single account activity (money transfer).

    Fields
    ------
    id:
        Optional surrogate identifier (None when not yet persisted).
    owner_account_id:
        The account that owns this activity record.
    source_account_id:
        The account that was debited (money leaves this account).
    target_account_id:
        The account that was credited (money enters this account).
    timestamp:
        When the transfer occurred.
    money:
        The amount transferred.
    """

    id: Optional[int] = None
    owner_account_id: int
    source_account_id: int
    target_account_id: int
    timestamp: datetime
    money: Money
