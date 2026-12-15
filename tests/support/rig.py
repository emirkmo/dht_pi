"""Hardware and time under test control. No Raspberry Pi required."""

import importlib
import sys
import time
import unittest
from types import ModuleType
from unittest.mock import patch

from dht_pi.types.interfaces import ReadingInterface, SensorInterface


TIMEOUT = (-1, 0.0, 0.0)
CHECKSUM_FAILURE = (-2, 0.0, 0.0)
GPIO_FAILURE = (-4, 0.0, 0.0)


def sample(humidity, temperature):
    return (0, float(humidity), float(temperature))


class SensorRig(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.duration = 0.0
        self.cancel_wait = False
        self.attempts = []
        self.responses = iter(())
        driver = ModuleType("dht_pi.Raspberry_Pi_Driver")
        driver.read = self.acquire
        self.enterContext(patch.dict(sys.modules, {driver.__name__: driver}))
        for name in list(sys.modules):
            if name == "dht_pi" or (name.startswith("dht_pi.") and name != driver.__name__):
                del sys.modules[name]
        self.enterContext(patch.object(time, "sleep", self.advance))
        self.api = importlib.import_module("dht_pi")

    def given(self, *responses):
        self.responses = iter(responses)

    def advance(self, seconds):
        if self.cancel_wait:
            raise KeyboardInterrupt
        self.now += seconds

    def acquire(self, model, pin):
        self.attempts.append((self.now, model, pin))
        self.now += self.duration
        response = next(self.responses, None)
        if response is None:
            self.fail(f"Unexpected acquisition: {self.attempts}")
        if isinstance(response, BaseException):
            raise response
        return response

    @property
    def starts(self):
        return [start for start, _, _ in self.attempts]

    def sensor(self, pin=12) -> SensorInterface:
        return self.api.Sensor(sensor=self.api.DHT22, pin=pin)

    def assert_sample(self, result: ReadingInterface, humidity, temperature):
        self.assertIsInstance(result, self.api.Reading)
        self.assertEqual(result.humidity, humidity)
        self.assertEqual(result.temperature, temperature)
        rh, celsius = result
        self.assertEqual((rh, celsius), (humidity, temperature))
