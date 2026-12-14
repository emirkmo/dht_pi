"""Read DHT sensors through the Raspberry Pi GPIO driver."""

import time
from enum import IntEnum
from typing import NamedTuple

from . import Raspberry_Pi_Driver as driver
from .sensors import SensorType


class Reading(NamedTuple):
    """A sample in (humidity percent, temperature Celsius) order.

    Both fields are None when a transient error prevents a reading.
    """

    humidity: float | None
    temperature: float | None


class DHTResult(IntEnum):
    """Status codes returned by the native DHT driver."""

    DHT_SUCCESS = 0
    DHT_ERROR_TIMEOUT = -1
    DHT_ERROR_CHECKSUM = -2
    DHT_ERROR_ARGUMENT = -3
    DHT_ERROR_GPIO = -4


def read(sensor: SensorType | int, pin: int) -> Reading:
    """Take a fresh sample from a sensor on a BCM GPIO pin.

    Accepts a SensorType or its integer value. A timeout or checksum error
    returns Reading(None, None). Hard driver errors raise RuntimeError.
    Pin is an integer BCM GPIO number from 0 to 31. Leave at least two
    seconds between successive reads of the same sensor.
    """
    sensor_value = sensor.value if isinstance(sensor, SensorType) else sensor
    return _read(sensor_value, pin)


def _read(sensor: int, pin: int) -> Reading:
    result, humidity, temperature = driver.read(sensor, pin)

    match result:
        case DHTResult.DHT_SUCCESS:
            return Reading(humidity, temperature)
        case DHTResult.DHT_ERROR_CHECKSUM | DHTResult.DHT_ERROR_TIMEOUT:
            return Reading(None, None)
        case DHTResult.DHT_ERROR_GPIO:
            raise RuntimeError(
                'Error accessing GPIO. If `/dev/gpiomem` does not exist '
                'run this program as root or sudo.'
            )
        case _:
            raise RuntimeError(f"Error calling DHT driver read: {result}")


def read_retry(
    sensor: SensorType | int, pin: int, retries: int = 15, delay_seconds: float = 2
) -> Reading:
    """Take a fresh sample, retrying timeouts and checksum errors.

    Retries are additional attempts after the first read. Delay at least two
    seconds between attempts. Negative retry counts and shorter delays raise
    ValueError. Exhausted retries return Reading(None, None). Hard driver
    errors raise RuntimeError immediately. Pin is converted with int(),
    allowing values such as "12", as in Sensor construction.
    """
    if retries < 0:
        raise ValueError("Retries must be non-negative.")
    if not delay_seconds >= 2:
        raise ValueError("DHT sensor retries must be at least two seconds apart.")

    sensor_value = SensorType(sensor).value
    if pin is None or int(pin) < 0 or int(pin) > 31:
        raise ValueError('Pin must be a valid GPIO number 0 to 31.')
    # Help typing noobs:
    pin_value = int(pin)

    reading = _read(sensor_value, pin_value)
    for _ in range(retries):
        if reading.humidity is not None and reading.temperature is not None:
            break
        time.sleep(delay_seconds)
        reading = _read(sensor_value, pin_value)
    return reading
