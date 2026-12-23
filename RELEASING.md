# Building and releasing

The library and example application share this repository, but are independent
Python projects. The root publishes `dht-pi`; `applications/pi_reader` builds
`dht-pi-reader`. The application depends on the published library. Neither its
source nor its wheel is bundled in a library release.

## Library

Pull requests and master pushes run the behavior suite and Pyright, generate
an API reference, and build a source distribution. Native ARM64 and x86-64
runners build CPython 3.11–3.14 manylinux_2_28 wheels from that distribution.
Each wheel is installed outside the checkout and tested. ARM64 Debian bookworm
and trixie also check their system Python and rebuilding the sdist without Git.
The example application is built separately and exercised on both architectures.
No physical GPIO acquisition takes place in CI.

The final library bundle is named `build-COMMIT_SHA` and contains eight wheels,
one sdist, the API reference and SHA256SUMS. The application has its own artifact.
The checked-in library version is `0.0.0.dev0`, for development builds only.

To release:

1. Merge the changes and wait for **Build and verify** to pass on that master commit.
2. Push a new tag such as `v1.0.0rc3`, or `v1.0.0` for a stable release.
3. Approve the `pypi` environment deployment if approval is required.

The tag supplies the version in a temporary copy of `pyproject.toml`. The
checkout is unchanged; no version-bump PR or versioning plugin is needed.
Wheels are built from the tagged sdist, tested again, and checked for matching
metadata. The workflow attaches those tested files to a GitHub draft, uploads
the same distributions to PyPI, checks published hashes and installs on both
architectures, then publishes the immutable GitHub release. RC tags produce
GitHub prereleases. Master pushes build artifacts but do not publish to PyPI.

Keep the PyPI Trusted Publisher configured for `.github/workflows/publish.yml`
and the `pypi` environment. Allow release tags in that environment's deployment
rules. GitHub immutable releases must be enabled. Existing publisher permissions
and environment approval rules are not changed by these workflows.

If a publication is interrupted, rerun the workflow. The draft identifies the
original tested artifact; existing files must match its hashes. Missing uploads
resume without replacing existing PyPI distributions. A draft can only become
public after all expected distributions are verified. If an incomplete draft's
original Actions artifact has expired, stop and investigate rather than rebuild
and replace the files under the same version.

Candidate installation is explicit:

```sh
uv add dht-pi==1.0.0rc3
```

## Reference application

See [the Pi reader guide](applications/pi_reader/README.md) for development,
simulation and workstation-to-Pi deployment. Once a compatible library is on
PyPI, push an independent tag such as `pi-reader-v0.1.0`. Application tags
cannot trigger library publishing. They build a pure Python wheel and sdist,
resolve the published library without building it, and test installation on
both architectures before creating a separate GitHub release. The application
is not uploaded to PyPI. Its tag supplies its version in a temporary build copy.
