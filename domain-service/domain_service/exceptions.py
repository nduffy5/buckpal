"""Custom exceptions for the domain service."""


class ThresholdExceededException(Exception):
    """Raised when a money transfer amount exceeds the configured threshold."""

    def __init__(self, threshold: int, actual: int):
        super().__init__(
            f"Maximum threshold for transferring money exceeded: "
            f"tried to transfer {actual} but threshold is {threshold}!"
        )
        self.threshold = threshold
        self.actual = actual
