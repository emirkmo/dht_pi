"""Decisions specific to this implementation, beyond the original 72 examples."""

from drivers import ScriptedDriver
from rig import SensorRig, sample


class SensorOptions(SensorRig):
    def test_falsey_driver_receives_custom_model_on_every_interface(self):
        class Device(ScriptedDriver):
            def __bool__(self):
                return False

        device = Device(*[(0, 0.0, None)] * 4)
        room = self.api.Sensor(501, 6, driver=device)
        self.assert_sample(room.read(), 0.0, None)
        self.assert_sample(room.read_retry(), 0.0, None)
        for acquire in (self.api.read, self.api.read_retry):
            self.assert_sample(acquire(501, 6, driver=device), 0.0, None)
        self.assertEqual(device.requests, [(501, 6)] * 4)
        self.assertEqual(self.attempts, [])

    def test_fractional_pin_cannot_silently_select_another_wire(self):
        for pin in (-0.5, 12.5, 31.9):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                self.api.Sensor(22, pin)

    def test_validated_wiring_is_fixed(self):
        room = self.sensor()
        with self.assertRaises(AttributeError):
            room.pin = 32
        self.given(sample(52, 18))
        self.assert_sample(room.read(), 52, 18)
        self.assertEqual(self.attempts, [(0, 22, 12)])

    def test_driver_is_part_of_configuration_but_omitted_from_repr(self):
        device = ScriptedDriver()
        room = self.api.Sensor(22, 12, driver=device)
        self.assertEqual(room, self.api.Sensor(22, "12", driver=device))
        self.assertNotEqual(room, self.api.Sensor(22, 12, driver=ScriptedDriver()))
        self.assertNotIn(repr(device), repr(room))
