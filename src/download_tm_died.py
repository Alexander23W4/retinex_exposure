"""Download the curated TM-DIED testbench from a public Hugging Face dataset."""

import argparse
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/testbench/tm_died_manifest.json"
DEFAULT_OUTPUT = ROOT / "data/testbench/tm_died"
CHUNK_SIZE = 1024 * 1024


def load_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, list) or not files:
        raise ValueError("Manifest must contain a nonempty files list")
    names = set()
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("Invalid file entry in manifest")
        name, sha, size = item.get("name"), item.get("sha256"), item.get("size")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*[.]jpe?g", name, re.I):
            raise ValueError("Invalid JPEG filename in manifest")
        if name.casefold() in names:
            raise ValueError(f"Duplicate filename: {name}")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError(f"Invalid SHA-256 for {name}")
        if type(size) is not int or size <= 0:
            raise ValueError(f"Invalid size for {name}")
        names.add(name.casefold())
    return files


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url, destination, item):
    if destination.exists():
        if destination.is_file() and destination.stat().st_size == item["size"] and file_hash(destination) == item["sha256"]:
            return False
        raise ValueError(f"Existing file differs, move it aside before downloading: {destination}")

    for attempt in range(3):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".tm-died-", suffix=".part", delete=False) as f:
                temporary = Path(f.name)
                h = hashlib.sha256()
                size = 0
                request = Request(url, headers={"User-Agent": "retinex-tm-died-downloader/1"})
                with urlopen(request, timeout=60) as response:
                    for chunk in iter(lambda: response.read(CHUNK_SIZE), b""):
                        size += len(chunk)
                        if size > item["size"]:
                            raise ValueError(f"Downloaded file is too large: {item['name']}")
                        h.update(chunk)
                        f.write(chunk)
            if size != item["size"] or h.hexdigest() != item["sha256"]:
                raise ValueError(f"Size or SHA-256 mismatch: {item['name']}")
            if destination.exists():
                raise ValueError(f"Destination appeared during download: {destination}")
            temporary.replace(destination)
            return True
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"HTTP {exc.code} downloading {item['name']}") from exc
        except (URLError, TimeoutError, ConnectionError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Network error downloading {item['name']}: {exc}") from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        time.sleep(2 ** attempt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Public dataset ID, such as user/tm-died-testbench")
    parser.add_argument("--revision", default="main", help="Dataset branch, tag, or commit hash")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", args.repo):
        parser.error("set TM_DIED_REPO to your public Hugging Face dataset ID, e.g. user/tm-died-testbench")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.revision):
        parser.error("invalid revision")
    try:
        files = load_manifest(args.manifest)
        args.output.mkdir(parents=True, exist_ok=True)
        for item in files:
            url = (
                f"https://huggingface.co/datasets/{args.repo}/resolve/"
                f"{quote(args.revision, safe='')}/images/{quote(item['name'], safe='')}?download=true"
            )
            downloaded = download_file(url, args.output / item["name"], item)
            print(f"{'Downloaded' if downloaded else 'Verified'} {item['name']}")
        print(f"TM-DIED testbench ready: {len(files)} files in {args.output}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
