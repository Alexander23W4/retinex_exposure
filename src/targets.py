"""Resolve image directories and explicit image selections for project commands."""

from pathlib import Path

from .prepare_lol import paired_files, select_pairs

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def image_sources(default_dir, target=None):
    default_dir = Path(default_dir)
    if target is None:
        folder = default_dir
    else:
        parts = [part.strip() for part in target.split(",")]
        if not all(parts):
            raise ValueError("Image selection contains an empty path")
        if len(parts) == 1 and Path(parts[0]).is_dir():
            folder = Path(parts[0])
            if (folder / "low").is_dir():
                folder = folder / "low"
        else:
            sources = []
            for part in parts:
                path = Path(part)
                if not path.is_absolute() and path.parent == Path(".") and not path.is_file():
                    path = default_dir / path
                if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
                    raise ValueError(f"Image not found or unsupported: {path}")
                sources.append(path)
            if len({path.resolve() for path in sources}) != len(sources):
                raise ValueError("Image selection contains duplicates")
            if len({path.name.casefold() for path in sources}) != len(sources):
                raise ValueError("Selected image filenames must be unique")
            return sorted(sources, key=lambda path: str(path).casefold())
    if not folder.is_dir():
        raise ValueError(f"Input directory does not exist: {folder}")
    sources = sorted((path for path in folder.iterdir()
                      if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES),
                     key=lambda path: path.name.casefold())
    if not sources:
        raise ValueError(f"No supported images in {folder}")
    return sources


def selected_pairs(low_dir, high_dir, manifest, split, target=None):
    low_dir, high_dir = Path(low_dir), Path(high_dir)
    if target is None:
        return select_pairs(paired_files(low_dir, high_dir), manifest, split)

    sources = image_sources(low_dir, target)
    parent = sources[0].parent.resolve()
    if any(path.parent.resolve() != parent for path in sources):
        raise ValueError("Selected paired images must share one low directory")
    if parent == low_dir.resolve():
        high = high_dir
    elif parent.name == "low":
        high = parent.parent / "high"
    else:
        raise ValueError("Paired targets need a low directory with a sibling high directory")

    if split == "all" and manifest is None:
        pairs = [(path, high / path.name) for path in sources]
        missing = [str(reference) for _, reference in pairs if not reference.is_file()]
        if missing:
            raise ValueError(f"Missing reference images: {missing[:3]}")
        return pairs
    pairs = paired_files(parent, high)
    if split != "all" and manifest is None:
        manifest = parent.parent / "manifest.json"
    pairs = select_pairs(pairs, manifest, split)
    names = {path.name for path in sources}
    selected = [(low, high_path) for low, high_path in pairs if low.name in names]
    if len(selected) != len(names):
        raise ValueError("Some selected images are outside the requested split")
    return selected
