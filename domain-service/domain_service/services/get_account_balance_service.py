"""GetAccountBalanceService — Python port of the Java GetAccountBalanceService.

The service is intentionally thin: it delegates entirely to
``account.calculate_balance()``.  This preserves the service boundary and
allows future enrichment (caching, audit logging, etc.) without touching the
Account domain model.
"""
from __future__ import annotations

from domain_service.models.account import Account
from domain_service.models.money import Money


class GetAccountBalanceService:
    """Application service that returns the current balance of an account."""

    def get_balance(self, account: Account) -> Money:
        """Return the current calculated balance of *account*."""
        return account.calculate_balance()
