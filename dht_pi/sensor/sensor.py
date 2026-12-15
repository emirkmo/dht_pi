"""A DHT sensor connected to a Raspberry Pi."""

import time
from dataclasses import dataclass, field
from decimal import Decimal
from numbers import Real
from operator import index
from types import EllipsisType

from ..drivers.raspberry_pi import pi_driver
from ..reading import DHTResult, Reading
from ..retry import DEFAULT_RETRY_CONFIG, RetryConfig
from ..types.interfaces import Driver
from .dht_sensors import SensorType


@dataclass(frozen=True)
class Sensor:
    """A DHT11, DHT22 or AM2302 and the GPIO pin its data wire connects to.

    Use Broadcom (BCM) numbering. For example, on a Raspberry Pi 3B+,
    GPIO 12 is physical pin 32 on the header. No hardware is accessed
    until you ask for a reading.
    """

    sensor: int
    pin: int
    driver: Driver | None = field(default=None, kw_only=True, repr=False)
    retry_config: RetryConfig = field(default=DEFAULT_RETRY_CONFIG, kw_only=True)

    def __post_init__(self) -> None:
        object.__setattr__(self, "sensor", _model_code(self.sensor, self.driver))
        object.__setattr__(self, "pin", _bcm_pin(self.pin))

    def read(self) -> Reading:
        """Read relative humidity (%) and temperature (°C) once.

        Linux can miss the short pulses sent by the sensor. A timeout or
        bad checksum gives Reading(None, None). Use read_retry() if you
        want another try, or wait at least two seconds before reading the
        same sensor again. GPIO failures raise RuntimeError.
        """
        driver = pi_driver() if self.driver is None else self.driver
        status, humidity, temperature = driver.read(int(self.sensor), self.pin)
        match status:
            case DHTResult.DHT_SUCCESS:
                return Reading(humidity, temperature)
            case DHTResult.DHT_ERROR_TIMEOUT | DHTResult.DHT_ERROR_CHECKSUM:
                return Reading(None, None)
            case DHTResult.DHT_ERROR_GPIO:
                raise RuntimeError(f"GPIO access failed on BCM pin {self.pin}. Check GPIO permissions.")
            case DHTResult.DHT_ERROR_ARGUMENT:
                raise RuntimeError(f"Driver rejected model {self.sensor} or BCM pin {self.pin}")
            case _:
                raise RuntimeError(f"Unknown DHT driver status {status}")

    def read_retry(
        self,
        retries: int | EllipsisType = ...,
        delay_seconds: int | float | EllipsisType = ...,
        *,
        config: RetryConfig | None = None,
    ) -> Reading:
        """Read humidity (%) and temperature (°C), trying again after a missed sample.

        Use this sensor's retry settings unless you pass a different config
        or override individual settings for this call. Set retries=0 for one
        try. GPIO failures raise RuntimeError immediately.

        You can unpack the result as humidity, temperature. A custom driver
        may return just one value. If all attempts fail, both values are None.
        """
        if retries is not ... or delay_seconds is not ...:
            if config is not None:
                raise TypeError("Choose config or individual retry settings")
            config = RetryConfig(
                self.retry_config.retries if retries is ... else retries,
                self.retry_config.delay_seconds if delay_seconds is ... else delay_seconds,
            )
        elif config is None:
            config = self.retry_config

        reading = self.read()
        for _ in range(config.retries):
            if reading.humidity is not None or reading.temperature is not None:
                break
            time.sleep(config.delay_seconds)
            reading = self.read()
        return reading


def _bcm_pin(pin: int) -> int:
    """Return a Broadcom (BCM) GPIO number, independent of header position.

    A pin from a configuration file may be text like "12". Accept whole
    numbers such as 12.0 too, but never round down to a different wire.
    """
    if isinstance(pin, bool):
        raise TypeError("A GPIO number cannot be True or False")
    if isinstance(pin, str):
        number = int(pin)
    elif isinstance(pin, (Real, Decimal)):
        number = int(pin)
        if number != pin:
            raise ValueError("A GPIO number must be a whole number")
    else:
        number = index(pin)
    if not 0 <= number <= 31:
        raise ValueError("BCM GPIO number must be between 0 and 31")
    return number


def _model_code(sensor: int, driver: Driver | None) -> int:
    """The Pi knows the published models. Other drivers can use their own codes."""
    if isinstance(sensor, bool):
        raise TypeError("Expected an integer model code")
    code = index(sensor)
    return SensorType(code) if driver is None else code
