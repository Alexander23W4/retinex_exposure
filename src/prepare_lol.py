"""Validate the bundled LOL-v1 pairs and select their development or test split."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
DEFAULT_ROOT = Path("data/testbench/lol_v1_10")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def paired_files(low_dir, high_dir, limit=0):
    def files(directory):
        if not directory.is_dir():
            raise ValueError(f"Missing image directory: {directory}")
        result = {p.name: p for p in directory.iterdir()
                  if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES}
        if len({name.casefold() for name in result}) != len(result):
            raise ValueError(f"Duplicate filenames ignoring case in {directory}")
        return result

    low, high = files(low_dir), files(high_dir)
    if not low or low.keys() != high.keys():
        missing_high = sorted(low.keys() - high.keys())[:3]
        missing_low = sorted(high.keys() - low.keys())[:3]
        raise ValueError(f"Empty or unmatched pairs. Missing high: {missing_high}; missing low: {missing_low}")
    names = sorted(low, key=str.casefold)
    if limit:
        names = names[:limit]
    return [(low[name], high[name]) for name in names]


def select_pairs(pairs, manifest_path=None, split="all"):
    if split not in ("all", "dev", "test"):
        raise ValueError(f"Unknown split: {split}")
    if manifest_path is None:
        if split != "all":
            raise ValueError("A split manifest is required for dev or test")
        return pairs
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")
    splits = manifest.get("splits", {})
    if not isinstance(splits, dict) or set(splits) != {"dev", "test"}:
        raise ValueError("Manifest must define dev and test splits")
    for names in splits.values():
        if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
            raise ValueError("Each split must contain image filenames")
    names = splits["dev"] + splits["test"]
    if len(names) != len(set(names)) or set(names) != {low.name for low, _ in pairs}:
        raise ValueError("Manifest splits must cover every pair exactly once")
    if split == "all":
        return pairs
    selected = set(splits[split])
    return [(low, high) for low, high in pairs if low.name in selected]


def png_size(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise ValueError(f"Invalid PNG header: {path}")
    width, height = struct.unpack(">II", header[16:24])
    if not width or not height:
        raise ValueError(f"Invalid PNG dimensions: {path}")
    return width, height


def verify_dataset(root):
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")
    pairs = paired_files(root / "low", root / "high")
    select_pairs(pairs, manifest_path, "all")
    hashes = manifest.get("sha256", {})
    expected = {f"{side}/{path.name}" for low, high in pairs
                for side, path in (("low", low), ("high", high))}
    if not isinstance(hashes, dict) or set(hashes) != expected:
        raise ValueError("Manifest hashes must cover every paired image")
    for low, high in pairs:
        if png_size(low) != png_size(high):
            raise ValueError(f"Image dimensions differ for {low.name}")
        for side, path in (("low", low), ("high", high)):
            key = f"{side}/{path.name}"
            if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[key]:
                raise ValueError(f"SHA-256 mismatch: {path}")
    return len(pairs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args(argv)
    try:
        count = verify_dataset(args.root)
    except (OSError, ValueError, TypeError) as error:
        print(f"LOL validation failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified {count} paired images in {args.root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
