import unittest
from unittest.mock import call, patch

from dht_pi import DHT11, DHT22, DHTResult, Reading, Sensor, read, read_retry


class ReadingTests(unittest.TestCase):
    def setUp(self):
        self.driver = self.enterContext(patch("dht_pi.reading.driver.read"))
        self.sleep = self.enterContext(patch("dht_pi.reading.time.sleep"))
        self.sensor = Sensor(sensor=DHT22, pin=12)

    def test_public_driver_statuses(self):
        from dht_pi.reading import DHTResult as ReadingDHTResult

        self.assertIs(DHTResult, ReadingDHTResult)
        self.assertEqual(
            {status.name: status.value for status in DHTResult},
            {
                "DHT_SUCCESS": 0,
                "DHT_ERROR_TIMEOUT": -1,
                "DHT_ERROR_CHECKSUM": -2,
                "DHT_ERROR_ARGUMENT": -3,
                "DHT_ERROR_GPIO": -4,
            },
        )
        self.assertEqual(DHTResult.DHT_ERROR_GPIO, -4)

    def test_constructor(self):
        self.assertIs(self.sensor.sensor, DHT22)
        self.assertEqual(self.sensor.pin, 12)
        self.assertEqual(Sensor(sensor=11, pin="0"), Sensor(sensor=DHT11, pin=0))
        for sensor, pin in [(999, 12), (DHT22, -1), (DHT22, 32), (DHT22, None)]:
            with self.subTest(sensor=sensor, pin=pin), self.assertRaises(ValueError):
                Sensor(sensor=sensor, pin=pin)
        self.driver.assert_not_called()

    def test_constructor_preserves_pin_conversion_and_post_init_hook(self):
        class CustomSensor(Sensor):
            def __post_init__(self):
                super().__post_init__()
                self.initialized = True

        for pin in ("12", 12.9):
            with self.subTest(pin=pin):
                sensor = CustomSensor(sensor=22, pin=pin)
                self.assertEqual(sensor.pin, 12)
                self.assertIs(sensor.sensor, DHT22)
                self.assertTrue(sensor.initialized)

    def test_reads_have_named_fields_in_tuple_order_and_take_fresh_samples(self):
        self.driver.side_effect = [(0, 60 + sample, 20 + sample) for sample in range(4)]
        readings = (
            self.sensor.read(),
            read(DHT22.value, 12),
            self.sensor.read_retry(),
            read_retry(DHT22, 12),
        )
        for sample, reading in enumerate(readings):
            self.assertIsInstance(reading, Reading)
            humidity, temperature = reading
            self.assertEqual((humidity, temperature), (60 + sample, 20 + sample))
            self.assertEqual((reading.humidity, reading.temperature), (humidity, temperature))
        self.assertEqual(self.driver.call_args_list, [call(22, 12)] * 4)
        self.sleep.assert_not_called()

    def test_single_reads_return_an_empty_reading_for_transient_errors(self):
        self.driver.side_effect = [(-1, 0, 0), (-2, 0, 0)]
        for reading in (self.sensor.read(), read(DHT22, 12)):
            self.assertIsInstance(reading, Reading)
            self.assertEqual(reading, Reading(None, None))
        self.sleep.assert_not_called()

    def test_retry_recovers(self):
        self.driver.side_effect = [(-1, 0, 0), (-2, 0, 0), (0, 0.0, -3.0)]
        self.assertEqual(self.sensor.read_retry(retries=4, delay_seconds=2.5), Reading(0.0, -3.0))
        self.assertEqual(self.driver.call_args_list, [call(22, 12)] * 3)
        self.assertEqual(self.sleep.call_args_list, [call(2.5)] * 2)

    def test_retry_normalizes_the_pin_once_before_sampling(self):
        class Pin:
            conversions = 0

            def __int__(self):
                self.conversions += 1
                return 12

        first_attempt_pin = Pin()
        self.driver.return_value = (0, 60, 20)
        read_retry(22, first_attempt_pin)
        self.assertGreater(first_attempt_pin.conversions, 0)

        retry_pin = Pin()
        self.driver.reset_mock()
        self.driver.side_effect = [(-1, 0, 0), (-2, 0, 0), (0, 60, 20)]
        self.assertEqual(read_retry(22, retry_pin, retries=2), Reading(60, 20))
        self.assertEqual(retry_pin.conversions, first_attempt_pin.conversions)
        self.assertEqual(self.driver.call_args_list, [call(22, 12)] * 3)

    def test_retry_preserves_friendly_pin_conversion(self):
        self.driver.return_value = (0, 60, 20)
        for pin in ("12", 12.9):
            with self.subTest(pin=pin):
                self.assertEqual(read_retry(DHT22, pin), Reading(60, 20))
                self.driver.assert_called_with(22, 12)

    def test_exhaustion_counts_only_additional_attempts(self):
        self.driver.return_value = (-2, 0, 0)
        for retry in (self.sensor.read_retry, lambda **kwargs: read_retry(DHT22, 12, **kwargs)):
            for retries in (0, 1, 3):
                with self.subTest(retry=retry, retries=retries):
                    self.driver.reset_mock()
                    self.sleep.reset_mock()
                    reading = retry(retries=retries)
                    self.assertIsInstance(reading, Reading)
                    self.assertEqual(reading, Reading(None, None))
                    self.assertEqual(self.driver.call_count, retries + 1)
                    self.assertEqual(self.sleep.call_args_list, [call(2)] * retries)

    def test_invalid_retry_settings_fail_before_reading(self):
        for retry in (self.sensor.read_retry, lambda **kwargs: read_retry(DHT22, 12, **kwargs)):
            for kwargs in ({"retries": -1}, {"delay_seconds": 1.99}, {"delay_seconds": float("nan")}):
                with self.subTest(retry=retry, **kwargs), self.assertRaises(ValueError):
                    retry(**kwargs)
        self.driver.assert_not_called()
        self.sleep.assert_not_called()

    def test_hard_errors_propagate_without_retry(self):
        for retry in (self.sensor.read_retry, lambda: read_retry(DHT22, 12)):
            for status in (-3, -4, -99):
                with self.subTest(retry=retry, status=status):
                    self.driver.reset_mock()
                    self.driver.return_value = (status, 0, 0)
                    with self.assertRaises(RuntimeError):
                        retry()
                    self.driver.assert_called_once_with(22, 12)
        self.sleep.assert_not_called()

    def test_retry_stops_on_a_hard_error_after_a_transient_error(self):
        self.driver.side_effect = [(-1, 0, 0), (-4, 0, 0)]
        with self.assertRaisesRegex(RuntimeError, "/dev/gpiomem"):
            self.sensor.read_retry()
        self.assertEqual(self.driver.call_count, 2)
        self.sleep.assert_called_once_with(2)


if __name__ == "__main__":
    unittest.main()
