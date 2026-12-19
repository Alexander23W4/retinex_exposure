import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from src import download_tm_died as downloader


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.data = b"test image content"
        self.item = {
            "name": "sample.jpg",
            "size": len(self.data),
            "sha256": hashlib.sha256(self.data).hexdigest(),
        }
        self.dest = self.root / self.item["name"]

    def test_manifest_validation(self):
        path = self.root / "manifest.json"
        path.write_text(json.dumps({"files": [self.item]}), encoding="utf-8")
        self.assertEqual(downloader.load_manifest(path), [self.item])
        for name in ("../sample.jpg", "sample.png", "sample.jpg/other.jpg"):
            path.write_text(json.dumps({"files": [{**self.item, "name": name}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                downloader.load_manifest(path)
        path.write_text(json.dumps({"files": [self.item, self.item]}), encoding="utf-8")
        with self.assertRaises(ValueError):
            downloader.load_manifest(path)

    def test_download_and_skip_verified_file(self):
        with patch.object(downloader, "urlopen", return_value=io.BytesIO(self.data)) as request:
            self.assertTrue(downloader.download_file("https://example.org/file", self.dest, self.item))
            self.assertFalse(downloader.download_file("https://example.org/file", self.dest, self.item))
            self.assertEqual(request.call_count, 1)
        self.assertEqual(self.dest.read_bytes(), self.data)

    def test_reject_corrupt_download_without_leaving_partial_file(self):
        with patch.object(downloader, "urlopen", return_value=io.BytesIO(b"x" * len(self.data))):
            with self.assertRaises(ValueError):
                downloader.download_file("https://example.org/file", self.dest, self.item)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_modified_file_is_preserved(self):
        self.dest.write_bytes(b"local changes")
        with patch.object(downloader, "urlopen") as request:
            with self.assertRaises(ValueError):
                downloader.download_file("https://example.org/file", self.dest, self.item)
            request.assert_not_called()
        self.assertEqual(self.dest.read_bytes(), b"local changes")

    def test_retries_transient_network_error(self):
        with patch.object(downloader, "urlopen", side_effect=[URLError("temporary"), io.BytesIO(self.data)]):
            with patch.object(downloader.time, "sleep"):
                self.assertTrue(downloader.download_file("https://example.org/file", self.dest, self.item))

    def test_missing_file_fails_without_retry(self):
        error = HTTPError("https://example.org/file", 404, "Not found", None, None)
        with patch.object(downloader, "urlopen", side_effect=error) as request:
            with self.assertRaises(RuntimeError):
                downloader.download_file("https://example.org/file", self.dest, self.item)
            self.assertEqual(request.call_count, 1)
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
