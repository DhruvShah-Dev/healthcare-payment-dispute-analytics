"""Independently reconcile an acquisition log with raw files and inventory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .acquire import DEFAULT_INVENTORY, inspect_file, sha256_file, validate_inventory


def verify(inventory_path: Path, manifest_path: Path) -> tuple[int, int]:
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    sources = validate_inventory(inventory)
    expected = {source["source_id"]: source for source in sources}
    records = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    latest = {}
    for record in records:
        if record["source_id"] not in expected:
            raise ValueError(f"Manifest contains unlisted source: {record['source_id']}")
        latest[record["source_id"]] = record
    if set(latest) != set(expected):
        raise ValueError(f"Inventory/manifest mismatch; missing={sorted(set(expected) - set(latest))}")
    total_bytes = 0
    for identifier, record in latest.items():
        if record["download_status"] not in {"verified", "already_present"}:
            raise ValueError(f"Unverified source: {identifier}: {record['download_status']}")
        path = Path(record["local_relative_path"])
        if not path.is_file():
            raise ValueError(f"Missing raw file: {path}")
        size = path.stat().st_size
        if size != record["byte_size"]:
            raise ValueError(f"Byte-size mismatch: {path}")
        if sha256_file(path) != record["sha256"]:
            raise ValueError(f"SHA-256 mismatch: {path}")
        members = inspect_file(path, expected[identifier]["expected_media_type"])
        if members != record["archive_members"]:
            raise ValueError(f"Archive-member mismatch: {path}")
        total_bytes += size
    return len(latest), total_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    count, total_bytes = verify(args.inventory, args.manifest)
    print(f"PASS: {count} sources reconciled; {total_bytes} raw bytes verified by size, SHA-256, signature, and archive members")


if __name__ == "__main__":
    main()
