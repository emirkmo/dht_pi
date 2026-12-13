"""A DHT sensor connected to a Raspberry Pi."""

from dataclasses import dataclass

from .reading import Reading, _validate_pin, read, read_retry
from .sensors import SensorType


@dataclass
class Sensor:
    """A DHT11, DHT22, or AM2302 sensor on a BCM GPIO pin from 0 to 31."""

    sensor: SensorType
    """Sensor model."""

    pin: int
    """BCM GPIO number."""

    def __init__(self, sensor: SensorType, pin: int) -> None:
        """Configure the sensor model and BCM GPIO pin."""
        self.sensor = SensorType(sensor)
        self.pin = _validate_pin(pin)

    def read(self) -> Reading:
        """Take a fresh sample in humidity percent and degrees Celsius.

        A timeout or checksum error returns Reading(None, None). Hard driver
        errors raise RuntimeError. Leave at least two seconds between reads
        of the same sensor.
        """
        return read(self.sensor, self.pin)

    def read_retry(self, retries: int = 15, delay_seconds: float = 2) -> Reading:
        """Take a fresh sample and retry transient failures.

        Retries count additional attempts after the first read and must be
        non-negative. Delay at least two seconds between attempts. Exhausted
        retries return Reading(None, None). Hard driver errors raise
        RuntimeError immediately.
        """
        return read_retry(self.sensor, self.pin, retries, delay_seconds)
