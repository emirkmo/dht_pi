"""Read humidity and temperature from DHT sensors."""

import time
from enum import IntEnum
from typing import NamedTuple

from .driver import Driver, pi_driver
from .retry import DEFAULT_RETRIES, DEFAULT_RETRY_CONFIG, MIN_DELAY_SECONDS, RetryConfig
from .sensors import bcm_pin, model_code


class DHTResult(IntEnum):
    DHT_SUCCESS = 0
    DHT_ERROR_TIMEOUT = -1
    DHT_ERROR_CHECKSUM = -2
    DHT_ERROR_ARGUMENT = -3
    DHT_ERROR_GPIO = -4


class Reading(NamedTuple):
    """Relative humidity (%) and temperature (°C), in unpacking order."""

    humidity: float | None
    temperature: float | None


def read(sensor: int, pin: int, *, driver: Driver | None = None) -> Reading:
    """Read humidity (%) and temperature (°C) once using a Broadcom GPIO number.

    A missed sample returns Reading(None, None). Leave at least two seconds
    between requests to the same sensor or use read_retry().
    """
    return _read(model_code(sensor, driver), bcm_pin(pin), driver)


def read_retry(
    sensor: int,
    pin: int,
    retries: int = DEFAULT_RETRIES,
    delay_seconds: int | float = MIN_DELAY_SECONDS,
    *,
    driver: Driver | None = None,
    config: RetryConfig | None = None,
) -> Reading:
    """Read humidity (%) and temperature (°C), retrying timeouts and bad checksums.

    Retries count additional attempts. Wait at least two seconds
    between attempts. Pass config= to reuse settings across requests.
    GPIO failures raise RuntimeError immediately.
    """
    return _read_retry(
        model_code(sensor, driver), bcm_pin(pin), driver, retries, delay_seconds, config
    )


def _attempt(sensor: int, pin: int, driver: Driver) -> Reading | None:
    """None means the frame failed. A successful frame may have empty fields."""
    status, humidity, temperature = driver.read(int(sensor), pin)
    match status:
        case DHTResult.DHT_SUCCESS:
            return Reading(humidity, temperature)
        case DHTResult.DHT_ERROR_TIMEOUT | DHTResult.DHT_ERROR_CHECKSUM:
            return None
        case DHTResult.DHT_ERROR_GPIO:
            raise RuntimeError(f"GPIO access failed on BCM pin {pin}. Check GPIO permissions.")
        case DHTResult.DHT_ERROR_ARGUMENT:
            raise RuntimeError(f"Driver rejected model {sensor} or BCM pin {pin}")
        case _:
            raise RuntimeError(f"Unknown DHT driver status {status}")


def _read(sensor: int, pin: int, driver: Driver | None) -> Reading:
    frame = _attempt(sensor, pin, pi_driver() if driver is None else driver)
    return frame if frame is not None else Reading(None, None)


def _has_measurement(frame: Reading) -> bool:
    return frame.humidity is not None or frame.temperature is not None


def _read_retry(
    sensor: int,
    pin: int,
    driver: Driver | None,
    retries: int,
    delay_seconds: int | float,
    config: RetryConfig | None,
) -> Reading:
    # A float like 15.0 compares equal to the default but is not a retry count.
    if (
        not isinstance(retries, int)
        or retries != DEFAULT_RETRIES
        or delay_seconds != MIN_DELAY_SECONDS
    ):
        if config is not None:
            raise TypeError("Choose config or individual retry settings")
        config = RetryConfig(retries, delay_seconds)
    elif config is None:
        config = DEFAULT_RETRY_CONFIG

    if driver is None:
        driver = pi_driver()
    for attempt in range(config.retries + 1):
        if attempt:
            time.sleep(config.delay_seconds)
        frame = _attempt(sensor, pin, driver)
        if frame is not None and _has_measurement(frame):
            return frame
    return Reading(None, None)
