"""A DHT sensor connected to a Raspberry Pi."""

from dataclasses import dataclass

from .reading import Reading, _read, read_retry
from .sensors import SensorType


@dataclass
class Sensor:
    """A DHT11, DHT22, or AM2302 sensor on a BCM GPIO pin from 0 to 31."""

    sensor: SensorType
    pin: int

    def __post_init__(self):
        self._validate_sensor_pin()

    def _validate_sensor_pin(self):
        """validate sensor and pin, helping typing noobs"""
        if self.pin is None or int(self.pin) < 0 or int(self.pin) > 31:
            raise ValueError('Pin must be a valid GPIO number 0 to 31.')
        # Help typing noobs:
        self.pin = int(self.pin)
        self.sensor = SensorType(self.sensor)

    def read(self) -> Reading:
        """Take a fresh sample in humidity percent and degrees Celsius.

        A timeout or checksum error returns Reading(None, None). Hard driver
        errors raise RuntimeError. Leave at least two seconds between reads
        of the same sensor.
        """
        return _read(self.sensor.value, self.pin)

    def read_retry(self, retries: int = 15, delay_seconds: float = 2) -> Reading:
        """Take a fresh sample and retry transient failures.

        Retries count additional attempts after the first read and must be
        non-negative. Delay at least two seconds between attempts. Exhausted
        retries return Reading(None, None). Hard driver errors raise
        RuntimeError immediately.
        """
        return read_retry(self.sensor, self.pin, retries, delay_seconds)
