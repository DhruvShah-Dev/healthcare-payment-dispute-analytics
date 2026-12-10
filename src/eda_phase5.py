"""Build Phase 5 descriptive aggregates from the accepted structural model."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow as pa


SQL_ROOT = Path("sql/phase5")
QUERIES = ("publisher_period", "population", "dimension_counts")
DIMENSIONS = ("service_code", "location_of_service", "line_item_type")
CATEGORIES = {"emergency_nonemergency", "air_ambulance"}


def mapping_rows(stage: dict) -> list[dict]:
    rows = [{"period": item["period"], "tab": item["tab"],
             "source_id": item["source_id"], "category": item["group"]}
            for item in stage["files"] if item["group"] in CATEGORIES]
    if len(rows) != 24 or len({(x["period"], x["category"]) for x in rows}) != 24:
        raise ValueError("Expected one service-detail source per quarter/category")
    if len({(x["period"], x["tab"], x["source_id"]) for x in rows}) != 24:
        raise ValueError("Service-detail tab mapping is ambiguous")
    return rows


def write_csv(path: Path, columns: list[str], rows: list[tuple]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def summarize_mix(rows: list[tuple], populations: dict[tuple[str, str], int]) -> list[tuple]:
    totals = Counter()
    for period, category, dimension, value, count in rows:
        if value is not None:
            totals[(category, dimension, value)] += count
    top: dict[tuple[str, str], set[str]] = {}
    for category in CATEGORIES:
        for dimension in DIMENSIONS:
            values = [(value, count) for (cat, dim, value), count in totals.items()
                      if cat == category and dim == dimension]
            values.sort(key=lambda item: (-item[1], item[0]))
            top[(category, dimension)] = ({value for value, _ in values} if dimension == "line_item_type"
                                          else {value for value, _ in values[:10]})
    buckets: Counter = Counter()
    for period, category, dimension, value, count in rows:
        kind, label = (("missing_or_marked", "") if value is None else
                       ("recorded", value) if value in top[(category, dimension)] else
                       ("other_recorded", ""))
        buckets[(period, category, dimension, kind, label)] += count
    output = []
    for (period, category, dimension, kind, label), count in sorted(buckets.items()):
        denominator = populations[(period, category)]
        output.append((period, category, dimension, kind, label, count, denominator,
                       round(count / denominator, 8) if denominator else None))
    return output


def build(model_path: Path, output_root: Path, manifest_path: Path) -> dict:
    if output_root.exists() or manifest_path.exists():
        raise FileExistsError("Choose a new versioned output root and manifest")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    if model["rules_version"] != "phase4-v2":
        raise ValueError("Unexpected model version")
    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    mapping = mapping_rows(stage)
    output_root.mkdir(parents=True)
    con = duckdb.connect()
    try:
        con.register("category_map", pa.Table.from_pylist(mapping))
        for name, view in (("determination_line", "ml"), ("determination_parent", "mp"),
                           ("period_summary", "period_summary")):
            con.from_parquet(model["files"][name]["path"]).create_view(view)
        con.execute("CREATE VIEW detail AS SELECT l.*, m.category FROM ml l JOIN category_map m USING (period,tab,source_id)")
        con.execute("CREATE VIEW parents AS SELECT p.*, m.category FROM mp p JOIN category_map m USING (period,tab,source_id)")
        results = {}
        sql_hashes = {}
        for name in QUERIES:
            sql_path = SQL_ROOT / f"{name}.sql"
            data = sql_path.read_bytes()
            sql_hashes[name] = hashlib.sha256(data).hexdigest()
            cursor = con.execute(data.decode("utf-8"))
            columns = [item[0] for item in cursor.description]
            rows = cursor.fetchall()
            write_csv(output_root / f"{name}.csv", columns, rows)
            results[name] = rows
        populations = {(period, category): count for period, category, count, *_ in results["population"]}
        mix = summarize_mix(results["dimension_counts"], populations)
        write_csv(output_root / "mix_summary.csv",
                  ["period", "category", "dimension", "bucket_kind", "value_bucket", "line_rows", "denominator_lines", "share"], mix)
        output_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in output_root.glob("*.csv")}
        manifest = {
            "built_utc": datetime.now(timezone.utc).isoformat(),
            "model_manifest": model_path.as_posix(), "model_manifest_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
            "output_root": output_root.as_posix(), "sql_sha256": sql_hashes,
            "output_sha256": output_hashes,
            "rows": {**{name: len(rows) for name, rows in results.items()}, "mix_summary": len(mix)},
            "population_note": "Period/category PUF observations and publisher measures are separate; mix denominators are line rows.",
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
