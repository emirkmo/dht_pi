"""Compile the real CPython binding against a controlled C acquisition function."""

import importlib.util
import ctypes
import os
from pathlib import Path
import shlex
import subprocess
import sysconfig
import tempfile
import unittest


class DriverContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[2] / "source"
        directory = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        fixture = directory / "acquire.c"
        fixture.write_text("""
#include "Raspberry_Pi_2/pi_2_dht_read.h"

int acquisition_count = 0;

int pi_2_dht_read(int sensor, int pin, float *humidity, float *temperature) {
    acquisition_count++;
    *humidity = 0.0f;
    *temperature = 0.0f;
    switch (pin) {
        case 0: return DHT_ERROR_TIMEOUT;
        case 1: return DHT_ERROR_CHECKSUM;
        case 2: return DHT_ERROR_GPIO;
        default:
            *humidity = 57.5f;
            *temperature = -2.5f;
            return DHT_SUCCESS;
    }
}
""")
        name = "Raspberry_Pi_Driver"
        library = directory / (name + sysconfig.get_config_var("EXT_SUFFIX"))
        compiler = shlex.split(os.environ.get("CC", "cc"))
        subprocess.run([
            *compiler, "-shared", "-fPIC", "-I", sysconfig.get_path("include"),
            "-I", source, source / "_Raspberry_Pi_2_Driver.c", fixture, "-o", library,
        ], check=True)
        spec = importlib.util.spec_from_file_location(name, library)
        cls.driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.driver)
        cls.acquisition_count = ctypes.c_int.in_dll(
            ctypes.CDLL(str(library)), "acquisition_count"
        )

    def test_driver_transports_status_and_two_floats_in_measurement_order(self):
        for pin, expected in ((12, (0, 57.5, -2.5)), (0, (-1, 0.0, 0.0)),
                              (1, (-2, 0.0, 0.0)), (2, (-4, 0.0, 0.0))):
            with self.subTest(pin=pin):
                response = self.driver.read(22, pin)
                self.assertIs(type(response), tuple)
                self.assertEqual(tuple(map(type, response)), (int, float, float))
                self.assertEqual(response, expected)

    def test_native_pin_argument_requires_an_integer(self):
        with self.assertRaises(TypeError):
            self.driver.read(22, "12")

    def test_out_of_range_pins_are_rejected_before_acquisition(self):
        for pin in (-2**31, -1, 32, 2**31 - 1):
            with self.subTest(pin=pin):
                before = self.acquisition_count.value
                with self.assertRaises(ValueError):
                    self.driver.read(22, pin)
                self.assertEqual(self.acquisition_count.value, before)

    def test_boundary_pins_reach_acquisition(self):
        for pin in (0, 31):
            with self.subTest(pin=pin):
                before = self.acquisition_count.value
                self.driver.read(22, pin)
                self.assertEqual(self.acquisition_count.value, before + 1)
