import unittest

from dht_pi import DHT22, Raspberry_Pi_Driver, read


class DriverArgumentTests(unittest.TestCase):
    def test_out_of_range_pins_fail_before_gpio_access(self):
        for reader in (read, Raspberry_Pi_Driver.read):
            for pin in (-2**31, -1, 32, 2**31 - 1):
                with self.subTest(reader=reader, pin=pin):
                    with self.assertRaisesRegex(ValueError, "GPIO number 0 to 31"):
                        reader(DHT22.value, pin)

    def test_single_reads_preserve_native_integer_argument_parsing(self):
        for reader in (read, Raspberry_Pi_Driver.read):
            for pin in ("12", 12.9, None):
                with self.subTest(reader=reader, pin=pin):
                    with self.assertRaises(TypeError):
                        reader(DHT22.value, pin)

    def test_enum_sensor_with_an_invalid_pin_fails_before_gpio_access(self):
        with self.assertRaisesRegex(ValueError, "GPIO number 0 to 31"):
            read(DHT22, 32)


if __name__ == "__main__":
    unittest.main()
