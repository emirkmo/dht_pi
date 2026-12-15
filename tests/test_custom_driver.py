from unittest.mock import Mock

from dht_pi.driver import Driver
from scripted_driver import ScriptedDriver
from rig import SensorRig, sample


class DriverSelection(SensorRig):
    def test_driver_choice_is_local_to_each_sensor(self):
        first = ScriptedDriver(sample(50, 20), sample(51, 21))
        second = ScriptedDriver(sample(75, 12))
        indoor = self.api.Sensor(sensor=self.api.DHT22, pin=12, driver=first)
        outdoor = self.api.Sensor(sensor=self.api.DHT22, pin=12, driver=second)
        self.given(sample(45, 17))

        self.assert_sample(indoor.read(), 50, 20)
        self.assert_sample(outdoor.read_retry(), 75, 12)
        self.assert_sample(self.sensor().read(), 45, 17)
        self.advance(2)
        self.assert_sample(indoor.read_retry(), 51, 21)
        self.assertEqual(self.attempts, [(0, 22, 12)])
        self.assertEqual(first.requests, [(22, 12)] * 2)
        self.assertEqual(second.requests, [(22, 12)])

    def test_advanced_caller_can_address_a_driver_specific_model(self):
        device = ScriptedDriver(sample(61.123, 19.456))
        driver: Driver = device
        result = self.api.read(731, 12, driver=driver)
        self.assert_sample(result, 61.123, 19.456)
        self.assertEqual(device.requests, [(731, 12)])
        self.assertEqual(self.attempts, [])

    def test_custom_driver_can_decline_a_model_without_native_fallback(self):
        device = ScriptedDriver((-3, None, None))
        with self.assertRaises(RuntimeError):
            self.api.read(731, 12, driver=device)
        self.assertEqual(device.requests, [(731, 12)])
        self.assertEqual(self.attempts, [])

    def test_unknown_status_identifies_the_failure_and_stops_retries(self):
        device = ScriptedDriver((-99, None, None), sample(60, 18))
        with self.assertRaisesRegex(RuntimeError, "-99"):
            self.api.read_retry(self.api.DHT22, 12, driver=device)
        self.assertEqual(device.requests, [(22, 12)])
        self.assertEqual(self.now, 0)

    def test_custom_failure_leaves_default_sensor_available_for_its_own_request(self):
        default = self.sensor()
        self.given(sample(44, 18), sample(45, 19))
        self.assert_sample(default.read(), 44, 18)
        device = ScriptedDriver((-4, 0.0, 0.0))
        with self.assertRaises(RuntimeError):
            self.api.read_retry(self.api.DHT22, 12, driver=device)
        self.assertEqual(device.requests, [(22, 12)])
        self.assertEqual(self.attempts, [(0, 22, 12)])
        self.advance(2)
        self.assert_sample(default.read(), 45, 19)

    def test_driver_selection_requires_a_keyword(self):
        for entry in (self.api.Sensor, self.api.read):
            with self.subTest(entry=entry):
                device = ScriptedDriver(sample(50, 20))
                with self.assertRaises(TypeError):
                    entry(22, 12, device)
                self.assertEqual(device.requests, [])
                self.assertEqual(self.attempts, [])

    def test_custom_io_error_reaches_caller_without_retry_or_fallback(self):
        device = Mock(spec=Driver)
        device.read.side_effect = OSError(5, "I/O error")
        self.given(sample(45, 20))
        with self.assertRaises(OSError) as raised:
            self.api.read_retry(22, 12, driver=device)
        self.assertEqual(raised.exception.errno, 5)
        device.read.assert_called_once_with(22, 12)
        self.assertEqual(self.attempts, [])
        self.assertEqual(self.now, 0)
        self.assert_sample(self.sensor().read(), 45, 20)
