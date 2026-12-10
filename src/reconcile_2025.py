"""Recheck 2025 CSV/XLSX duplicate representations, including split Excel tabs."""

from __future__ import annotations

import argparse
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .profile_sources import compare_2025


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/acquisition_log_2026-12-09.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/reconciliation_2026-12-09.json"))
    parser.add_argument("--work-root", type=Path, default=Path("data/tmp"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    records = {r["source_id"]: r for r in (json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip())}
    checks = []
    args.work_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.work_root, prefix="reconcile-") as directory:
        for source in profile["sources"]:
            if source["category"] != "puf" or not source["period"].startswith("2025"):
                continue
            record = records[source["source_id"]]
            with zipfile.ZipFile(record["local_relative_path"]) as archive:
                xlsx = [m for m in archive.namelist() if m.lower().endswith(".xlsx")]
                if len(xlsx) != 1:
                    raise ValueError(f"Expected one XLSX member in {source['source_id']}: {xlsx}")
                result = compare_2025(archive, xlsx[0], source["tabs"], Path(directory))
                checks.append({"source_id": source["source_id"], "period": source["period"],
                               "raw_sha256": source["raw_sha256"], "checks": result})
                print(f"{source['period']}: {[item['status'] for item in result]}", flush=True)
    payload = {"checked_utc": datetime.now(timezone.utc).isoformat(),
               "profile": args.profile.as_posix(), "sources": checks}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    target = args.output.with_suffix(args.output.suffix + ".tmp")
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    target.replace(args.output)
    print(f"Reconciled {len(checks)} 2025 ZIPs -> {args.output}")


if __name__ == "__main__":
    main()
