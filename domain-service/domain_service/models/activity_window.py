"""ActivityWindow — a mutable collection of Activity records.

Provides the ``calculate_balance`` business method used by the Account
aggregate to determine the current balance contribution of a window of
activities.
"""
from __future__ import annotations

from typing import List

from pydantic import BaseModel

from domain_service.models.activity import Activity
from domain_service.models.money import Money


class ActivityWindow(BaseModel):
    """A window of account activities.

    ``ActivityWindow`` is intentionally *mutable* so that new activities can
    be appended after construction (e.g. when recording a new transfer).

    Attributes
    ----------
    activities:
        The list of :class:`Activity` records within this window.
    """

    activities: List[Activity] = []

    def calculate_balance(self, account_id: int) -> Money:
        """Calculate the net balance contribution for *account_id*.

        Credits (activities where ``target_account_id == account_id``) are
        summed and debits (activities where ``source_account_id == account_id``)
        are subtracted.

        Parameters
        ----------
        account_id:
            The account whose balance contribution is to be computed.

        Returns
        -------
        Money
            Net balance — may be negative if debits exceed credits.
            Returns ``Money(amount=0)`` for an empty window or when the
            account has no activities.
        """
        deposit_balance = Money.zero()
        for activity in self.activities:
            if activity.target_account_id == account_id:
                deposit_balance = deposit_balance.add(activity.money)

        withdrawal_balance = Money.zero()
        for activity in self.activities:
            if activity.source_account_id == account_id:
                withdrawal_balance = withdrawal_balance.add(activity.money)

        return deposit_balance.subtract(withdrawal_balance)
