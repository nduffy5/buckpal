"""Custom domain exceptions."""


class ThresholdExceededException(Exception):
    """Raised when a transfer amount exceeds the configured threshold."""

    def __init__(self, threshold: int, actual: int) -> None:
        self.threshold = threshold
        self.actual = actual
        super().__init__(
            f"Maximum threshold for transferring money exceeded: "
            f"tried to transfer {actual} but threshold is {threshold}!"
        )


class InsufficientFundsException(Exception):
    """Raised when the source account has insufficient funds for a transfer."""

    def __init__(self, account_id: int, required: int, available: int) -> None:
        self.account_id = account_id
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient funds in account {account_id}: "
            f"required {required} but only {available} available."
        )
