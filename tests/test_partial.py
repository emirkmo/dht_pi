from dht_pi.driver import Driver
from scripted_driver import ScriptedDriver
from rig import CHECKSUM_FAILURE, TIMEOUT, SensorRig, sample


class FirstSuccessfulSample:
    def test_custom_driver_observes_configured_retry_delay(self):
        device = ScriptedDriver(TIMEOUT, sample(54.123, -3.456))
        request = self.reader(device)
        with self.assertRaises(ValueError):
            request(delay_seconds=1)
        self.assertEqual(device.requests, [])
        self.assert_sample(request(delay_seconds=3.5), 54.123, -3.456)
        self.assertEqual(device.requests, [(22, 12)] * 2)
        self.assertEqual(self.now, 3.5)

    def test_argument_error_after_timeout_stops_retries(self):
        device = ScriptedDriver(TIMEOUT, (-3, None, None), sample(50, 20))
        with self.assertRaises(RuntimeError):
            self.reader(device)()
        self.assertEqual(device.requests, [(22, 12)] * 2)
        self.assertEqual(self.now, 2)

    def test_empty_success_waits_for_the_first_available_value(self):
        device = ScriptedDriver((0, None, None), (0, None, 0.0), sample(55, 20))
        self.assert_sample(self.reader(device)(), None, 0.0)
        self.assertEqual(self.now, 2)
        self.assertEqual(device.requests, [(22, 12)] * 2)

    def test_empty_successes_consume_the_retry_budget(self):
        device = ScriptedDriver((0, None, None), (0, None, None), sample(55, 20))
        self.assert_sample(self.reader(device)(retries=1), None, None)
        self.assertEqual(self.now, 2)
        self.assertEqual(device.requests, [(22, 12)] * 2)

    def test_temperature_alone_ends_retries_and_leaves_next_frame_for_next_request(self):
        device = ScriptedDriver((0, None, 21.5), (0, 55.0, None), TIMEOUT)
        request = self.reader(device)
        self.assert_sample(request(), None, 21.5)
        self.assertEqual(self.now, 0)
        self.assertEqual(device.requests, [(22, 12)])

        self.advance(2)
        self.assert_sample(request(), 55.0, None)
        self.assertEqual(device.requests, [(22, 12)] * 2)

    def test_zero_humidity_alone_is_success_even_when_a_complete_frame_follows(self):
        device = ScriptedDriver((0, 0.0, None), sample(55, 20))
        self.assert_sample(self.reader(device)(), 0.0, None)
        self.assertEqual(self.now, 0)
        self.assertEqual(device.requests, [(22, 12)])

    def test_partial_success_after_transient_failures_stops_the_clock(self):
        device = ScriptedDriver(TIMEOUT, CHECKSUM_FAILURE, (0, None, 0.0), sample(55, 20))
        self.assert_sample(self.reader(device)(retries=5), None, 0.0)
        self.assertEqual(self.now, 4)
        self.assertEqual(device.requests, [(22, 12)] * 3)

    def test_failed_frame_cannot_supply_a_partial_measurement(self):
        device = ScriptedDriver((-2, None, 21.5), (0, 40.0, None))
        self.assert_sample(self.reader(device)(retries=1), 40.0, None)
        self.assertEqual(self.now, 2)


class FunctionalRetry(FirstSuccessfulSample, SensorRig):
    def reader(self, device: Driver):
        def acquire(**policy):
            return self.api.read_retry(self.api.DHT22, 12, driver=device, **policy)

        return acquire


class SensorRetry(FirstSuccessfulSample, SensorRig):
    def reader(self, device: Driver):
        return self.api.Sensor(sensor=self.api.DHT22, pin=12, driver=device).read_retry


class SingleAttempt(SensorRig):
    def test_both_interfaces_preserve_the_missing_field(self):
        device = ScriptedDriver((0, None, -3.5), (0, 48.5, None))
        self.assert_sample(self.api.read(22, 12, driver=device), None, -3.5)
        self.advance(2)
        sensor = self.api.Sensor(sensor=22, pin=12, driver=device)
        self.assert_sample(sensor.read(), 48.5, None)
        self.assertEqual(device.requests, [(22, 12)] * 2)
