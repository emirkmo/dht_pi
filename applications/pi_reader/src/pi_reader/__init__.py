"""A command-line example that consumes dht-pi's public sensor API."""

import argparse
from math import isfinite
import time

from dht_pi import AM2302, DHT11, DHT22, DHTResult, Sensor
from dht_pi.types.interfaces import Driver, Response


class SimulatedDriver:
    """Supply a repeatable sample without accessing GPIO hardware."""

    def read(self, model: int, pin: int, /) -> Response:
        return DHTResult.DHT_SUCCESS, 50.0, 21.5


def main() -> None:
    """Read a wired sensor, or try the same application with simulated data."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sensor", choices=("DHT11", "DHT22", "AM2302"), default="DHT22")
    parser.add_argument("--pin", type=int, default=12, help="Broadcom (BCM) GPIO number, not header position")
    parser.add_argument("--count", type=int, default=1, help="number of samples to request (default: 1)")
    parser.add_argument("--interval", type=float, default=2, help="seconds after a request before the next (minimum: 2)")
    parser.add_argument("--simulate", action="store_true", help="use fixed sample data instead of GPIO")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be at least 1")
    if not isfinite(args.interval) or args.interval < 2:
        parser.error("--interval must be at least 2 seconds")

    models = {"DHT11": DHT11, "DHT22": DHT22, "AM2302": AM2302}
    driver: Driver | None = SimulatedDriver() if args.simulate else None
    sensor = Sensor(models[args.sensor], pin=args.pin, driver=driver)
    for index in range(args.count):
        if index:
            time.sleep(args.interval)
        humidity, temperature = sensor.read_retry()
        fields: list[str] = []
        if humidity is not None:
            fields.append(f"Humidity {humidity:.1f}%")
        if temperature is not None:
            fields.append(f"Temperature {temperature:.1f} °C")
        print(", ".join(fields) if fields else "Sensor reading unavailable.", flush=True)
