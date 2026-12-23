from dht_pi import RetryConfig
from tests.support.rig import CHECKSUM_FAILURE, TIMEOUT, SensorRig, sample


class Measurement(SensorRig):
    def test_monitor_can_use_one_sample_by_name_or_unpack_it(self):
        self.given(sample(54.7, 21.3))
        result = self.sensor().read_retry()
        self.assert_sample(result, 54.7, 21.3)
        self.assertEqual(self.attempts, [(0, 22, 12)])

    def test_successful_measurements_reach_the_application_without_filtering(self):
        for humidity, temperature in [(0, 0), (100, -3.7), (110, 93), (45, -65)]:
            with self.subTest(humidity=humidity, temperature=temperature):
                self.given(sample(humidity, temperature))
                result = self.api.Sensor(22, 12).read_retry()
                self.assert_sample(result, humidity, temperature)

    def test_single_attempt_reports_missing_data_even_if_next_sample_would_work(self):
        for failure in (TIMEOUT, CHECKSUM_FAILURE):
            with self.subTest(failure=failure):
                self.given(failure, sample(60.1, -3.7))
                started = self.now
                self.assert_sample(self.api.Sensor(self.api.DHT22, 12).read(), None, None)
                self.assertEqual(self.now, started)
                self.advance(2)
                self.assert_sample(self.sensor().read(), 60.1, -3.7)

    def test_every_request_acquires_even_if_the_environment_is_unchanged(self):
        sensor = self.sensor()
        self.given(sample(50, 20), sample(50, 20), TIMEOUT, sample(51, 22))
        first = sensor.read()
        self.assert_sample(sensor.read(), 50, 20)
        self.advance(2)
        self.assert_sample(sensor.read(), None, None)
        self.advance(2)
        self.assert_sample(sensor.read(), 51, 22)
        self.assert_sample(first, 50, 20)
        self.assertEqual(self.starts, [0, 0, 2, 4])

    def test_interleaved_sensors_keep_their_own_model_and_wiring(self):
        indoor = self.sensor()
        outdoor = self.api.Sensor(sensor=self.api.DHT11, pin=17)
        self.assertEqual(self.attempts, [])
        self.given(sample(52, 23), sample(80, 7), sample(53, 24))
        self.assert_sample(indoor.read_retry(), 52, 23)
        self.assert_sample(outdoor.read(), 80, 7)
        self.advance(2)
        self.assert_sample(indoor.read_retry(), 53, 24)
        self.assertEqual(self.attempts, [(0, 22, 12), (0, 11, 17), (2, 22, 12)])

    def test_caller_can_observe_a_change_after_a_missed_sample(self):
        sensor = self.sensor()
        for acquire, options in ((sensor.read, {}), (sensor.read_retry, {"override_config": RetryConfig(retries=0)})):
            with self.subTest(acquire=acquire):
                self.given(sample(42, 19), TIMEOUT, sample(58, 24))
                self.assert_sample(acquire(**options), 42, 19)
                self.advance(2)
                self.assert_sample(acquire(**options), None, None)
                self.advance(2)
                self.assert_sample(acquire(**options), 58, 24)
                self.advance(2)
