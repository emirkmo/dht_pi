from dht_pi import RetryConfig
from tests.support.rig import SensorRig, sample


class PublicInterface(SensorRig):
    def test_named_models_select_the_same_sensor_as_their_shortcuts(self):
        for name in ("DHT11", "DHT22", "AM2302"):
            with self.subTest(model=name):
                self.assertEqual(getattr(self.api.SensorType, name), getattr(self.api, name))

    def test_existing_status_import_is_available_to_driver_consumers(self):
        from dht_pi.reading import DHTResult

        self.assertIs(DHTResult, self.api.DHTResult)

    def test_default_star_import_includes_the_public_vocabulary(self):
        namespace = {}
        exec("from dht_pi import *", namespace)
        expected = {"Sensor", "SensorType", "DHTResult", "Reading",
                    "DHT11", "DHT22", "AM2302"}
        self.assertFalse(expected.difference(namespace))

    def test_single_attempt_and_zero_retries_agree_on_missing_data(self):
        self.given((-1, 0.0, 0.0), (-1, 0.0, 0.0), sample(0, 0))
        self.assert_sample(self.api.Sensor(22, 12).read(), None, None)
        self.advance(2)
        self.assert_sample(self.sensor().read_retry(RetryConfig(retries=0)), None, None)
        self.assertEqual(self.starts, [0, 2])
