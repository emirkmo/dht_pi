"""DHT driver status codes and measurement values."""

from enum import IntEnum
from typing import NamedTuple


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
