import time, enum
from . import Raspberry_Pi_Driver as driver
from typing import NamedTuple
from .sensors import SensorType


class Reading(NamedTuple):
    humidity: float | None
    temperature: float | None


class DHTResult(enum.IntEnum):
    DHT_SUCCESS = 0
    DHT_ERROR_TIMEOUT = -1
    DHT_ERROR_CHECKSUM = -2
    DHT_ERROR_ARGUMENT = -3
    DHT_ERROR_GPIO = -4


def read(sensor: SensorType | int, pin: int) -> Reading:
    """Functional implementation of Sensor.read (contains actual implementation)"""
    sensor_value = sensor.value if isinstance(sensor, SensorType) else sensor
    return _read(sensor_value, pin)


def _read(sensor: int, pin: int) -> Reading:
    # Get a reading from C driver code.
    result, humidity, temperature = driver.read(sensor, pin)

    match result:
        case DHTResult.DHT_SUCCESS:
            return Reading(humidity, temperature)
        case DHTResult.DHT_ERROR_CHECKSUM | DHTResult.DHT_ERROR_TIMEOUT:
            # Transient Errros: Signal no result could be obtained, but the caller can retry.
            return Reading(None, None)
        case DHTResult.DHT_ERROR_GPIO:
            raise RuntimeError(
            'Error accessing GPIO. If `/dev/gpiomem` does not exist '
            'run this program as root or sudo.')
        case _:
            # Some kind of error occured.
            raise RuntimeError('Error calling DHT test driver read: {0}'.format(result))


def read_retry(
    sensor: SensorType | int, pin: int, retries: int = 15, delay_seconds: float | int = 2
) -> Reading:
    """Functional implementation of Sensor.read_retry  (contains actual implementation)"""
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
            return reading
        time.sleep(delay_seconds)
        reading = _read(sensor_value, pin_value)
    return reading
