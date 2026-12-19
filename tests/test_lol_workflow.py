"""Checks for bundled LOL pairs, metrics and controlled experiments."""

import hashlib
import json
import struct
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.algorithms import ImprovedConfig
from src.evaluate import build_methods, evaluate_dataset, tuning_candidates
from src.main import save_image
from src.metrics import image_metrics
from src.parameters import AlgorithmParameters, load_parameters
from src.prepare_lol import DEFAULT_ROOT, paired_files, select_pairs, verify_dataset


class LolWorkflowTests(unittest.TestCase):
    def test_bundled_dataset_and_splits(self):
        self.assertEqual(verify_dataset(DEFAULT_ROOT), 10)
        pairs = paired_files(DEFAULT_ROOT / "low", DEFAULT_ROOT / "high")
        manifest = DEFAULT_ROOT / "manifest.json"
        dev = select_pairs(pairs, manifest, "dev")
        test = select_pairs(pairs, manifest, "test")
        self.assertEqual((len(dev), len(test)), (3, 7))
        self.assertFalse({low.name for low, _ in dev} & {low.name for low, _ in test})

    def test_hash_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            header = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 8, 8)
            hashes = {}
            for side in ("low", "high"):
                (root / side).mkdir()
                for name in ("a.png", "b.png"):
                    data = header + b"original"
                    (root / side / name).write_bytes(data)
                    hashes[f"{side}/{name}"] = hashlib.sha256(data).hexdigest()
            manifest = {"splits": {"dev": ["a.png"], "test": ["b.png"]}, "sha256": hashes}
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(verify_dataset(root), 2)
            (root / "low/a.png").write_bytes(header + b"changed")
            with self.assertRaises(ValueError):
                verify_dataset(root)

    def test_overlapping_split_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_text(json.dumps({"splits": {"dev": ["a.png"], "test": ["a.png"]}}),
                                encoding="utf-8")
            with self.assertRaises(ValueError):
                select_pairs([(Path("a.png"), Path("a.png"))], manifest, "test")

    def test_metrics_and_configuration(self):
        image = np.full((12, 12, 3), 0.5, dtype=np.float32)
        values = image_metrics(image, image)
        self.assertTrue(np.isinf(values["psnr"]))
        self.assertAlmostEqual(values["ssim"], 1.0)
        self.assertAlmostEqual(values["mean_brightness"], 0.5)
        self.assertEqual(values["mean_saturation"], 0)
        with self.assertRaises(ValueError):
            ImprovedConfig(max_gain=0)
        _, configs = build_methods("ablation", AlgorithmParameters())
        self.assertEqual(configs["gaussian_light"].illumination_method, "gaussian")
        self.assertFalse(configs["fixed_gamma"].adaptive_gamma)
        self.assertFalse(configs["no_denoise"].denoise)
        self.assertFalse(configs["no_sharpen"].sharpen)
        self.assertGreater(len(tuning_candidates(ImprovedConfig())), 1)
        with self.assertRaises(ValueError):
            tuning_candidates(replace(ImprovedConfig(), sharpen_strength=0))

    def test_tuning_writes_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            low, high, output = root / "low", root / "high", root / "out"
            image = np.full((12, 12, 3), 0.4, dtype=np.float32)
            save_image(low / "a.png", image)
            save_image(high / "a.png", image)
            parameters = replace(load_parameters(), gamma=0.8, msr_sigmas=(5, 20))
            with patch("src.evaluate.algorithms.improved", side_effect=lambda image, config: (image, {})):
                rows = evaluate_dataset(low, high, output, mode="tune", parameters=parameters, examples=0)
            self.assertGreater(len(rows), 1)
            for name in ("metrics.csv", "summary.csv", "run_config.json", "best_config.json"):
                self.assertTrue((output / name).is_file())
            self.assertEqual(load_parameters(output / "best_config.json").improved, load_parameters().improved)
            self.assertEqual(load_parameters(output / "best_config.json").gamma, 0.8)
            self.assertEqual(load_parameters(output / "best_config.json").msr_sigmas, (5, 20))


if __name__ == "__main__":
    unittest.main()
