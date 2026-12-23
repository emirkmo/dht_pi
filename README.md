# dht-pi

Simplified & Modernized fork of Adafruit's Deprecated Python DHT Sensor Library, limited to
currently supported versions of Raspberry PI (Pi 2+, but create an issue if you want a Pi 1 port).
Provides a simple, safe, and typed reading of temperature and humidity
from [DHT11, DHT22, AND AM2302 sensors](https://www.adafruit.com/products/385) via GPIO pins.

For modern support by Adafruit, see their [CircuitPython libraries](https://learn.adafruit.com/dht-humidity-sensing-on-raspberry-pi-with-gdocs-logging/python-setup).

However, this simple library following modern python packaging was created because
`CircuitPython` is a convoluted Kitchen sink that is difficult to use.
I wouldn't recommend it.

This fork is not affiliated with Adafruit in any way. All copyrights belong to them except
for heavily modified or new code.

## Take a reading

On a Raspberry Pi supported by the bundled driver, install with `uv add dht-pi`.
Use the Broadcom (BCM) GPIO number for your sensor’s data wire. For
example, GPIO 12 is physical header pin 32 on a Raspberry Pi 3B+.

```python
from dht_pi import DHT22, Sensor

sensor = Sensor(sensor=DHT22, pin=12)
humidity, temperature = sensor.read_retry()

if humidity is not None:
    print(f"Humidity {humidity:.1f}%")
if temperature is not None:
    print(f"Temperature {temperature:.1f} °C")
if humidity is None and temperature is None:
    print("Sensor reading unavailable.")
```

Allow at least 2 seconds between samples from the same sensor, including
DHT11 and AM2302. Schedule separate calls yourself. Within a retry request,
`read_retry()` waits at least 2 seconds after an unsuccessful attempt ends.
The default budget is 15 additional attempts. Use `read()` for one attempt or
set `retries` and `delay_seconds` on `RetryConfig` to control the wait.

If you read a sensor regularly, choose your retry settings once. For example,
to allow two more tries with a three-second pause after each missed reading,

```python
from dht_pi import DHT22, RetryConfig, Sensor

settings = RetryConfig(retries=2, delay_seconds=3)
room = Sensor(DHT22, pin=12, retry_config=settings)
reading = room.read_retry()
```

To override both settings for one call, use
`room.read_retry(override_config=RetryConfig(retries=1, delay_seconds=4))`.
The next call uses the sensor's settings again.

Readings expose `.humidity` in percent and `.temperature` in degrees Celsius
and unpack in that order. Timeout and checksum failures leave both fields
unavailable. `Sensor.read_retry()` returns the first successful frame with either
measurement and preserves a missing field as `None`. GPIO and driver errors
end the request and raise an exception.

## Configure a sensor or driver

Choose DHT11, DHT22 or AM2302 and the BCM number of the GPIO pin you wired
to the data line (0–31). AM2302 uses the DHT22 model code. Use an integer
for the pin. A value like `"12"` from a configuration file also works.

The model and pin are validated when you create a `Sensor`. Assigning to
`sensor.sensor` or `sensor.pin` later skips those checks.

For simulation or other hardware, pass `driver=device` when constructing a
`Sensor`. A supplied driver can accept custom integer model codes. BCM pin
bounds still apply. The bundled extension is
loaded on the first read that needs it. If Python cannot import
`dht_pi.Raspberry_Pi_Driver`, check that the extension built successfully
when you installed dht-pi on your Pi.

A driver implements `read(model, pin)` with two positional integers and
returns a status code from `DHTResult`, humidity and temperature, in that
order. A successful response may omit either measurement. For example,

```python
from dht_pi import DHTResult, Sensor

class Thermometer:
    def read(self, model: int, pin: int, /) -> tuple[int, None, float]:
        return DHTResult.DHT_SUCCESS, None, 21.5

room = Sensor(sensor=501, pin=12, driver=Thermometer())
print(room.read_retry().temperature)
```

For a repeatable simulation, supply one response per read attempt.

```python
from dht_pi import DHT22, DHTResult, Sensor
from dht_pi.drivers.scripted import ScriptedDriver

driver = ScriptedDriver((DHTResult.DHT_SUCCESS, 48.0, 21.5))
room = Sensor(DHT22, 12, driver=driver)
print(room.read())
```

## Example application and releases

The independently packaged [Pi reader](applications/pi_reader/README.md) shows
how to develop with simulated readings on a workstation, build an application
wheel, and install it on a Pi with the platform-appropriate library dependency.
It is maintained in this repository but excluded from the published library.

See [Building and releasing](RELEASING.md) for CI, library release tags and
the application's separate release process.

## Original Author

Adafruit invests time and resources providing this open source code, please
support Adafruit and open-source hardware by purchasing products from Adafruit!

Written by Tony DiCola for Adafruit Industries.

MIT license, all text above must be included in any redistribution
(?: The license doesn't mention this, but I left this part in here as well as links to Adafruit)
