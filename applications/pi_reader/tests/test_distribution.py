"""The installed app records its library dependency without bundling native code."""

from importlib.metadata import distribution
import unittest


class ApplicationDistribution(unittest.TestCase):
    def test_application_wheel_is_portable_and_keeps_the_library_separate(self):
        app = distribution("dht-pi-reader")
        self.assertIn("Tag: py3-none-any", app.read_text("WHEEL"))
        self.assertTrue(any(requirement.startswith("dht-pi") for requirement in app.requires))
        self.assertFalse(any(str(path).startswith("dht_pi/") or str(path).endswith(".so")
                             for path in app.files))
