"""Build Phase 7 dispute-outcome period-observation aggregates."""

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


SQL_ROOT = Path("sql/phase7")
EXPORTS = ("source_labels", "population", "outcome_ledger", "rates", "default_rates")
SQL_FILES = ("parent_audit", *EXPORTS)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, cursor: duckdb.DuckDBPyConnection) -> int:
    columns = [item[0] for item in cursor.description]
    rows = cursor.fetchall()
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)
    return len(rows)


def build(model_path: Path, output_root: Path, manifest_path: Path) -> dict:
    if output_root.exists() or manifest_path.exists():
        raise FileExistsError("Choose new versioned output paths")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    if model["rules_version"] != "phase4-v2":
        raise ValueError("Unexpected model version")
    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    mapping = mapping_rows(stage)
    sql_hashes = {name: digest(SQL_ROOT / f"{name}.sql") for name in SQL_FILES}
    output_root.mkdir(parents=True)
    con = duckdb.connect()
    try:
        con.register("category_map", pa.Table.from_pylist(mapping))
        for name, alias in (("determination_line", "ml"),
                            ("determination_parent", "parents"),
                            ("period_summary", "period_summary")):
            con.from_parquet(model["files"][name]["path"]).create_view(alias)
        con.execute("CREATE VIEW detail AS SELECT l.*, m.category FROM ml l JOIN category_map m USING (period, tab, source_id)")
        con.execute((SQL_ROOT / "parent_audit.sql").read_text(encoding="utf-8"))
        parent_rows, unique_keys, line_rows = con.execute(
            "SELECT count(*), count(DISTINCT (period, tab, dispute_number)), sum(line_count) "
            "FROM parent_audit").fetchone()
        if (parent_rows != model["files"]["determination_parent"]["rows"] or
                unique_keys != parent_rows or
                line_rows != model["files"]["determination_line"]["rows"]):
            raise ValueError("Phase 7 parent grain or line accounting differs from accepted model")
        counts = {}
        for name in EXPORTS:
            query = (SQL_ROOT / f"{name}.sql").read_text(encoding="utf-8")
            counts[name] = write_csv(output_root / f"{name}.csv", con.execute(query))
            if name == "outcome_ledger":
                con.execute("CREATE TEMP VIEW outcome_ledger AS " + query)
        manifest = {
            "rules_version": "phase7-v1",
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
            "grain": "One period/category/dispute parent observation; repeated cross-quarter IDs retained",
            "denominator": "Recognized payer or provider parent outcomes; split/other/conflict excluded and shown",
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
