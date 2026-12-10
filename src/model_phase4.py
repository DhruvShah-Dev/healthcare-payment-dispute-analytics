"""Build separate, lineage-preserving Phase 4 DuckDB/Parquet populations."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow.parquet as pq


GROUPS = {"emergency_nonemergency", "air_ambulance", "qpa_and_offers"}
MODEL_NAMES = ("determination_line", "determination_parent", "qpa_offers", "period_summary")
SQL_ROOT = Path(__file__).resolve().parent.parent / "sql" / "phase4"


def select_inputs(stage: dict) -> dict[str, list[str]]:
    """Reject partial or duplicate PUF coverage before constructing any model."""
    selected: dict[str, list[str]] = {group: [] for group in GROUPS}
    seen: set[tuple[str, str]] = set()
    for entry in stage["files"]:
        group = entry["group"]
        if group not in GROUPS:
            continue
        key = (entry["period"], group)
        if key in seen or entry["input_rows"] != entry["staged_rows"] + entry["quarantined_rows"]:
            raise ValueError(f"Duplicate or unaccounted staged group: {key}")
        seen.add(key)
        selected[group].append(entry["path"])
    expected = {(f"{year} Q{quarter}", group) for year in range(2023, 2026)
                for quarter in range(1, 5) for group in GROUPS}
    if seen != expected:
        raise ValueError(f"Staged PUF coverage differs from 12 quarters: {expected ^ seen}")
    for paths in selected.values():
        for path in paths:
            if not Path(path).is_file():
                raise FileNotFoundError(path)
    for name in ("period_counts_path", "identifier_reuse_path"):
        if not Path(stage[name]).is_file():
            raise FileNotFoundError(stage[name])
    return selected


def quoted_path(path: Path) -> str:
    return "'" + path.as_posix().replace("'", "''") + "'"


def write_model(con: duckdb.DuckDBPyConnection, sql: str, path: Path) -> int:
    if path.exists() or path.with_suffix(".parquet.part").exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".parquet.part")
    try:
        con.execute(f"COPY ({sql}) TO {quoted_path(part)} (FORMAT PARQUET, COMPRESSION ZSTD)")
        rows = pq.ParquetFile(part).metadata.num_rows
        os.replace(part, path)
        return rows
    except Exception:
        part.unlink(missing_ok=True)
        raise


def build(stage: dict, output_root: Path, manifest_path: Path, stage_manifest: Path) -> dict:
    inputs = select_inputs(stage)
    if output_root.exists() or manifest_path.exists():
        raise FileExistsError("Choose a new versioned Phase 4 output root and manifest")
    detail = inputs["emergency_nonemergency"] + inputs["air_ambulance"]
    con = duckdb.connect()
    try:
        con.from_parquet(detail).create_view("stage_detail")
        con.from_parquet(inputs["qpa_and_offers"]).create_view("stage_qpa")
        con.from_parquet(stage["identifier_reuse_path"]).create_view("stage_reuse")
        con.from_parquet(stage["period_counts_path"]).create_view("stage_period")
        sql = {name: (SQL_ROOT / f"{name}.sql").read_text(encoding="utf-8")
               for name in MODEL_NAMES}
        files = {}
        for name in MODEL_NAMES:
            path = output_root / f"{name}.parquet"
            files[name] = {"path": path.as_posix(), "rows": write_model(con, sql[name], path),
                           "sql_path": f"sql/phase4/{name}.sql",
                           "sql_sha256": hashlib.sha256(sql[name].encode("utf-8")).hexdigest()}
    finally:
        con.close()
    payload = {"built_utc": datetime.now(timezone.utc).isoformat(),
               "rules_version": "phase4-v2", "stage_manifest": stage_manifest.as_posix(),
               "root": output_root.as_posix(), "files": files,
               "population_note": "QPA/offers has no public business join to service detail; total summary scope overlaps category scopes."}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    draft = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    try:
        draft.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(draft, manifest_path)
    except Exception:
        draft.unlink(missing_ok=True)
        raise
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-manifest", type=Path,
                        default=Path("data/manifests/staging_2026-12-09_v2.json"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    stage = json.loads(args.stage_manifest.read_text(encoding="utf-8"))
    result = build(stage, args.root, args.output, args.stage_manifest)
    print("BUILT: " + json.dumps({k: v["rows"] for k, v in result["files"].items()}, sort_keys=True))


if __name__ == "__main__":
    main()
