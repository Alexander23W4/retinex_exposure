"""Boundary and reconstruction checks for Improved Retinex."""

import unittest

import numpy as np

from src.algorithms import improved


class ImprovedTests(unittest.TestCase):
    def test_images(self):
        rng = np.random.default_rng(42)
        shape = (64, 96, 3)
        highlight = np.full(shape, 0.05, dtype=np.float32)
        highlight[20:35, 40:55] = 1.0
        images = {
            "black": np.zeros(shape, dtype=np.float32),
            "constant": np.full(shape, 0.2, dtype=np.float32),
            "white": np.ones(shape, dtype=np.float32),
            "highlight": highlight,
            "random": rng.random(shape, dtype=np.float32),
        }
        for name, image in images.items():
            with self.subTest(name=name):
                result, maps = improved(image)
                self.assertEqual(result.shape, image.shape)
                self.assertEqual(result.dtype, np.float32)
                self.assertTrue(np.isfinite(result).all())
                self.assertGreaterEqual(result.min(), 0)
                self.assertLessEqual(result.max(), 1)
                for component in maps.values():
                    self.assertTrue(np.isfinite(component).all())
                reconstructed = maps["reflectance"] * maps["illumination"][..., None]
                self.assertLess(np.max(np.abs(image - reconstructed)), 1e-5)


if __name__ == "__main__":
    unittest.main()
