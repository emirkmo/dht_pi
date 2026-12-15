from tests.support.rig import GPIO_FAILURE, TIMEOUT, SensorRig, sample


class Failures(SensorRig):
    def test_gpio_failure_after_timeout_ends_acquisition(self):
        self.given(TIMEOUT, GPIO_FAILURE, sample(50, 20))
        with self.assertRaisesRegex(RuntimeError, "GPIO"):
            self.sensor().read_retry()
        self.assertEqual(self.starts, [0, 2])
        self.assertEqual(self.now, 2)

    def test_system_errors_retain_diagnostic_information(self):
        error = OSError(5, "I/O error")
        self.given(error, sample(45, 20))
        with self.assertRaises(OSError) as raised:
            self.api.Sensor(22, 12).read_retry()
        self.assertEqual(raised.exception.errno, 5)
        self.assertEqual(self.starts, [0])

    def test_interruption_abandons_pending_retries(self):
        self.given(KeyboardInterrupt(), sample(45, 20))
        with self.assertRaises(KeyboardInterrupt):
            self.sensor().read_retry()
        self.assertEqual(self.starts, [0])

    def test_consumer_can_interpret_the_published_driver_status_codes(self):
        statuses = self.api.DHTResult
        self.assertEqual(statuses.DHT_SUCCESS, 0)
        self.assertEqual(statuses.DHT_ERROR_TIMEOUT, -1)
        self.assertEqual(statuses.DHT_ERROR_CHECKSUM, -2)
        self.assertEqual(statuses.DHT_ERROR_ARGUMENT, -3)
        self.assertEqual(statuses.DHT_ERROR_GPIO, -4)

    def test_cancel_during_retry_pause_prevents_further_sampling(self):
        self.given(TIMEOUT, sample(45, 20))
        self.cancel_wait = True
        with self.assertRaises(KeyboardInterrupt):
            self.sensor().read_retry()
        self.assertEqual(self.starts, [0])
