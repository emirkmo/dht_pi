"""Supported DHT sensor models."""

from enum import Enum


class SensorType(Enum):
    """The sensor model connected to the GPIO pin."""

    DHT11 = 11
    """DHT11 sensor."""

    DHT22 = 22
    """DHT22 sensor."""

    AM2302 = 22
    """AM2302 sensor, an alias for DHT22."""


DHT11 = SensorType.DHT11
"""DHT11 sensor model."""

DHT22 = SensorType.DHT22
"""DHT22 sensor model."""

AM2302 = SensorType.AM2302
"""AM2302 sensor model."""
