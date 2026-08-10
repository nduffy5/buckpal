"""Activity value object — a thin Python port of the Java Activity class."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from domain_service.models.money import Money


@dataclass(frozen=True)
class ActivityId:
    """Strongly-typed wrapper for an activity's primary key."""

    value: int


@dataclass(frozen=True)
class Activity:
    """A money-transfer activity between two accounts."""

    owner_account_id: "AccountId"  # type: ignore[name-defined]  # forward ref
    source_account_id: "AccountId"  # type: ignore[name-defined]
    target_account_id: "AccountId"  # type: ignore[name-defined]
    timestamp: datetime
    money: Money
    id: Optional[ActivityId] = field(default=None)


# Avoid circular import — AccountId is defined in account.py, but Activity
# is imported by account.py.  We use a string annotation above and resolve
# it at runtime via __future__.annotations (PEP 563).
