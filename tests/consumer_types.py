"""Static consumer examples only. Runtime wiring conveniences are tested separately."""

from typing import assert_type

from dht_pi import DHT22, Sensor, read, read_retry
from drivers import Driver
from interfaces import ReadingInterface, SensorInterface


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
    monitor(Sensor(sensor=22, pin=pin, driver=device))
    display(read(DHT22, pin))
    display(read_retry(DHT22, pin))
    display(read(731, pin, driver=device))
    display(read_retry(DHT22, pin, driver=device))
