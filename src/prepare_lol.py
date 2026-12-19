"""Prepare disjoint LOL-v1 test and development pairs from the authors' archive."""

import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

DRIVE_ID = "157bjO1_cFuSd0HWDUuAmcHRJDVyWpOxB"
SOURCE_PAGE = "https://daooshee.github.io/BMVC2018website/"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def obtain_archive(path):
    if path.exists():
        if not path.is_file() or not zipfile.is_zipfile(path):
            raise ValueError(f"Invalid ZIP archive: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    command = [sys.executable, "-m", "gdown", "--continue", "-O", str(partial),
               f"https://drive.google.com/uc?id={DRIVE_ID}"]
    subprocess.run(command, check=True)
    if not zipfile.is_zipfile(partial):
        raise ValueError(f"Download is not a ZIP. Remove {partial} before retrying.")
    partial.replace(path)


def index_archive(archive):
    groups = {split: {side: {} for side in ("low", "high")} for split in ("our485", "eval15")}
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        path = PurePosixPath(entry.filename.replace("\\", "/"))
        if "__MACOSX" in path.parts or path.name.startswith("."):
            continue
        if len(path.parts) < 3 or path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        split, side, name = path.parts[-3:]
        if split not in groups or side not in groups[split]:
            continue
        if path.is_absolute() or ".." in path.parts or name in (".", ".."):
            raise ValueError(f"Unsafe archive path: {entry.filename}")
        if any(existing.casefold() == name.casefold() for existing in groups[split][side]):
            raise ValueError(f"Duplicate archive filename: {split}/{side}/{name}")
        groups[split][side][name] = entry.filename
    for split, sides in groups.items():
        if not sides["low"] or sides["low"].keys() != sides["high"].keys():
            raise ValueError(f"Missing or unmatched low/high images in {split}")
    return groups


def prepare_pairs(archive_path, data_dir, dev_count=10, seed=42, manifest_path=None):
    if dev_count < 1:
        raise ValueError("dev-count must be positive")
    with zipfile.ZipFile(archive_path) as archive:
        groups = index_archive(archive)
        train = sorted(groups["our485"]["low"])
        test = sorted(groups["eval15"]["low"])
        if len(test) != 15 or len(train) < dev_count:
            raise ValueError(f"Expected 15 test pairs and at least {dev_count} training pairs, "
                             f"found {len(test)} and {len(train)}")
        dev = sorted(random.Random(seed).sample(train, dev_count))
        splits = [("eval15", test, data_dir), ("our485", dev, data_dir / "dev")]
        writes = []
        for split, names, destination in splits:
            for side in ("low", "high"):
                folder = destination / side
                if folder.exists():
                    if not folder.is_dir():
                        raise ValueError(f"Expected a directory: {folder}")
                    extra = [p.name for p in folder.iterdir()
                             if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES and p.name not in names]
                    if extra:
                        raise ValueError(f"Unexpected images in {folder}: {extra[:3]}")
                for name in names:
                    target = folder / name
                    entry = groups[split][side][name]
                    if target.exists():
                        if not target.is_file() or target.read_bytes() != archive.read(entry):
                            raise ValueError(f"Existing file differs, preserve or move it first: {target}")
                    else:
                        writes.append((target, entry))
        for target, entry in writes:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest = {"source": SOURCE_PAGE, "archive_sha256": file_sha256(archive_path),
                    "test_pairs": len(test), "training_pairs": len(train), "dev_files": dev, "seed": seed}
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return len(test), len(dev)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("build/downloads/LOLdataset.zip"))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--dev-count", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--manifest", type=Path, default=Path("build/lol_split.json"))
    args = parser.parse_args(argv)
    try:
        obtain_archive(args.archive)
        test, dev = prepare_pairs(args.archive, args.data_dir, args.dev_count, args.seed, args.manifest)
        print(f"Prepared {test} test pairs and {dev} development pairs in {args.data_dir}")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        print(f"LOL preparation failed: {error}", file=sys.stderr)
        print(f"Original download: {SOURCE_PAGE}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
