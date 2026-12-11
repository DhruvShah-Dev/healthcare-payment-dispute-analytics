"""Independently validate Phase 8 operations and duration audit exports."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from .operations_phase8 import EXPORTS, MEASURES, SCOPES, SQL_FILES, SQL_ROOT


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest["rules_version"] == "phase8-v1", "Unexpected rules version")
    model_path = Path(manifest["model_manifest"])
    require(digest(model_path) == manifest["model_manifest_sha256"], "Model manifest changed")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    require(set(manifest["inputs"]) == {"determination_line", "determination_parent", "period_summary"},
            "Input inventory")
    for name, item in manifest["inputs"].items():
        path = Path(item["path"])
        require(path.as_posix() == model["files"][name]["path"], f"Input path: {name}")
        require(digest(path) == item["sha256"], f"Input hash: {name}")
        require(pq.ParquetFile(path).metadata.num_rows == model["files"][name]["rows"],
                f"Input rows: {name}")
    require(set(manifest["sql_sha256"]) == set(SQL_FILES), "SQL inventory")
    for name in SQL_FILES:
        require(digest(SQL_ROOT / f"{name}.sql") == manifest["sql_sha256"][name],
                f"SQL hash: {name}")
    require(set(manifest["output_sha256"]) == set(EXPORTS), "Output inventory")
    root = Path(manifest["output_root"])
    tables = {}
    for name in EXPORTS:
        require(digest(root / f"{name}.csv") == manifest["output_sha256"][name],
                f"Output hash: {name}")
        tables[name] = csv_rows(root / f"{name}.csv")
        require(len(tables[name]) == manifest["rows"][name], f"Output rows: {name}")

    source = pq.read_table(model["files"]["period_summary"]["path"]).to_pylist()
    published = {(r["period"], r["scope"], r["measure"]): r for r in source}
    require(len(source) == len(published) == 108, "Publisher keys")
    periods = {r["period"] for r in source}
    require(len(periods) == 12 and {r["measure"] for r in source} == MEASURES and
            {r["scope"] for r in source} == SCOPES, "Publisher coverage")
    operations = {}
    fields = (("Total Federal IDR disputes initiated", "initiations", "initiation_source_id", "initiation_source_row"),
              ("Total Closed Disputes", "closures", "closure_source_id", "closure_source_row"),
              ("Payment Determination Reached", "payment_determinations", "determination_source_id", "determination_source_row"))
    for row in tables["operations_period"]:
        key = (row["period"], row["scope"])
        require(key not in operations and key[0] in periods and key[1] in SCOPES,
                f"Operations key: {key}")
        operations[key] = row
        for measure, value_field, source_field, row_field in fields:
            original = published[(*key, measure)]
            require(int(row[value_field]) == original["value"] and
                    row[source_field] == original["source_id"] and
                    int(row[row_field]) == original["source_row_number"],
                    f"Publisher value/lineage: {key} {measure}")
        initiated = int(row["initiations"])
        closed = int(row["closures"])
        ratio = row["closure_to_initiation_throughput"]
        require((ratio == "") if initiated == 0 else
                abs(float(ratio) - closed / initiated) < 1e-12,
                f"Throughput arithmetic: {key}")
    require(set(operations) == {(period, scope) for period in periods for scope in SCOPES},
            "Operations period/scope coverage")
    for period in periods:
        for _, value_field, _, _ in fields:
            require(int(operations[(period, "total")][value_field]) ==
                    sum(int(operations[(period, scope)][value_field]) for scope in
                        ("emergency_nonemergency", "air_ambulance")),
                    f"Overlapping publisher total: {period} {value_field}")

    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    profile = json.loads(Path(stage["profile"]).read_text(encoding="utf-8"))
    expected = {}
    mapping = {}
    for file in stage["files"]:
        if file["group"] in SCOPES - {"total"}:
            mapping[(file["period"], file["tab"], file["source_id"])] = file["group"]
    for item in profile["sources"]:
        for tab in item["tabs"]:
            if tab.get("family") in SCOPES - {"total"}:
                expected[(item["period"], tab["family"])] = (
                    tab["row_count"], tab["key_stats"]["distinct_disputes"])
    require(len(expected) == len(mapping) == 24, "Detail mapping/profile coverage")

    line_path = model["files"]["determination_line"]["path"]
    parent_path = model["files"]["determination_parent"]["path"]
    con = duckdb.connect()
    try:
        parent_total, unique_parents = con.execute(
            "SELECT count(*), count(DISTINCT (period, tab, dispute_number)) FROM read_parquet(?)",
            [parent_path]).fetchone()
        require(parent_total == unique_parents == model["files"]["determination_parent"]["rows"],
                "Parent keys")
        # Separate direct-source query; it does not read the build's audit view or exports.
        direct = con.execute("""
            WITH grouped AS (
              SELECT period, tab, source_id, dispute_number,
                count(*) AS lines, count(duration_business_days) AS numeric_lines,
                count(*) FILTER (WHERE duration_business_days IS NULL AND
                  nullif(trim(json_extract_string(raw_values_json, '$."Length of Time to Make Determination"')), '') IS NULL) AS blank_lines,
                count(*) FILTER (WHERE duration_business_days IS NULL AND
                  nullif(trim(json_extract_string(raw_values_json, '$."Length of Time to Make Determination"')), '') IS NOT NULL) AS marked_lines,
                count(DISTINCT duration_business_days) AS values_seen,
                count(DISTINCT duration_definition) AS definitions_seen,
                count(*) FILTER (WHERE duration_definition IS NULL OR duration_definition <>
                  CASE WHEN period LIKE '2025%' THEN '2025_definition' ELSE '2023_2024_definition' END) AS wrong_def_lines,
                count(*) FILTER (WHERE duration_business_days < 0) AS negative_lines,
                count(*) FILTER (WHERE duration_business_days <> trunc(duration_business_days)) AS fractional_lines
              FROM read_parquet(?) GROUP BY 1,2,3,4
            )
            SELECT period, tab, source_id, count(*) AS parents, sum(lines) AS lines,
              sum(numeric_lines) AS numeric_lines, sum(blank_lines) AS blank_lines,
              sum(marked_lines) AS marked_lines,
              count(*) FILTER (WHERE definitions_seen = 1 AND wrong_def_lines = 0 AND values_seen = 1 AND numeric_lines = lines) AS consistent,
              count(*) FILTER (WHERE definitions_seen = 1 AND wrong_def_lines = 0 AND values_seen <= 1 AND numeric_lines = 0 AND marked_lines = 0) AS all_blank,
              count(*) FILTER (WHERE definitions_seen = 1 AND wrong_def_lines = 0 AND values_seen <= 1 AND numeric_lines = 0 AND blank_lines = 0) AS all_marked,
              count(*) FILTER (WHERE definitions_seen = 1 AND wrong_def_lines = 0 AND values_seen <= 1 AND NOT
                ((numeric_lines = lines AND values_seen = 1) OR
                 (numeric_lines = 0 AND marked_lines = 0) OR
                 (numeric_lines = 0 AND blank_lines = 0))) AS mixed,
              count(*) FILTER (WHERE definitions_seen = 1 AND wrong_def_lines = 0 AND values_seen > 1) AS conflicting,
              count(*) FILTER (WHERE definitions_seen <> 1 OR wrong_def_lines > 0) AS definition_conflict,
              sum(wrong_def_lines) AS wrong_def_lines,
              sum(negative_lines) AS negative_lines, sum(fractional_lines) AS fractional_lines
            FROM grouped GROUP BY 1,2,3
        """, [line_path]).fetchall()
    finally:
        con.close()
    direct_by_key = {(period, mapping[(period, tab, source_id)]): values for
                     period, tab, source_id, *values in direct}
    require(len(direct_by_key) == len(direct) == 24, "Direct duration group coverage")
    duration = {}
    keys = ("parent_rows", "line_rows", "numeric_lines", "blank_lines", "marked_lines",
            "consistent_numeric_parents", "all_blank_parents", "all_marked_parents",
            "mixed_parents", "conflicting_numeric_parents", "definition_conflict_parents",
            "wrong_definition_lines", "negative_lines", "fractional_lines")
    for row in tables["duration_audit"]:
        key = row["period"], row["category"]
        require(key in expected and key not in duration, f"Duration scope: {key}")
        duration[key] = row
        require(row["expected_definition"] == ("2025_definition" if key[0].startswith("2025")
                                               else "2023_2024_definition"),
                f"Definition era: {key}")
        actual = tuple(int(row[field]) for field in keys)
        require(actual == tuple(int(value) for value in direct_by_key[key]),
                f"Direct duration counts: {key}")
        require((int(row["line_rows"]), int(row["parent_rows"])) == expected[key],
                f"Profile duration counts: {key}")
        require(int(row["unmatched_parents"]) == 0 and int(row["wrong_definition_lines"]) == 0 and
                sum(int(row[field]) for field in keys[5:11]) == int(row["parent_rows"]),
                f"Parent status partition/link: {key}")
        require(sum(int(row[field]) for field in ("numeric_lines", "blank_lines", "marked_lines")) ==
                int(row["line_rows"]), f"Line status partition: {key}")
    require(set(duration) == set(expected), "Duration period/category coverage")
    require(sum(int(row["parent_rows"]) for row in duration.values()) == parent_total and
            sum(int(row["line_rows"]) for row in duration.values()) ==
            model["files"]["determination_line"]["rows"], "Total duration accounting")
    require(sum(int(r["conflicting_numeric_parents"]) +
                int(r["definition_conflict_parents"]) for r in duration.values()) == 0,
            "Duration conflicts require investigation before this gate can pass")
    gap = sum(int(row["parent_rows"]) - int(operations[(period, category)]["payment_determinations"])
              for (period, category), row in duration.items())
    require(gap == -41, "Published determination gap")
    return {"period_scopes": len(operations), "duration_scopes": len(duration),
            "parents": parent_total, "lines": sum(int(r["line_rows"]) for r in duration.values()),
            "published_gap": gap,
            "duration_conflicts": sum(int(r["conflicting_numeric_parents"]) +
                                      int(r["definition_conflict_parents"]) for r in duration.values())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(validate(args.manifest), indent=2))


if __name__ == "__main__":
    main()
