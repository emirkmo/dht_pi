# Pi reader

A small application using the published `dht-pi` library. Copy it as a starting
point for your own project, or install its wheel on a supported 64-bit Pi.
The application has its own package, version and release tags. It is not
included in the library's wheel or source distribution.

## Develop on a Linux workstation

Once `dht-pi` 1.0.0rc1 or later is available on PyPI:

```sh
cd applications/pi_reader
uv run pi-reader --simulate
uv run pi-reader --simulate --count 3 --interval 2
```

Simulation runs the same application without accessing GPIO. By default uv
resolves the library from PyPI, just as it would in a separate application
repository. There is no workspace dependency on the local library checkout.
While only release candidates are available, use `uv run --prerelease=allow`
if your resolver requires it.

For deliberate testing against a local library checkout, use
`uv run --with ../../ pi-reader --simulate`. This is a development override;
it does not change the application's published dependency metadata.

## Build and deploy

Build on your workstation:

```sh
uv build
```

The application wheel is `dht_pi_reader-0.1.0-py3-none-any.whl`. It records a
dependency on `dht-pi`; it does not bundle your workstation's C extension.
Copy that wheel to the Pi and install it:

```sh
uv tool install --prerelease=allow ./dht_pi_reader-0.1.0-py3-none-any.whl
pi-reader --sensor DHT22 --pin 12 --count 10 --interval 2
```

The installer selects the library's ARM64 wheel from PyPI. The same application
wheel runs on x86-64 with simulation. Use `--no-build` on installation if you
want it to fail rather than compile a dependency when no compatible wheel exists.

`--pin` uses Broadcom (BCM) GPIO numbering, not the physical header position.
Allow at least two seconds between samples. The interval is measured after
the previous request completes, including any retries. Timeout and checksum
failures print "Sensor reading unavailable."; available partial measurements
are still printed. GPIO access failures raise the library's exception.

Maintainers can push `pi-reader-v0.1.0` (matching the application version in
its `pyproject.toml`) to build and test an application release on both
architectures. Its wheels and source distribution go to its own GitHub
release, not PyPI. A Pi can install the wheel's GitHub download URL directly
with `uv tool install --prerelease=allow URL`.
