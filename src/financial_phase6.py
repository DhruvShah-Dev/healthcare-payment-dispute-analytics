"""Build versioned Phase 6 QPA/offers descriptive exports from the accepted model."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

SQL_ROOT = Path("sql/phase6")
QUERIES = ("eligibility", "diagnostics", "markers", "coverage", "distributions", "sensitivity")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(model_path: Path, output_root: Path, manifest_path: Path) -> dict:
    if output_root.exists() or manifest_path.exists():
        raise FileExistsError("Choose unused versioned output and manifest paths")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    if model["rules_version"] != "phase4-v2" or model["files"]["qpa_offers"]["rows"] != 8338286:
        raise ValueError("Unexpected Phase 4 model")
    qpa_path = Path(model["files"]["qpa_offers"]["path"])
    con = duckdb.connect()
    try:
        con.from_parquet(str(qpa_path)).create_view("qpa")
        # All queries must parse before any output is created.
        for name in QUERIES:
            con.execute("EXPLAIN " + (SQL_ROOT / f"{name}.sql").read_text(encoding="utf-8"))
        output_root.mkdir(parents=True)
        rows = {}
        sql_hashes = {}
        output_hashes = {}
        for name in QUERIES:
            sql_path = SQL_ROOT / f"{name}.sql"
            sql_hashes[name] = sha256(sql_path)
            cursor = con.execute(sql_path.read_text(encoding="utf-8"))
            columns = [item[0] for item in cursor.description]
            records = cursor.fetchall()
            target = output_root / f"{name}.csv"
            with target.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(records)
            rows[name] = len(records)
            output_hashes[target.name] = sha256(target)
        manifest = {
            "built_utc": datetime.now(timezone.utc).isoformat(),
            "rules_version": "phase6-v1",
            "model_manifest": model_path.as_posix(),
            "model_manifest_sha256": sha256(model_path),
            "qpa_model_path": qpa_path.as_posix(),
            "qpa_model_sha256": sha256(qpa_path),
            "output_root": output_root.as_posix(),
            "sql_sha256": sql_hashes,
            "output_sha256": output_hashes,
            "rows": rows,
            "grain": "one independent QPA/offers source row; no service-detail join",
            "primary_population": "published Single line items, 2023 Q3 through 2025 Q4",
            "measures": ["absolute provider-minus-plan offer gap, USD",
                         "prevailing offer divided by positive QPA, unitless"],
            "release_status": "descriptive only; no additive dollars or final KPI",
        }
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        return manifest
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-manifest", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.model_manifest, args.output_root, args.manifest), indent=2))


if __name__ == "__main__":
    main()
