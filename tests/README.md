# Python wrapper acceptance exercise

Start with the sensor and a consumer application. Run from the repository root
with Python 3.11+, a C compiler and Python development headers.

```sh
python3 -m unittest discover -s tests -v
```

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
   selection, pin boundaries and consumer initialization. Numeric GPIO text
   is a convenience for wiring configuration. Fractional pins and arbitrary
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

The current decoder validates one checksum over the complete frame and
provides no per-field validity. A zero payload on failure cannot establish a
valid temperature. Revisit partial recovery if a future driver supplies that
information. The current binding produces an integer status and two floats.
Malformed tuples, missing fields, NaN and infinity are outside the sensor
simulation contract. No per-sample Python schema validation is required.

Review before implementation whether invalid retry types and infinite delays
should fail before acquisition, and whether the subclass hook is a supported
extension point. The examples currently assume both. The original master
binding has no GPIO bounds check. Public entry points must reject invalid
wiring and unsupported models before calling it.

Run any eventual hardware checks separately on the Pi. Validate installed
artifacts through the packaging workflow after integrating the wrapper.
