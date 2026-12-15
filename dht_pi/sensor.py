"""A DHT sensor connected to a Raspberry Pi."""

from dataclasses import dataclass, field

from .driver import Driver
from .reading import Reading, _read, _read_retry
from .retry import DEFAULT_RETRIES, MIN_DELAY_SECONDS, RetryConfig, select_retry_config
from .sensors import bcm_pin, model_code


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

    def __post_init__(self) -> None:
        object.__setattr__(self, "sensor", model_code(self.sensor, self.driver))
        object.__setattr__(self, "pin", bcm_pin(self.pin))

    def read(self) -> Reading:
        """Read relative humidity (%) and temperature (°C) once.

        Linux can miss the short pulses sent by the sensor. A timeout or
        bad checksum gives Reading(None, None). Use read_retry() if you
        want another try, or wait at least two seconds before reading the
        same sensor again. GPIO failures raise RuntimeError.
        """
        return _read(self.sensor, self.pin, self.driver)

    def read_retry(
        self,
        retries: int = DEFAULT_RETRIES,
        delay_seconds: float = MIN_DELAY_SECONDS,
        *,
        config: RetryConfig | None = None,
    ) -> Reading:
        """Read humidity (%) and temperature (°C), trying again after a missed sample.

        By default, allow 15 more tries with a two-second pause after each
        missed reading. Set retries=0 for one try, or pass config= to reuse
        a RetryConfig. GPIO failures raise RuntimeError immediately.

        You can unpack the result as humidity, temperature. A custom driver
        may return just one value. If all attempts fail, both values are None.
        """
        policy = select_retry_config(retries, delay_seconds, config)
        return _read_retry(self.sensor, self.pin, self.driver, policy)
