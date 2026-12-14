# dht-pi

Read humidity and temperature from DHT11, DHT22, and AM2302 sensors over GPIO
on a Raspberry Pi. This library is based on Adafruit's
[original Python DHT library](https://github.com/adafruit/Adafruit_Python_DHT).

## Installation

In a Python 3.11+ project on 64-bit Raspberry Pi OS, run:

```sh
uv add dht-pi
```

See the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)
if you need to install uv.

## Reading a DHT22

Use the BCM GPIO number for your data pin. GPIO 12 is physical header pin 32
on a Pi 3B+.

```python
from dht_pi import DHT22, Sensor

sensor = Sensor(sensor=DHT22, pin=12)
reading = sensor.read_retry()

if reading.humidity is None or reading.temperature is None:
    print("DHT22 reading unavailable")
else:
    print(f"{reading.humidity:.1f}% RH, {reading.temperature:.1f} °C")
```

The functions `read(DHT22, 12)` and `read_retry(DHT22, 12)` return the same
`Reading` type as the class methods. You can unpack it as
`humidity, temperature = reading`. Each call starts a fresh sample. Allow at
least two seconds between samples of the same sensor. `read_retry()` waits
between its own attempts, and `retries=0` takes one sample.

`Sensor` construction and `read_retry()` keep the `int(pin)` convenience,
so a GPIO number such as `"12"` works. Direct `read()` takes an integer pin.
All entry points require GPIO numbers from 0 to 31. Both functional helpers
accept a sensor constant such as `DHT22` or its integer value, `22`.

`DHTResult` exposes the native driver status codes as an `IntEnum`.
Read calls turn timeout and checksum statuses into unavailable readings and
raise `RuntimeError` for other driver errors, including unrecognized statuses.

## GPIO troubleshooting

- For unavailable readings, check the selected sensor model, BCM pin number,
  wiring, common ground, and the data-line pull-up specified for your sensor
  or module.
- For GPIO access errors, check that `/dev/gpiomem` exists and that the user
  running the program can read and write it. On Raspberry Pi OS it is typically
  owned by the `gpio` group. Restart the login session or service after
  changing group membership.

## Credits

The original library was written by Tony DiCola for Adafruit Industries.
See [LICENSE](LICENSE) for its MIT license.
