"""Regression tests for parameter application and image selection."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from src.parameters import load_parameters, main as parameters_main, write_parameters
from src.targets import image_sources, selected_pairs


class ParameterWorkflowTests(unittest.TestCase):
    def test_apply_validates_and_updates_active_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, active = root / "tuned.json", root / "active.json"
            original = load_parameters()
            tuned = replace(original, improved=replace(original.improved, target=0.55))
            write_parameters(source, tuned)
            write_parameters(active, original)
            self.assertEqual(parameters_main(["apply", "--source", str(source), "--destination", str(active)]), 0)
            self.assertEqual(load_parameters(active), tuned)
            source.write_text('{"invalid": true}', encoding="utf-8")
            self.assertEqual(parameters_main(["apply", "--source", str(source), "--destination", str(active)]), 1)
            self.assertEqual(load_parameters(active), tuned)

    def test_legacy_improved_config_can_be_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "legacy.json"
            path.write_text(json.dumps({"target": 0.55}), encoding="utf-8")
            self.assertEqual(load_parameters(path).improved.target, 0.55)

    def test_select_directory_or_files_and_match_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for side in ("low", "high"):
                (root / side).mkdir()
                for name in ("a.png", "b.png"):
                    (root / side / name).write_bytes(b"image")
            low, high = root / "low", root / "high"
            self.assertEqual(len(image_sources(low, str(root))), 2)
            pairs = selected_pairs(low, high, None, "all", "b.png")
            self.assertEqual([(a.name, b.name) for a, b in pairs], [("b.png", "b.png")])
            self.assertEqual(len(selected_pairs(low, high, None, "all", "a.png,b.png")), 2)
            with self.assertRaises(ValueError):
                image_sources(low, "a.png,a.png")
            (high / "b.png").unlink()
            with self.assertRaises(ValueError):
                selected_pairs(low, high, None, "all", "b.png")

    def test_explicit_target_respects_requested_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for side in ("low", "high"):
                (root / side).mkdir()
                for name in ("a.png", "b.png"):
                    (root / side / name).write_bytes(b"image")
            (root / "manifest.json").write_text(
                json.dumps({"splits": {"dev": ["a.png"], "test": ["b.png"]}}), encoding="utf-8")
            pairs = selected_pairs(root / "low", root / "high", None, "test", str(root))
            self.assertEqual([low.name for low, _ in pairs], ["b.png"])
            with self.assertRaises(ValueError):
                selected_pairs(root / "low", root / "high", None, "test", "a.png")


if __name__ == "__main__":
    unittest.main()
