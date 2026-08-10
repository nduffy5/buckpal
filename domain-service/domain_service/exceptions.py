"""
Custom exceptions for the domain service.
"""


class ThresholdExceededException(Exception):
    """Raised when a money transfer amount exceeds the configured threshold.

    Attributes:
        threshold: The maximum allowed transfer amount (int).
        actual:    The amount that was attempted (int).
    """

    def __init__(self, threshold: int, actual: int) -> None:
        self.threshold = threshold
        self.actual = actual
        super().__init__(
            f"Maximum threshold for transferring money exceeded: "
            f"tried to transfer {actual} but threshold is {threshold}!"
        )
