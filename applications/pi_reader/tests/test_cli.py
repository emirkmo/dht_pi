"""The example can run on a workstation and display unavailable or partial data."""

from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from dht_pi import Reading
from pi_reader import main


class ReaderCLI(unittest.TestCase):
    def run_reader(self, *arguments):
        output = StringIO()
        with patch("sys.argv", ["pi-reader", *arguments]), redirect_stdout(output):
            main()
        return output.getvalue()

    def test_simulation_displays_a_measurement_without_native_acquisition(self):
        with patch("dht_pi.sensor.sensor.pi_driver", side_effect=AssertionError("GPIO accessed")):
            output = self.run_reader("--simulate")
        self.assertIn("Humidity 50.0%", output)
        self.assertIn("Temperature 21.5 °C", output)

    def test_repeated_requests_wait_between_samples(self):
        with patch("pi_reader.time.sleep") as sleep:
            output = self.run_reader("--simulate", "--count", "3", "--interval", "2.5")
        self.assertEqual(len(output.splitlines()), 3)
        self.assertEqual(sleep.call_args_list, [((2.5,),), ((2.5,),)])

    def test_unavailable_and_partial_readings_remain_useful_to_the_user(self):
        for reading, expected in (
            (Reading(None, None), "Sensor reading unavailable."),
            (Reading(None, 0.0), "Temperature 0.0 °C"),
            (Reading(0.0, None), "Humidity 0.0%"),
        ):
            with self.subTest(reading=reading), patch("pi_reader.Sensor") as sensor:
                sensor.return_value.read_retry.return_value = reading
                self.assertEqual(self.run_reader().strip(), expected)

    def test_invalid_sampling_options_fail_before_creating_a_sensor(self):
        for arguments in (("--count", "0"), ("--interval", "1"), ("--interval", "nan")):
            with self.subTest(arguments=arguments), patch("pi_reader.Sensor") as sensor:
                with patch("sys.stderr", StringIO()), self.assertRaises(SystemExit) as failure:
                    self.run_reader(*arguments)
                self.assertEqual(failure.exception.code, 2)
                sensor.assert_not_called()
