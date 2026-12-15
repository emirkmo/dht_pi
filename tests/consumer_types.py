"""Static consumer examples only. Runtime wiring conveniences are tested separately."""

from typing import assert_type

from dht_pi import DHT22, RetryConfig, Sensor, read, read_retry
from dht_pi.driver import Driver
from dht_pi.types.interfaces import ReadingInterface, SensorInterface


def display(reading: ReadingInterface) -> None:
    humidity, temperature = reading
    print(humidity, temperature, reading.humidity, reading.temperature)


def monitor(sensor: SensorInterface) -> None:
    display(sensor.read())
    display(sensor.read_retry(retries=1, delay_seconds=2.5))


def use_library(pin: int, device: Driver) -> None:
    room = Sensor(sensor=DHT22, pin=pin)
    assert_type(room.pin, int)
    monitor(room)
    config = RetryConfig(retries=2)
    display(room.read_retry(config=config))
    display(read_retry(DHT22, pin, config=config))
    monitor(Sensor(sensor=22, pin=pin, driver=device))
    display(read(DHT22, pin))
    display(read_retry(DHT22, pin))
    display(read(731, pin, driver=device))
    display(read_retry(DHT22, pin, driver=device))
