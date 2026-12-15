from enum import IntEnum


class SensorType(IntEnum):
    DHT11 = 11
    DHT22 = 22
    AM2302 = 22


DHT11 = SensorType.DHT11
DHT22 = SensorType.DHT22
AM2302 = SensorType.AM2302
