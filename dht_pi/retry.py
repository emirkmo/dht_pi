"""Timing and attempt limits for DHT sensors."""

from dataclasses import dataclass
from math import isfinite
from typing import TypeGuard

DEFAULT_RETRIES = 15
MIN_DELAY_SECONDS = 2


@dataclass(frozen=True)
class RetryConfig:
    """How many more tries to allow and how long to wait after a missed sample."""

    retries: int = DEFAULT_RETRIES
    delay_seconds: int | float = MIN_DELAY_SECONDS

    def __post_init__(self) -> None:
        if not _is_retry_count(self.retries):
            raise TypeError("retries must be an integer")
        if self.retries < 0:
            raise ValueError("retries cannot be negative")

        delay = self.delay_seconds
        if not _is_delay_seconds(delay):
            raise TypeError("delay_seconds must be an int or float")
        if not isfinite(delay) or delay < MIN_DELAY_SECONDS:
            raise ValueError(f"Wait at least {MIN_DELAY_SECONDS} seconds between attempts")


def _is_retry_count(value: object) -> TypeGuard[int]:
    # Python treats bool as an int, but a retry count must be explicit.
    return isinstance(value, int) and not isinstance(value, bool)


def _is_delay_seconds(value: object) -> TypeGuard[int | float]:
    # Exclude booleans even though Python treats them as integers.
    return isinstance(value, (int, float)) and not isinstance(value, bool)
