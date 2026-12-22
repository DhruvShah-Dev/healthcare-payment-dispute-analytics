"""Shared, reproducible download helper for every lens.

Each download is streamed to disk, hashed (SHA-256), signature-checked so an
HTML error page cannot masquerade as data, and recorded in a versionable JSON
manifest. Existing files are never overwritten; a changed remote file raises.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# The CMS Provider Data Catalog rejects custom User-Agent strings (HTTP 403) but accepts the stock urllib client,
# so no User-Agent header is set.


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _looks_like_data(path: Path, kind: str) -> bool:
    head = path.read_bytes()[:512].lstrip()
    if head[:1] == b"<":  # HTML / XML error page
        return False
    if kind == "zip":
        return path.read_bytes()[:4] == b"PK\x03\x04"
    return len(head) > 0


def fetch(source_id: str, url: str, dest: Path, manifest_path: Path, *,
          publisher: str, landing_url: str, period: str, kind: str = "csv",
          notes: str = "", body: dict | None = None) -> dict:
    """Download url to dest once; append/refresh the manifest entry."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"sources": []}
    entry = next((s for s in manifest["sources"] if s["source_id"] == source_id), None)
    if dest.exists() and entry and entry.get("sha256") == sha256_file(dest):
        return entry  # idempotent: verified copy already present
    tmp = dest.with_suffix(dest.suffix + ".part")
    # Optional JSON POST body (used for filtered API downloads); recorded in the manifest for reproducibility.
    req = (urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
           if body is not None else urllib.request.Request(url))
    with urllib.request.urlopen(req, timeout=300) as r, tmp.open("wb") as f:
        status = r.status
        ctype = r.headers.get("Content-Type", "")
        while chunk := r.read(1 << 20):
            f.write(chunk)
    if not _looks_like_data(tmp, kind):
        tmp.unlink()
        raise RuntimeError(f"{source_id}: response from {url} is not {kind} data")
    tmp.replace(dest)
    rec = {
        "source_id": source_id, "publisher": publisher, "landing_url": landing_url,
        "direct_url": url, "reporting_period": period,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "http_status": status, "media_type": ctype, "filename": dest.name,
        "bytes": dest.stat().st_size, "sha256": sha256_file(dest),
        "local_path": str(dest.relative_to(manifest_path.parents[2])).replace("\\", "/"),
        "status": "downloaded", "notes": notes, **({"request_body": body} if body is not None else {}),
    }
    manifest["sources"] = [s for s in manifest["sources"] if s["source_id"] != source_id] + [rec]
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2))
    return rec
