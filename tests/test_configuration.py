from dht_pi.types.interfaces import SensorInterface
from rig import SensorRig, sample


class Configuration(SensorRig):
    def test_configuration_file_pin_selects_the_wired_sensor(self):
        self.given(sample(42, 18), sample(43, 19))
        sensor = self.sensor(pin="12")
        self.assertEqual(sensor.pin, 12)
        self.assertEqual(sensor.sensor, self.api.DHT22)
        self.assert_sample(sensor.read(), 42, 18)
        self.advance(2)
        self.assert_sample(self.api.read_retry(22, "12"), 43, 19)
        self.assertEqual(self.attempts, [(0, 22, 12), (2, 22, 12)])

    def test_supported_models_and_boundary_pins_select_the_expected_device(self):
        for model, code in ((self.api.DHT11, 11), (self.api.DHT22, 22),
                            (self.api.AM2302, 22), (11, 11), (22, 22)):
            for pin in (0, 31):
                with self.subTest(model=model, pin=pin):
                    self.given(sample(60, 20))
                    self.api.read(model, pin)
                    self.assertEqual(self.attempts[-1], (self.now, code, pin))
                    self.advance(2)

    def test_unknown_model_never_reaches_the_default_pi_driver(self):
        for entry in (self.api.Sensor, self.api.read, self.api.read_retry):
            for model, error in ((0, ValueError), (19, ValueError), (None, TypeError)):
                with self.subTest(entry=entry, model=model):
                    self.attempts.clear()
                    with self.assertRaises(error):
                        entry(sensor=model, pin=12)
                    self.assertEqual(self.attempts, [])

    def test_invalid_wiring_is_rejected_before_acquisition(self):
        for entry in (self.api.Sensor, self.api.read, self.api.read_retry):
            for pin in (-1, 32):
                with self.subTest(entry=entry, pin=pin):
                    self.attempts.clear()
                    with self.assertRaises(ValueError):
                        entry(sensor=self.api.DHT22, pin=pin)
                    self.assertEqual(self.attempts, [])

    def test_unusable_configuration_file_pin_is_reported_at_setup(self):
        for entry in (self.api.Sensor, self.api.read_retry):
            for pin, error in ((None, TypeError), ("kitchen", ValueError)):
                with self.subTest(entry=entry, pin=pin):
                    self.attempts.clear()
                    with self.assertRaises(error):
                        entry(sensor=self.api.DHT22, pin=pin)
                    self.assertEqual(self.attempts, [])

    def test_configured_pin_is_available_as_an_integer_before_reading(self) -> None:
        for pin in (22, "22", 22.0):
            with self.subTest(pin=pin):
                sensor: SensorInterface = self.api.Sensor(sensor=22, pin=pin)
                self.assertIs(type(sensor.pin), int)
                self.assertEqual(sensor.pin, 22)
                self.assertEqual(sensor.sensor, self.api.DHT22)

    def test_integer_model_codes_expose_the_selected_model(self):
        for code, model in ((11, self.api.DHT11), (22, self.api.DHT22)):
            with self.subTest(code=code):
                self.assertEqual(self.api.Sensor(sensor=code, pin=12).sensor, model)

    def test_default_setup_supports_each_published_sensor_model(self):
        for model, code in ((self.api.DHT11, 11), (self.api.DHT22, 22),
                            (self.api.AM2302, 22)):
            with self.subTest(model=model):
                self.given(sample(55, 21), sample(56, 22))
                sensor = self.api.Sensor(sensor=model, pin=12)
                self.assertEqual(sensor.sensor, model)
                self.assert_sample(sensor.read_retry(), 55, 21)
                self.advance(2)
                self.assert_sample(self.api.read_retry(model, 12), 56, 22)
                self.assertEqual(self.attempts[-2:], [
                    (self.now - 2, code, 12), (self.now, code, 12)
                ])
                self.advance(2)
