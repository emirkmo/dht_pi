import re
import unittest
from pathlib import Path

from rig import TIMEOUT, SensorRig, sample


README = (Path(__file__).resolve().parents[1] / "README.md").read_text()


class SamplingGuidance(unittest.TestCase):
    def test_readers_can_find_the_minimum_recommended_sampling_interval(self):
        prose = re.sub(r"```.*?```", "", README, flags=re.S).lower()
        self.assertRegex(" ".join(prose.split()),
                         r"(?:at least|minimum(?: of)?|no faster than) (?:2|two) seconds?")


class GettingStarted(SensorRig):
    def test_first_python_example_handles_success_and_unavailability(self):
        example = re.search(r"```python\s*\n(.*?)```", README, re.I | re.S)
        self.assertIsNotNone(example, "Include a runnable Python example")
        for responses in ([sample(55, 21)], [TIMEOUT] * 16):
            with self.subTest(first_response=responses[0]):
                self.given(*responses)
                self.attempts.clear()
                exec(compile(example[1], "README.md", "exec"), {"__name__": "__main__"})
                self.assertTrue(self.attempts)
