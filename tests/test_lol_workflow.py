"""Checks for LOL preparation, metrics and controlled experiments."""

import json
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.algorithms import ImprovedConfig
from src.evaluate import build_methods, evaluate_dataset, paired_files, tuning_candidates
from src.main import save_image
from src.metrics import image_metrics
from src.prepare_lol import index_archive, prepare_pairs


class LolWorkflowTests(unittest.TestCase):
    def make_archive(self, path):
        with zipfile.ZipFile(path, "w") as archive:
            for split, count in (("our485", 4), ("eval15", 15)):
                for side in ("low", "high"):
                    for number in range(count):
                        archive.writestr(f"LOLdataset/{split}/{side}/{number}.png", f"{split}-{side}-{number}")
            archive.writestr("__MACOSX/LOLdataset/eval15/low/._0.png", "metadata")

    def test_prepare_is_repeatable_and_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive, data, manifest = root / "lol.zip", root / "data", root / "split.json"
            self.make_archive(archive)
            self.assertEqual(prepare_pairs(archive, data, 2, 42, manifest), (15, 2))
            first = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(prepare_pairs(archive, data, 2, 42, manifest), (15, 2))
            self.assertEqual(first, json.loads(manifest.read_text(encoding="utf-8")))
            self.assertEqual(len(paired_files(data / "low", data / "high")), 15)
            self.assertEqual(len(paired_files(data / "dev/low", data / "dev/high")), 2)
            target = data / "low/0.png"
            target.write_bytes(b"user change")
            with self.assertRaises(ValueError):
                prepare_pairs(archive, data, 2, 42, manifest)
            self.assertEqual(target.read_bytes(), b"user change")

    def test_unsafe_or_unmatched_archive_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../eval15/low/a.png", b"x")
            with zipfile.ZipFile(path) as archive, self.assertRaises(ValueError):
                index_archive(archive)

    def test_metrics_and_configuration(self):
        image = np.full((12, 12, 3), 0.5, dtype=np.float32)
        values = image_metrics(image, image)
        self.assertTrue(np.isinf(values["psnr"]))
        self.assertAlmostEqual(values["ssim"], 1.0)
        self.assertAlmostEqual(values["mean_brightness"], 0.5)
        self.assertEqual(values["mean_saturation"], 0)
        self.assertEqual(values["saturation_ratio"], 0)
        with self.assertRaises(ValueError):
            ImprovedConfig(max_gain=0)
        _, configs = build_methods("ablation", ImprovedConfig(), 0.5, 30)
        self.assertEqual(configs["gaussian_light"].illumination_method, "gaussian")
        self.assertFalse(configs["fixed_gamma"].adaptive_gamma)
        self.assertFalse(configs["no_denoise"].denoise)
        self.assertFalse(configs["no_sharpen"].sharpen)
        self.assertGreater(len(tuning_candidates(ImprovedConfig())), 1)
        with self.assertRaises(ValueError):
            tuning_candidates(replace(ImprovedConfig(), sharpen_strength=0))

    def test_tuning_writes_metrics_and_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            low, high, output = root / "low", root / "high", root / "out"
            image = np.full((12, 12, 3), 0.4, dtype=np.float32)
            save_image(low / "a.png", image)
            save_image(high / "a.png", image)
            with patch("src.evaluate.algorithms.improved", side_effect=lambda image, config: (image, {})):
                rows = evaluate_dataset(low, high, output, mode="tune", examples=0)
            self.assertGreater(len(rows), 1)
            for name in ("metrics.csv", "summary.csv", "run_config.json", "best_config.json"):
                self.assertTrue((output / name).is_file())
            self.assertEqual(json.loads((output / "best_config.json").read_text())["illumination_method"], "guided")


if __name__ == "__main__":
    unittest.main()
