"""SendMoneyService: domain logic for transferring money between accounts."""
from domain_service.exceptions import ThresholdExceededException


class SendMoneyService:
    """Executes a money transfer between two accounts.

    Args:
        transfer_threshold: Maximum allowed transfer amount (inclusive).
                            Injected from config to keep the service testable
                            without environment variable manipulation.
    """

    def __init__(self, transfer_threshold: int) -> None:
        self._transfer_threshold = transfer_threshold

    def execute(self, source_account, target_account, money) -> bool:
        """Transfer *money* from *source_account* to *target_account*.

        Args:
            source_account: Account to withdraw from.  Must expose
                ``id`` attribute and ``withdraw(money, target_id) -> bool``.
            target_account: Account to deposit into.  Must expose
                ``id`` attribute and ``deposit(money, source_id) -> bool``.
            money: Value object with an ``amount`` attribute.

        Returns:
            True if the transfer completed successfully, False if the
            withdrawal was rejected by the source account.

        Raises:
            ThresholdExceededException: If ``money.amount`` exceeds the
                configured transfer threshold.
        """
        if money.amount > self._transfer_threshold:
            raise ThresholdExceededException(self._transfer_threshold, money.amount)

        if not source_account.withdraw(money, target_account.id):
            return False

        target_account.deposit(money, source_account.id)
        return True
