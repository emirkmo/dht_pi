# Python wrapper acceptance exercise

Start with the sensor and a consumer application. Run from the repository root
with Python 3.11+, uv, a C compiler and Python development headers.

```sh
python3 -m unittest discover -s tests -v
UV_CACHE_DIR="$PWD/.uv-cache" uv run --no-project --with pyright==1.1.414 pyright
```

Pyright checks the implementation in dht_pi/ and the typed consumer
examples in tests/consumer_types.py, including their test protocols.
The test protocols describe how callers use the objects. No inheritance or
public protocol definitions are required. The static examples use integer
pins and expect an int back. Runtime examples also exercise wiring input
conveniences without requiring wider parameter annotations. Pyright runs
separately through uv and will report missing symbols until the API exists.

The public package exposes Sensor, SensorType, Reading, DHTResult, DHT11,
DHT22, AM2302, read and read_retry. Preserve the existing dht_pi.reading.DHTResult import. Reading provides named humidity (percent)
and temperature (degrees Celsius) and unpacks in that order. Leave users in
control of scheduling independent requests. Include a runnable first Python
example in README.md showing a DHT22 on BCM 12, printing both measurements or a clear unavailable message without raw None values,
and explain the two-second minimum in the surrounding prose.

The Python wrapper is intentionally absent at the review checkpoint. Expect
missing public API errors and a failing sampling guidance check. The two
binding tests can run independently.

```sh
python3 -m unittest discover -s tests -p test_driver_contract.py -v
```

## Review the examples

1. Start with one measurement in test_measurement.py. A successful frame may
   contain an implausible numeric reading. The library preserves it. A timeout
   or invalid checksum makes the whole frame unavailable. Independent requests
   perform independent acquisitions even when measured values are identical.
2. In test_retry.py, compare both consumer interfaces. The default permits
   15 extra attempts. The two-second minimum applies to all supported models.
   Each pause starts when a failed attempt finishes. A half-second attempt
   followed by a two-second pause puts the next start at 2.5 seconds.
   The exhaustive examples cover four possible outcomes per attempt and
   budgets of zero through three retries.
3. In test_configuration.py, check setup, documented accessors, sensor
   selection and pin boundaries. For wiring inputs 22, "22" and 22.0,
   Sensor.pin exposes the integer 22. Fractional pins and arbitrary
   convertible objects are outside the specification.
4. In test_failures.py, distinguish sensor communication failures from GPIO,
   system and interruption errors. In test_documentation.py, run the first
   Python example with a working and a silent sensor and check the README for
   explicit minimum sampling guidance.
5. The native binding test links the existing CPython wrapper against a
   controlled C acquisition function. It verifies the Python-facing response
   shape and integer argument parsing. It does not exercise GPIO or decode
   physical pulses.

## Handoff after review

Work in small red-green-refactor cycles. Begin with one named example. Keep
the native source intact. The approved examples are the acceptance criteria.
Raise ambiguities for review before altering them. Use the standard library
and keep configuration, timing and driver details out of consumer examples.
The rig substitutes the native module and time.sleep before package import.
Use time.sleep for retry pauses so the rig can advance simulated time and
interrupt a pause without waiting in real time. Tests observe acquisition
times, allowing a pause to be split across multiple sleeps.

## Feature I — Choose a driver on a supported platform

Keep the existing single distribution with its bundled native Pi extension.
Installation support is limited to platforms supported by that extension.
Driver selection happens in the Python wrapper at runtime. Keep the native
import behind the default acquisition path so that the wrapper and its
consumer tests can use a supplied driver independently.

| ID | Scenario | Expected behavior |
|---|---|---|
| I01 | Import `dht_pi` with the native module unavailable | The public Python API loads without attempting a native import. |
| I02 | Construct a valid `Sensor` with the default or a supplied driver | Construction succeeds without loading the native module or accessing hardware. |
| I03 | Call `Sensor.read()` with a simulated driver | The result comes from the selected driver. |
| I04 | Call `read(..., driver=device)` | Only the supplied device receives the request. |
| I05 | Call either retry API with a supplied driver | Every attempt uses that driver and follows the same retry and partial measurement policy. |
| I06 | Request default acquisition when the bundled extension cannot load | Fail at acquisition with an actionable error identifying the extension and preserve the underlying cause. |
| I07 | Supply a driver when importing the native module would fail | Acquisition succeeds without even attempting that import. |
| I08 | Interleave default and custom acquisitions in one process | Each request retains its selected backend. A custom failure never triggers fallback to the Pi driver. |
| I10 | Install with `uv add dht-pi` on a supported Pi | Ordinary acquisition uses the bundled driver without extras or explicit configuration. |

I09 (installation on platforms without native driver support) is out of
scope. It carries no roadmap commitment.

Run I01–I07 using test_driver_loading.py. I08 uses test_custom_driver.py.
I10 in test_installed_driver.py builds a fresh wheel and installs it by
package name from an isolated local wheelhouse. It checks the compiled
extension and substitutes its read function to avoid hardware access.

For import isolation, exercise a fresh interpreter with a probe that records
and blocks native import attempts. A preloaded fake native module can hide
eager imports. Run the wrapper scenarios from source with a simulated driver
and no compiled extension. Verify I10 separately using the installed package.

## Driver and sampling policy

Use the structural Driver protocol in drivers.py as the test-side specification.
A driver accepts two positional integers and returns a status, humidity and
temperature. A module, a Python instance or a compiled binding can satisfy
that contract. Consumers need no registration or base class.

The optional keyword-only argument `driver=` selects a backend for `Sensor`,
`read` or `read_retry`. The usual Pi calls require no extra arguments. For advanced
single attempts, read with an explicitly supplied custom driver forwards its
integer model code to that driver. An unknown code must never silently fall
back to the Pi driver. The example code 731 belongs only to the test device.
Custom model codes on the convenience APIs are unspecified. Document your choice.

The default strategy accepts the first successful frame containing either
measurement. Return that frame immediately, preserving any missing field.
Never merge frames. Timeout and checksum failures make the entire payload
unavailable. A successful frame with both fields absent consumes an attempt.
Retry after the configured pause if budget remains. Otherwise return an
unavailable reading. A future status-only strategy could accept that frame
immediately.
Keep the stopping rule replaceable. Additional strategies and their public
configuration syntax are deferred.

The Pi decoder validates a whole frame and returns two floats. Partial
success belongs to the custom driver examples. The native binding tests
establish its tighter guarantees separately. No per-sample schema validation
is required.

Reject invalid retry types and non-finite delays before acquisition.
Expose the configured model and GPIO pin through sensor.sensor and
sensor.pin. The native binding has no GPIO bounds check. Validate the Pi
model and BCM pin range before calling it.

Run any eventual hardware checks separately on the Pi. Validate installed
artifacts through the packaging workflow after integrating the wrapper.
