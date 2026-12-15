"""Timing and attempt limits for DHT sensors."""

from dataclasses import dataclass
from math import isfinite

DEFAULT_RETRIES = 15
MIN_DELAY_SECONDS = 2


@dataclass(frozen=True)
class RetryConfig:
    """How many more tries to allow and how long to wait after a missed sample."""

    retries: int = DEFAULT_RETRIES
    delay_seconds: int | float = MIN_DELAY_SECONDS

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        # Reject fractional retry counts before accessing the sensor.
        if not isinstance(self.retries, int):
            raise TypeError("retries must be an integer")
        if self.retries < 0:
            raise ValueError("retries cannot be negative")

        delay = self.delay_seconds
        if not isfinite(delay) or delay < MIN_DELAY_SECONDS:
            raise ValueError(f"Wait at least {MIN_DELAY_SECONDS} seconds between attempts")


DEFAULT_RETRY_CONFIG = RetryConfig()
