"""Activity domain model."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from domain_service.models.money import Money


@dataclass
class Activity:
    """A money transfer activity between accounts."""

    owner_account_id: int
    source_account_id: int
    target_account_id: int
    money: Money
    timestamp: datetime = field(default_factory=datetime.now)
    id: Optional[int] = None
