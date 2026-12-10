"""Downloader safety checks using local fixtures, never analytical records."""

from __future__ import annotations

import io
import tempfile
import unittest
import zipfile
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from src.acquire import fetch_one, inspect_file, validate_inventory


def source() -> dict:
    return {
        "source_id": "cms-test-fixture",
        "direct_url": "https://www.cms.gov/files/document/example.pdf",
        "expected_media_type": "application/pdf",
        "category": "puf_general_information",
    }


class FakeResponse(io.BytesIO):
    def __init__(self, content: bytes, media_type: str) -> None:
        super().__init__(content)
        self.headers = Message()
        self.headers.add_header("Content-Type", media_type)


class InterruptedResponse(FakeResponse):
    def __init__(self) -> None:
        super().__init__(b"%PDF-partial", "application/pdf")
        self.calls = 0

    def read(self, size: int = -1) -> bytes:
        self.calls += 1
        if self.calls > 1:
            raise OSError("interrupted stream")
        return super().read(size)


class AcquisitionTests(unittest.TestCase):
    def test_html_error_is_rejected_as_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "error.pdf"
            path.write_bytes(b"<!doctype html><html><body>error</body></html>")
            with self.assertRaisesRegex(ValueError, "HTML error"):
                inspect_file(path, "application/pdf")

    def test_corrupt_zip_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.zip"
            path.write_bytes(b"PK\x03\x04broken")
            with self.assertRaises(zipfile.BadZipFile):
                inspect_file(path, "application/zip")

    def test_existing_raw_bytes_are_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw"
            with patch("src.acquire.urlopen", side_effect=[FakeResponse(b"%PDF-first", "application/pdf"), FakeResponse(b"%PDF-first", "application/pdf"), FakeResponse(b"%PDF-second", "application/pdf")]):
                first = fetch_one(source(), raw)
                again = fetch_one(source(), raw)
                revised = fetch_one(source(), raw)
            self.assertEqual(first["download_status"], "verified")
            self.assertEqual(again["download_status"], "already_present")
            self.assertEqual(revised["download_status"], "verified")
            self.assertNotEqual(first["local_relative_path"], revised["local_relative_path"])
            self.assertEqual(len(list((raw / source()["source_id"]).glob("*.pdf"))), 2)

    def test_disguised_html_download_records_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with patch("src.acquire.urlopen", return_value=FakeResponse(b"<html>error</html>", "text/html")):
                record = fetch_one(source(), Path(directory) / "raw")
            self.assertEqual(record["download_status"], "failed")
            self.assertIsNone(record["local_relative_path"])

    def test_http_404_records_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            error = HTTPError(source()["direct_url"], 404, "Not Found", None, None)
            with patch("src.acquire.urlopen", side_effect=error):
                record = fetch_one(source(), Path(directory) / "raw")
            self.assertEqual(record["download_status"], "failed")
            self.assertIn("404", record["notes"])

    def test_interrupted_stream_removes_partial_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw"
            with patch("src.acquire.urlopen", return_value=InterruptedResponse()):
                record = fetch_one(source(), raw)
            self.assertEqual(record["download_status"], "failed")
            self.assertEqual(list(raw.rglob("*.part")), [])

    def test_inventory_rejects_duplicate_ids(self) -> None:
        inventory = {"sources": [source(), source()]}
        with self.assertRaisesRegex(ValueError, "Duplicate source ID"):
            validate_inventory(inventory)


if __name__ == "__main__":
    unittest.main()
