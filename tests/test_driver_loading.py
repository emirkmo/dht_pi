"""Feature I. Each scenario starts without a cached package or native module."""

from pathlib import Path
import subprocess
import sys
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROBE = """
import sys
from unittest.mock import patch

sys.path[:0] = [sys.argv[1], sys.argv[2]]
from drivers import ScriptedDriver

attempts = []
failure = ImportError("native library unavailable for this test")

class BlockNative:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[-1] == "Raspberry_Pi_Driver":
            attempts.append(fullname)
            raise failure

sys.meta_path.insert(0, BlockNative())
pauses = []
patch("time.sleep", pauses.append).start()
from dht_pi import DHT22, Sensor, read, read_retry
assert not attempts, attempts
"""


class DriverLoading(unittest.TestCase):
    def in_fresh_process(self, scenario):
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c",
             PROBE + textwrap.dedent(scenario), str(ROOT), str(ROOT / "tests")],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_public_api_import_never_probes_the_native_extension(self):
        self.in_fresh_process("")

    def test_configuration_needs_neither_a_native_import_nor_a_sample(self):
        self.in_fresh_process("""
            device = ScriptedDriver()
            Sensor(sensor=DHT22, pin=12)
            Sensor(sensor=DHT22, pin=12, driver=device)
            assert not device.requests
            assert not attempts, attempts
        """)

    def test_custom_single_attempts_work_without_loading_native_code(self):
        self.in_fresh_process("""
            device = ScriptedDriver((0, 51.0, 18.0), (0, 49.0, 20.0))
            sensor = Sensor(sensor=DHT22, pin=12, driver=device)
            assert tuple(sensor.read()) == (51.0, 18.0)
            assert tuple(read(DHT22, 17, driver=device)) == (49.0, 20.0)
            assert device.requests == [(22, 12), (22, 17)]
            assert not attempts, attempts
        """)

    def test_both_retry_apis_use_the_selected_driver_until_a_value_arrives(self):
        self.in_fresh_process("""
            device = ScriptedDriver(
                (-1, 0.0, 0.0), (0, None, 0.0),
                (0, None, None), (0, 50.0, None),
            )
            starts = []
            acquire = device.read

            def timed_read(model, pin, /):
                starts.append(sum(pauses))
                return acquire(model, pin)

            device.read = timed_read
            sensor = Sensor(sensor=DHT22, pin=12, driver=device)
            assert tuple(sensor.read_retry()) == (None, 0.0)
            assert tuple(read_retry(DHT22, 17, driver=device)) == (50.0, None)
            assert device.requests == [(22, 12)] * 2 + [(22, 17)] * 2
            assert starts == [0, 2, 2, 4], starts
            assert sum(pauses) == 4, pauses
            assert not attempts, attempts
        """)

    def test_missing_default_driver_is_diagnosed_on_acquisition(self):
        self.in_fresh_process("""
            sensor = Sensor(sensor=DHT22, pin=12)
            assert not attempts
            try:
                sensor.read_retry()
            except Exception as error:
                assert attempts
                assert "Raspberry_Pi_Driver" in str(error), str(error)
                current = error
                seen = set()
                while current is not None and id(current) not in seen:
                    if current is failure:
                        break
                    seen.add(id(current))
                    current = current.__cause__ or current.__context__
                else:
                    raise AssertionError("Original import failure was lost") from error
                assert not pauses
            else:
                raise AssertionError("Default acquisition succeeded without a driver")

            device = ScriptedDriver((0, 55.0, 23.0))
            previous = attempts.copy()
            assert tuple(read(DHT22, 12, driver=device)) == (55.0, 23.0)
            assert attempts == previous
        """)
