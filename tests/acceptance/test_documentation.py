from contextlib import redirect_stdout
from io import StringIO
import re
import unittest
from pathlib import Path

from tests.support.rig import TIMEOUT, SensorRig, sample


README = (Path(__file__).resolve().parents[2] / "README.md").read_text()


class SamplingGuidance(unittest.TestCase):
    def test_readers_can_find_the_minimum_recommended_sampling_interval(self):
        prose = re.sub(r"```.*?```", "", README, flags=re.S).lower()
        self.assertRegex(" ".join(prose.split()),
                         r"(?<![\w.])(?:2|two)\s*(?:s|seconds?)\b")


class GettingStarted(SensorRig):
    def test_first_python_example_handles_success_and_unavailability(self):
        example = re.search(r"```python\s*\n(.*?)```", README, re.I | re.S)
        self.assertIsNotNone(example, "Include a runnable Python example")
        for responses in ([sample(55, 21)], [TIMEOUT] * 16):
            with self.subTest(first_response=responses[0]):
                self.given(*responses)
                self.attempts.clear()
                output = StringIO()
                with redirect_stdout(output):
                    exec(compile(example[1], "README.md", "exec"), {"__name__": "__main__"})
                self.assertTrue(self.attempts)
                self.assertTrue(all((model, pin) == (22, 12) for _, model, pin in self.attempts))
                if responses[0] == TIMEOUT:
                    self.assertTrue(output.getvalue().strip())
                    self.assertNotIn("None", output.getvalue())
                else:
                    self.assertIn("55", output.getvalue())
                    self.assertIn("21", output.getvalue())
