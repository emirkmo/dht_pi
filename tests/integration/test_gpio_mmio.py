"""Exercise native GPIO bit operations using memory instead of physical registers."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


class GPIOBitOperations(unittest.TestCase):
    def test_set_clear_and_input_masks_include_pin_31(self):
        root = Path(__file__).resolve().parents[2]
        fixture = Path(__file__).parent / "fixtures/gpio_mmio.c"
        compiler = shlex.split(os.environ.get("CC", "cc"))
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "gpio_mmio"
            subprocess.run([
                *compiler, "-std=c99", "-fsanitize=shift",
                "-fno-sanitize-recover=shift",
                "-I", root / "source", fixture, "-o", executable,
            ], check=True)
            subprocess.run([executable], check=True)
