#!/usr/bin/env bash
set -euo pipefail

python_version=$1
package_version=$2
wheelhouse=$(realpath "$3")
test_suite=$(realpath "$(dirname "${BASH_SOURCE[0]}")/../../tests")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
uv venv --python "$python_version" venv
uv pip install --python venv/bin/python --no-index --no-build --no-deps \
  --find-links "$wheelhouse" "dht-pi==$package_version"
venv/bin/python -I - "$package_version" <<'PY'
from importlib.machinery import ExtensionFileLoader
from importlib.metadata import version
from pathlib import Path
import sys

from dht_pi import Raspberry_Pi_Driver, Reading, Sensor

assert version("dht-pi") == sys.argv[1]
assert isinstance(Raspberry_Pi_Driver.__loader__, ExtensionFileLoader)
assert Path(Raspberry_Pi_Driver.__file__).is_relative_to(Path(sys.prefix))
assert callable(Raspberry_Pi_Driver.read)
assert Sensor.read_retry.__annotations__["return"] is Reading
print(Raspberry_Pi_Driver.__file__)
PY

venv/bin/python -I -m unittest discover -s "$test_suite" -v
