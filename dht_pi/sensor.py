"""Configure a sensor once and acquire a fresh frame on each request."""

from dataclasses import dataclass, field
from importlib import import_module
import math
import time
from typing import cast

from .reading import DEFAULT_RETRIES, MIN_DELAY_SECONDS, DHTResult, Driver, Reading
from .sensors import SensorType


def _pi_driver() -> Driver:
    try:
        return cast(Driver, import_module(".Raspberry_Pi_Driver", __package__))
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "Cannot load dht_pi.Raspberry_Pi_Driver. Reinstall dht-pi on a "
            "supported Raspberry Pi or supply driver= explicitly."
        ) from exc


def _bcm_pin(pin: int) -> int:
    # A pin copied from a config file may be "12". Accept that, but never
    # silently turn a fractional pin into a different wire.
    if isinstance(pin, bool) or (isinstance(pin, float) and not pin.is_integer()):
        raise ValueError("BCM pin must be a whole number")
    try:
        number = int(pin)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid BCM pin {pin!r}") from exc
    if not 0 <= number <= 31:
        raise ValueError("BCM pin must be in the range 0–31")
    return number


def _has_measurement(frame: Reading) -> bool:
    return frame.humidity is not None or frame.temperature is not None


@dataclass(frozen=True)
class Sensor:
    """A fixed model, BCM pin and optional driver. Construction performs no I/O."""

    sensor: int
    pin: int
    driver: Driver | None = field(default=None, kw_only=True, repr=False)

    def __post_init__(self) -> None:
        if isinstance(self.sensor, bool) or not isinstance(self.sensor, int):
            raise ValueError("Expected an integer model code")
        if self.driver is None:
            object.__setattr__(self, "sensor", SensorType(self.sensor))
        object.__setattr__(self, "pin", _bcm_pin(self.pin))

    def _attempt(self) -> Reading | None:
        """None signals a failed frame. A successful frame may have empty fields."""
        driver = _pi_driver() if self.driver is None else self.driver
        status, humidity, temperature = driver.read(int(self.sensor), self.pin)
        match status:
            case DHTResult.DHT_SUCCESS:
                return Reading(humidity, temperature)
            case DHTResult.DHT_ERROR_TIMEOUT | DHTResult.DHT_ERROR_CHECKSUM:
                return None
            case DHTResult.DHT_ERROR_GPIO:
                raise RuntimeError(f"GPIO access failed on BCM pin {self.pin}")
            case DHTResult.DHT_ERROR_ARGUMENT:
                raise RuntimeError(f"Driver rejected model {int(self.sensor)} or BCM pin {self.pin}")
            case _:
                raise RuntimeError(f"Unknown DHT driver status {status}")

    def read(self) -> Reading:
        """Acquire once. A timeout or checksum failure leaves both fields empty."""
        frame = self._attempt()
        return frame if frame is not None else Reading(None, None)

    def read_retry(
        self, retries: int = DEFAULT_RETRIES, delay_seconds: float = MIN_DELAY_SECONDS
    ) -> Reading:
        """Return the first frame with either measurement, allowing retries extra attempts."""
        if isinstance(retries, bool) or not isinstance(retries, int):
            raise TypeError("retries must be an integer")
        if retries < 0:
            raise ValueError("retries must be nonnegative")
        if not math.isfinite(delay_seconds) or delay_seconds < MIN_DELAY_SECONDS:
            raise ValueError(f"delay_seconds must be finite and at least {MIN_DELAY_SECONDS}")

        for attempt in range(retries + 1):
            if attempt:
                time.sleep(delay_seconds)
            frame = self._attempt()
            if frame is not None and _has_measurement(frame):
                return frame
        return Reading(None, None)
