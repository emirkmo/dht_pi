from itertools import product

from rig import CHECKSUM_FAILURE, GPIO_FAILURE, TIMEOUT, SensorRig, sample


GOOD = sample(47, -2.5)


class RetryContract:
    def test_first_success_or_hard_failure_ends_the_request_within_budget(self):
        # Exhaust every sequence up to four attempts, including mixed failures.
        outcomes = (TIMEOUT, CHECKSUM_FAILURE, GOOD, GPIO_FAILURE)
        for replies in product(outcomes, repeat=4):
            for budget in range(4):
                with self.subTest(replies=replies, retries=budget):
                    self.given(*replies)
                    self.attempts.clear()
                    self.now = 0
                    allowed = replies[:budget + 1]
                    terminal = next((r for r in allowed if r in (GOOD, GPIO_FAILURE)), None)
                    count = allowed.index(terminal) + 1 if terminal else len(allowed)
                    if terminal == GPIO_FAILURE:
                        with self.assertRaisesRegex(RuntimeError, "GPIO"):
                            self.request(retries=budget)
                    else:
                        result = self.request(retries=budget)
                        expected = (47, -2.5) if terminal else (None, None)
                        self.assert_sample(result, *expected)
                    self.assertEqual(self.starts, list(range(0, 2 * count, 2)))
                    self.assertEqual(self.now, self.starts[-1])

    def test_default_budget_includes_the_sixteenth_attempt(self):
        self.given(*([TIMEOUT] * 15), GOOD)
        self.assert_sample(self.request(), 47, -2.5)
        self.assertEqual(self.starts, list(range(0, 32, 2)))

    def test_default_budget_leaves_the_next_sample_for_the_next_request(self):
        self.given(*([TIMEOUT] * 16), GOOD)
        self.assert_sample(self.request(), None, None)
        self.assertEqual(self.now, 30)
        self.assert_sample(self.request(), 47, -2.5)
        self.assertEqual(self.starts[-2:], [30, 30])

    def test_each_request_gets_its_full_budget(self):
        self.given(TIMEOUT, TIMEOUT, TIMEOUT, GOOD)
        self.assert_sample(self.request(retries=1), None, None)
        self.advance(2)
        self.assert_sample(self.request(retries=1), 47, -2.5)

    def test_configured_pause_follows_each_unsuccessful_attempt(self):
        self.duration = 0.5
        for delay in (2, 2.25, 7, 60.5):
            with self.subTest(delay=delay):
                self.now = 0
                self.attempts.clear()
                self.given(CHECKSUM_FAILURE, TIMEOUT, GOOD)
                result = self.request(retries=2, delay_seconds=delay)
                self.assert_sample(result, 47, -2.5)
                self.assertEqual(self.starts, [0, delay + 0.5, 2 * delay + 1])
                self.assertEqual(self.now, 2 * delay + 1.5)

    def test_invalid_policy_is_rejected_before_sampling(self):
        for options in (dict(retries=-1), dict(delay_seconds=1.999),
                        dict(retries=0, delay_seconds=0), dict(delay_seconds=-2),
                        dict(delay_seconds=float("nan")), dict(delay_seconds=float("inf"))):
            with self.subTest(options=options):
                self.given(GOOD)
                with self.assertRaises(ValueError):
                    self.request(**options)
                self.assertEqual(self.attempts, [])

    def test_retry_budget_must_be_an_integer_before_acquisition(self):
        for count in (1.5, "2", None):
            with self.subTest(retries=count):
                self.given(GOOD)
                with self.assertRaises(TypeError):
                    self.request(retries=count)
                self.assertEqual(self.attempts, [])


class ConfiguredSensor(RetryContract, SensorRig):
    def setUp(self):
        super().setUp()
        self.request = self.sensor().read_retry


class FunctionalRequest(RetryContract, SensorRig):
    def setUp(self):
        super().setUp()
        self.acquire_with_retries = self.api.read_retry

    def request(self, **options):
        return self.acquire_with_retries(self.api.DHT22, 12, **options)


class ModelTiming(SensorRig):
    def test_each_published_model_observes_the_sampling_interval(self):
        for model in (self.api.DHT11, self.api.DHT22, self.api.AM2302):
            with self.subTest(model=model):
                sensor = self.api.Sensor(sensor=model, pin=12)
                start = self.now
                self.attempts.clear()
                with self.assertRaises(ValueError):
                    sensor.read_retry(delay_seconds=1)
                self.assertEqual(self.attempts, [])
                self.given(TIMEOUT, sample(50, 20), TIMEOUT, sample(51, 21))
                self.assert_sample(sensor.read_retry(), 50, 20)
                self.advance(2)
                self.assert_sample(self.api.read_retry(model, 12, delay_seconds=3), 51, 21)
                self.assertEqual(self.starts, [start, start + 2, start + 4, start + 7])


class ReusableRetryConfig(SensorRig):
    def test_reuse_settings_across_requests_and_interfaces(self):
        config = self.api.RetryConfig(retries=1, delay_seconds=3)
        self.given(TIMEOUT, TIMEOUT, TIMEOUT, GOOD)
        self.assert_sample(self.sensor().read_retry(config=config), None, None)
        self.advance(2)
        self.assert_sample(self.api.read_retry(22, 12, config=config), 47, -2.5)
        self.assertEqual(self.starts, [0, 3, 5, 8])

    def test_invalid_settings_fail_at_configuration_time(self):
        with self.assertRaises(ValueError):
            self.api.RetryConfig(delay_seconds=1)
        with self.assertRaises(ValueError):
            self.api.RetryConfig(retries=-1)
        self.assertEqual(self.attempts, [])

    def test_conflicting_settings_fail_before_acquisition(self):
        config = self.api.RetryConfig(retries=1)
        with self.assertRaises(TypeError):
            self.sensor().read_retry(retries=2, config=config)
        self.assertEqual(self.attempts, [])
