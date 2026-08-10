"""
SendMoneyService – domain service that orchestrates a money transfer between
two accounts.

The service is intentionally free of I/O concerns; it receives fully-loaded
Account objects and a Money value-object from the caller.

Constructor argument
--------------------
transfer_threshold : int
    Maximum amount (inclusive) that may be transferred in a single operation.
    Injected from config so the service remains testable without env-var
    manipulation.
"""

from __future__ import annotations

from domain_service.exceptions import ThresholdExceededException


class SendMoneyService:
    """Orchestrates a money transfer between a source and a target account.

    Parameters
    ----------
    transfer_threshold:
        The maximum transfer amount allowed (inclusive).  Amounts *strictly
        greater than* this value cause :class:`ThresholdExceededException` to
        be raised.
    """

    def __init__(self, transfer_threshold: int) -> None:
        self._transfer_threshold = transfer_threshold

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute(self, source_account, target_account, money) -> bool:
        """Transfer *money* from *source_account* to *target_account*.

        Parameters
        ----------
        source_account:
            Account to withdraw from.  Must expose:
            - ``.id`` – an opaque account identifier
            - ``.withdraw(money, target_id) -> bool``
        target_account:
            Account to deposit into.  Must expose:
            - ``.id`` – an opaque account identifier
            - ``.deposit(money, source_id) -> bool``
        money:
            Value-object with an ``.amount`` attribute (int / Decimal).

        Returns
        -------
        bool
            ``True`` if the transfer completed successfully, ``False`` if the
            withdrawal was rejected by the source account.

        Raises
        ------
        ThresholdExceededException
            If ``money.amount > transfer_threshold``.
        """
        self._check_threshold(money)

        if not source_account.withdraw(money, target_account.id):
            return False

        target_account.deposit(money, source_account.id)
        return True

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _check_threshold(self, money) -> None:
        if money.amount > self._transfer_threshold:
            raise ThresholdExceededException(
                threshold=self._transfer_threshold,
                actual=money.amount,
            )
