"""Static consumer examples only. Runtime wiring conveniences are tested separately."""

from typing import assert_type

from dht_pi import DHT22, RetryConfig, Sensor
from dht_pi import Driver
from dht_pi.types.interfaces import ReadingInterface, SensorInterface


def display(reading: ReadingInterface) -> None:
    humidity, temperature = reading
    print(humidity, temperature, reading.humidity, reading.temperature)


def monitor(sensor: SensorInterface) -> None:
    display(sensor.read())
    display(sensor.read_retry(RetryConfig(retries=1, delay_seconds=2.5)))


def use_library(pin: int, device: Driver) -> None:
    room = Sensor(sensor=DHT22, pin=pin)
    assert_type(room.pin, int)
    monitor(room)
    config = RetryConfig(retries=2)
    display(room.read_retry(override_config=config))
    monitor(Sensor(sensor=731, pin=pin, driver=device))
