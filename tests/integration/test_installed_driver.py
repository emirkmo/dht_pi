"""I10. Install the candidate wheel as an ordinary consumer on a supported host."""

from pathlib import Path
from importlib.util import find_spec
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(find_spec("dht_pi").origin).resolve().parent


class BundledDriver(unittest.TestCase):
    def test_plain_install_supplies_the_default_driver(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "source"
            wheels = Path(work) / "wheels"
            project = Path(work) / "consumer"
            project.mkdir()
            source.mkdir()
            for name in ("pyproject.toml", "setup.py", "MANIFEST.in", "README.md", "LICENSE"):
                shutil.copy(ROOT / name, source)
            shutil.copytree(PACKAGE, source / "dht_pi",
                            ignore=shutil.ignore_patterns("*.so", "__pycache__"))
            shutil.copytree(ROOT / "source", source / "source")

            subprocess.run(
                ["uv", "build", "--wheel", "--python", sys.executable,
                 "--out-dir", wheels, source], cwd=work, check=True,
            )
            subprocess.run(
                ["uv", "init", "--bare", "--python", sys.executable],
                cwd=project, check=True,
            )
            subprocess.run(
                ["uv", "add", "--python", sys.executable,
                 "--no-index", "--find-links", wheels, "--no-build", "--prerelease=allow", "dht-pi"],
                cwd=project, check=True,
            )
            subprocess.run(
                [project / ".venv/bin/python", "-I", "-c", """
from importlib.machinery import ExtensionFileLoader
from unittest.mock import patch
from dht_pi import Raspberry_Pi_Driver as native

assert isinstance(native.__loader__, ExtensionFileLoader)
with patch.object(native, "read", return_value=(0, 51.0, 22.0)) as acquire:
    from dht_pi import DHT22, Sensor
    reading = Sensor(sensor=DHT22, pin=12).read_retry()
    assert (reading.humidity, reading.temperature) == (51.0, 22.0)
    acquire.assert_called_once_with(22, 12)
"""],
                cwd=project, check=True,
            )
