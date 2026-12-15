"""One acquisition from a DHT sensor."""

from enum import IntEnum
from typing import NamedTuple, Protocol

DEFAULT_RETRIES = 15
MIN_DELAY_SECONDS = 2


class Driver(Protocol):
    def read(self, model: int, pin: int, /) -> tuple[int, float | None, float | None]: ...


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
    """Acquire one frame without keeping a configured sensor."""
    from .sensor import Sensor

    return Sensor(sensor, pin, driver=driver).read()


def read_retry(
    sensor: int,
    pin: int,
    retries: int = DEFAULT_RETRIES,
    delay_seconds: float = MIN_DELAY_SECONDS,
    *,
    driver: Driver | None = None,
) -> Reading:
    """Acquire with the same retry policy as Sensor.read_retry()."""
    from .sensor import Sensor

    return Sensor(sensor, pin, driver=driver).read_retry(retries, delay_seconds)
