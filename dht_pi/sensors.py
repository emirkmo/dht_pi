"""DHT model codes and wiring configuration."""

from decimal import Decimal
from enum import IntEnum
from numbers import Real
from operator import index

from .driver import Driver


class SensorType(IntEnum):
    DHT11 = 11
    DHT22 = 22
    AM2302 = 22


DHT11 = SensorType.DHT11
DHT22 = SensorType.DHT22
AM2302 = SensorType.AM2302


def bcm_pin(pin: int) -> int:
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


def model_code(sensor: int, driver: Driver | None) -> int:
    """The Pi knows the published models. Other drivers can use their own codes."""
    if isinstance(sensor, bool):
        raise TypeError("Expected an integer model code")
    code = index(sensor)
    return SensorType(code) if driver is None else code
