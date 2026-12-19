"""Regression checks for testbench rendering and output."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.main import save_image
from src.testbench import comparison_image, main, preview


class TestbenchTests(unittest.TestCase):
    def test_comparison_renders_float_images(self):
        image = np.full((32, 48, 3), 0.4, dtype=np.float32)
        result = comparison_image([("Input", preview(image)), ("Gamma", preview(image))])
        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape, (310, 1260, 3))
        self.assertTrue(np.isfinite(result).all())
        self.assertGreater(result[:30].max(), 0.5)

    def test_gamma_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output = root / "input", root / "output"
            source.mkdir()
            save_image(source / "sample.png", np.full((32, 48, 3), 0.4, dtype=np.float32))
            status = main(["--input-dir", str(source), "--output", str(output),
                           "--algorithms", "gamma", "--max-side", "0"])
            self.assertEqual(status, 0)
            for name in ("input.png", "gamma.png", "comparison.png"):
                self.assertTrue((output / "sample.png" / name).is_file())
            self.assertTrue((output / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
