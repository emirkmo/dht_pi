"""Supported DHT sensor models."""

from enum import Enum


class SensorType(Enum):
    """Supported sensor models. AM2302 is an alias for DHT22."""

    DHT11 = 11
    DHT22 = 22
    AM2302 = 22


# Helper defs for typing/enum noobs:
DHT11 = SensorType.DHT11

DHT22 = SensorType.DHT22

AM2302 = SensorType.AM2302
