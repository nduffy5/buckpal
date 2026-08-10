"""GetAccountBalanceService — service boundary for retrieving an account's balance."""
from domain_service.model.account import Account
from domain_service.model.money import Money


class GetAccountBalanceService:
    """
    Service that returns the current calculated balance of an Account.

    This thin service exists to preserve the service boundary and allow future
    enrichment (caching, audit logging) without touching the Account model.
    """

    def get_balance(self, account: Account) -> Money:
        """Return the current calculated balance of the given account.

        Args:
            account: The Account whose balance should be calculated.

        Returns:
            A Money value representing the account's current balance.
        """
        return account.calculate_balance()
