"""Build Phase 8 publisher throughput and duration feasibility audits."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow as pa

from .eda_phase5 import mapping_rows


SQL_ROOT = Path("sql/phase8")
SQL_FILES = ("operations_period", "duration_parent_audit", "duration_audit")
EXPORTS = ("operations_period", "duration_audit")
MEASURES = {"Total Federal IDR disputes initiated", "Total Closed Disputes",
            "Payment Determination Reached"}
SCOPES = {"emergency_nonemergency", "air_ambulance", "total"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_csv(path: Path, cursor: duckdb.DuckDBPyConnection) -> int:
    columns = [item[0] for item in cursor.description]
    data = cursor.fetchall()
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(data)
    return len(data)


def build(model_path: Path, output_root: Path, manifest_path: Path) -> dict:
    if output_root.exists() or manifest_path.exists():
        raise FileExistsError("Choose new versioned output paths")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    if model["rules_version"] != "phase4-v2":
        raise ValueError("Unexpected model version")
    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    mapping = mapping_rows(stage)
    sql_hashes = {name: digest(SQL_ROOT / f"{name}.sql") for name in SQL_FILES}
    con = duckdb.connect()
    try:
        con.register("category_map", pa.Table.from_pylist(mapping))
        for name, alias in (("determination_line", "ml"),
                            ("determination_parent", "parents"),
                            ("period_summary", "period_summary")):
            con.from_parquet(model["files"][name]["path"]).create_view(alias)
        summary = con.execute("SELECT count(*), count(DISTINCT (period, measure, scope)) "
                              "FROM period_summary").fetchone()
        labels = {row[0] for row in con.execute("SELECT DISTINCT measure FROM period_summary").fetchall()}
        scopes = {row[0] for row in con.execute("SELECT DISTINCT scope FROM period_summary").fetchall()}
        if summary != (108, 108) or labels != MEASURES or scopes != SCOPES:
            raise ValueError("Unexpected publisher period population")
        con.execute("CREATE TEMP VIEW detail AS SELECT l.*, m.category FROM ml l "
                    "JOIN category_map m USING (period, tab, source_id)")
        con.execute((SQL_ROOT / "duration_parent_audit.sql").read_text(encoding="utf-8"))
        parent_rows, line_rows, unmatched = con.execute(
            "SELECT count(*), sum(line_count), count(*) FILTER (WHERE NOT parent_found) "
            "FROM duration_parent_audit").fetchone()
        if (parent_rows != model["files"]["determination_parent"]["rows"] or
                line_rows != model["files"]["determination_line"]["rows"] or unmatched):
            raise ValueError("Duration audit does not account for accepted parents and lines")
        output_root.mkdir(parents=True)
        counts = {}
        for name in EXPORTS:
            query = (SQL_ROOT / f"{name}.sql").read_text(encoding="utf-8")
            counts[name] = export_csv(output_root / f"{name}.csv", con.execute(query))
        if counts != {"operations_period": 36, "duration_audit": 24}:
            raise ValueError(f"Unexpected Phase 8 output coverage: {counts}")
        manifest = {
            "rules_version": "phase8-v1",
            "built_utc": datetime.now(timezone.utc).isoformat(),
            "model_manifest": model_path.as_posix(),
            "model_manifest_sha256": digest(model_path),
            "inputs": {name: {"path": model["files"][name]["path"],
                              "sha256": digest(Path(model["files"][name]["path"]))}
                       for name in ("determination_line", "determination_parent", "period_summary")},
            "output_root": output_root.as_posix(),
            "sql_sha256": sql_hashes,
            "output_sha256": {name: digest(output_root / f"{name}.csv") for name in EXPORTS},
            "rows": counts,
            "population_note": "Publisher quarter/scope counts; total overlaps categories. Duration audit uses period/category dispute parents.",
            "interpretation": "Closure-to-initiation is period throughput, not a cohort resolution probability. Duration is a feasibility audit, not a KPI.",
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
