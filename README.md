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

The generated API reference is attached as `api-reference.md` to each
[GitHub release](https://github.com/emirkmo/dht_pi/releases).

## Maintainer instructions

Each pull request and push to `master` runs the mocked API tests and verifies
the source distribution and CPython 3.11–3.14 ARM64 wheels. Find the tested
files, generated API reference, and `SHA256SUMS` in the workflow artifact
named `build-<commit-sha>`. Builds before the first release tag use
`0.1.4.dev0`. After the first release tag, commits without a release tag use
a development version based on the most recent matching tag.

Before tagging `v0.1.4`, download the candidate artifact from a successful
`master` run and confirm repeated DHT22 readings on a Pi 3B+ running a 64-bit OS.
As the intended service user, verify `SHA256SUMS`, then install the wheel
that matches the Pi's Python version. For example, with CPython 3.11:

```sh
sha256sum --check SHA256SUMS
uv venv --python 3.11 .candidate
uv pip install --python .candidate/bin/python --no-build ./dht_pi-*-cp311-cp311-*aarch64.whl
```

Run the DHT22 example with `.candidate/bin/python`. Repeat it with at least
two seconds between samples and confirm that the service user can read
plausible humidity and temperature values without a GPIO access error.

Confirm that immutable releases are enabled in the repository and that Settings
→ Environments → `pypi` permits `v*` **tags**. Keep the existing PyPI trusted
publisher for `emirkmo/dht_pi`, `publish.yml`, and the `pypi` environment.

Tag the verified commit from the successful `master` run and push that tag:

```sh
git tag -a v0.1.4 <commit-sha> -m "Release dht-pi 0.1.4"
git push origin refs/tags/v0.1.4
```

The tag workflow rebuilds and tests the tagged commit, attaches the tested
files to a GitHub draft, and publishes the Python distributions through PyPI
Trusted Publishing. Approve the `pypi` environment deployment when GitHub
requests review. The workflow publishes the immutable GitHub release after
the PyPI file set matches the staged checksums and an ARM64 install succeeds.

If publication is interrupted, rerun the failed jobs. The workflow uses the
existing staged assets, uploads any files missing from PyPI, and stops if a
remote file differs from its staged checksum.

## Credits

The original library was written by Tony DiCola for Adafruit Industries.
See [LICENSE](LICENSE) for its MIT license.
