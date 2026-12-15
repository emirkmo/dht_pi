"""A DHT sensor connected to a Raspberry Pi."""

import time
from dataclasses import dataclass, field

from .driver import Driver, pi_driver
from .reading import DHTResult, Reading
from .retry import DEFAULT_RETRIES, DEFAULT_RETRY_CONFIG, MIN_DELAY_SECONDS, RetryConfig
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
        retries: int = DEFAULT_RETRIES,
        delay_seconds: int | float = MIN_DELAY_SECONDS,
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

        reading = self.read()
        for _ in range(config.retries):
            if reading.humidity is not None or reading.temperature is not None:
                break
            time.sleep(config.delay_seconds)
            reading = self.read()
        return reading
