"""Activity domain model."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from domain_service.models.money import Money


@dataclass
class Activity:
    """A money transfer activity between accounts.

    owner_account_id: the account that owns this activity record.
    source_account_id: the debited account.
    target_account_id: the credited account.
    money: the amount transferred.
    id: optional activity identifier (None for new, unsaved activities).
    """

    owner_account_id: int
    source_account_id: int
    target_account_id: int
    money: Money
    id: Optional[int] = field(default=None)
