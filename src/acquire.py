"""Validate an official CMS inventory and, when authorized, preserve source bytes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

DEFAULT_INVENTORY = Path("data/manifests/source_inventory.json")
DEFAULT_MANIFEST = Path("data/manifests/acquisition_log.jsonl")
DEFAULT_RAW = Path("data/raw")
EXTENSIONS = {
    "application/zip": ".zip",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/pdf": ".pdf",
    "text/html": ".html",
}


def validate_inventory(inventory: dict) -> list[dict]:
    sources = inventory.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("Inventory must have a nonempty sources list")
    ids = set()
    pairs: dict[tuple[str, str], int] = {}
    for source in sources:
        identifier = source.get("source_id")
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9-]+", identifier):
            raise ValueError(f"Invalid source ID: {identifier!r}")
        if identifier in ids:
            raise ValueError(f"Duplicate source ID: {identifier}")
        ids.add(identifier)
        url = source.get("direct_url", "")
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in {"cms.gov", "www.cms.gov", "downloads.cms.gov"}:
            raise ValueError(f"Source {identifier} is not an approved CMS HTTPS URL: {url}")
        media = source.get("expected_media_type")
        if media not in EXTENSIONS:
            raise ValueError(f"Unknown expected media type for {identifier}: {media}")
        if source.get("category") in {"puf", "supplemental_tables"}:
            period = source.get("reporting_period")
            if not re.fullmatch(r"20(?:23|24|25) Q[1-4]", str(period)):
                raise ValueError(f"Invalid core period for {identifier}: {period}")
            key = (source["category"], period)
            pairs[key] = pairs.get(key, 0) + 1
    expected = {(category, f"{year} Q{quarter}") for category in ("puf", "supplemental_tables") for year in range(2023, 2026) for quarter in range(1, 5)}
    missing = expected - pairs.keys()
    if missing:
        raise ValueError(f"Missing core sources: {sorted(missing)}")
    # Multiple listings for one quarter are retained as distinct revisions.
    return sources


def inspect_file(path: Path, expected_media_type: str) -> list[str]:
    with path.open("rb") as file:
        head = file.read(512)
    lowered = head.lstrip().lower()
    if expected_media_type != "text/html" and (lowered.startswith(b"<!doctype html") or lowered.startswith(b"<html")):
        raise ValueError("HTML error response masquerades as a source file")
    if expected_media_type in {"application/zip", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}:
        if not head.startswith(b"PK"):
            raise ValueError("Expected ZIP signature")
        with zipfile.ZipFile(path) as archive:
            members = archive.namelist()
            if not members:
                raise ValueError("Empty ZIP archive")
            bad = archive.testzip()
            if bad:
                raise ValueError(f"Corrupt ZIP member: {bad}")
            if expected_media_type.endswith("spreadsheetml.sheet") and "[Content_Types].xml" not in members:
                raise ValueError("XLSX archive lacks [Content_Types].xml")
            return members
    if expected_media_type == "application/pdf" and not head.startswith(b"%PDF-"):
        raise ValueError("Expected PDF signature")
    if expected_media_type == "text/html" and not (b"<html" in lowered or b"<!doctype html" in lowered):
        raise ValueError("Expected HTML document")
    return []


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def original_filename(source: dict, headers) -> str | None:
    disposition = headers.get("Content-Disposition", "")
    match = re.search(r"filename\*?=(?:UTF-8''|\")?([^\";]+)", disposition, re.IGNORECASE)
    if match:
        return Path(unquote(match.group(1).strip().strip('"'))).name
    name = Path(unquote(urlparse(source["direct_url"]).path)).name
    return name if Path(name).suffix.lower() in EXTENSIONS.values() else None


def base_record(source: dict) -> dict:
    return {
        "source_id": source["source_id"],
        "publisher": source.get("publisher"),
        "landing_url": source.get("landing_url"),
        "direct_url": source["direct_url"],
        "publication_revision_date": source.get("publication_revision_date"),
        "as_of_date": source.get("as_of_date"),
        "retrieval_utc": None,
        "reporting_period": source.get("reporting_period"),
        "date_basis": source.get("date_basis"),
        "original_filename": None,
        "media_type": None,
        "byte_size": None,
        "sha256": None,
        "archive_members": [],
        "documentation_version": source.get("documentation_version"),
        "access_terms": source.get("access_terms"),
        "terms_url": source.get("terms_url"),
        "local_relative_path": None,
        "download_status": "pending",
        "notes": None,
    }


def append_manifest(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        file.flush()
        os.fsync(file.fileno())


def fetch_one(source: dict, raw_root: Path) -> dict:
    record = base_record(source)
    raw_root.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        for attempt in range(3):
            try:
                request = Request(source["direct_url"], headers={"User-Agent": "healthcare-idr-source-acquisition/1.0"})
                with urlopen(request, timeout=120) as response:
                    record["retrieval_utc"] = datetime.now(timezone.utc).isoformat()
                    record["media_type"] = response.headers.get_content_type()
                    record["original_filename"] = original_filename(source, response.headers)
                    with tempfile.NamedTemporaryFile(dir=raw_root, prefix=".download-", suffix=".part", delete=False) as output:
                        temporary = Path(output.name)
                        while chunk := response.read(1024 * 1024):
                            output.write(chunk)
                break
            except (HTTPError, URLError, TimeoutError) as error:
                if attempt == 2 or isinstance(error, HTTPError) and error.code not in {429, 500, 502, 503, 504}:
                    raise
                time.sleep(2 ** attempt)
        assert temporary is not None
        record["archive_members"] = inspect_file(temporary, source["expected_media_type"])
        record["byte_size"] = temporary.stat().st_size
        record["sha256"] = sha256_file(temporary)
        filename = record["original_filename"] or "source" + EXTENSIONS[source["expected_media_type"]]
        destination = raw_root / source["source_id"] / f"{record['sha256'][:16]}-{filename}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if sha256_file(destination) != record["sha256"]:
                raise ValueError(f"Existing destination has different bytes: {destination}")
            record["download_status"] = "already_present"
        else:
            # Hard-link creation fails if the destination appeared concurrently; it never overwrites raw bytes.
            os.link(temporary, destination)
            record["download_status"] = "verified"
        record["local_relative_path"] = destination.as_posix()
    except Exception as error:
        record["download_status"] = "failed"
        record["notes"] = f"{type(error).__name__}: {error}"
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--raw-root", type=Path, default=DEFAULT_RAW)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--dry-run", action="store_true")
    action.add_argument("--fetch", action="store_true", help="Download listed files; requires owner authorization")
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    sources = validate_inventory(inventory)
    if args.dry_run:
        print(f"PASS: {len(sources)} listed sources; 12 PUF and 12 supplemental-table quarters present. No downloads.")
        return
    failures = 0
    for source in sources:
        record = fetch_one(source, args.raw_root)
        append_manifest(args.manifest, record)
        print(f"{record['download_status']}: {source['source_id']} {source['label']}")
        failures += record["download_status"] == "failed"
    if failures:
        raise SystemExit(f"Acquisition incomplete: {failures} source(s) failed; see {args.manifest}")


if __name__ == "__main__":
    main()
