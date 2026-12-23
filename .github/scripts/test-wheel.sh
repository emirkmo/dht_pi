#!/usr/bin/env bash
set -euo pipefail

python_version=$1
package_version=$2
wheelhouse=$(realpath "$3")
repository=$(realpath "$(dirname "${BASH_SOURCE[0]}")/../..")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
uv venv --python "$python_version" venv
uv pip install --python venv/bin/python --no-index --no-build --no-deps \
  --find-links "$wheelhouse" "dht-pi==$package_version"
venv/bin/python -I "$repository/.github/scripts/check-installed.py" "$package_version"

# Copy the test context, not dht_pi: tests.support remains importable while all
# wrapper imports resolve to the installed wheel outside the checkout.
cp -r "$repository/tests" tests
cp -r "$repository/source" source
mkdir -p .github
cp -r "$repository/.github/scripts" .github/scripts
cp -r "$repository/applications" applications
cp "$repository/README.md" "$repository/pyproject.toml" \
  "$repository/setup.py" "$repository/MANIFEST.in" "$repository/LICENSE" .
venv/bin/python -I - <<'PY'
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
PY
