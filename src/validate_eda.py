"""Independently validate Phase 5 aggregate exports against accepted evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from .eda_phase5 import CATEGORIES, DIMENSIONS, SQL_ROOT


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    model_path = Path(manifest["model_manifest"])
    require(hashlib.sha256(model_path.read_bytes()).hexdigest() == manifest["model_manifest_sha256"],
            "Model manifest changed")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    root = Path(manifest["output_root"])
    for name, expected in manifest["sql_sha256"].items():
        require(hashlib.sha256((SQL_ROOT / f"{name}.sql").read_bytes()).hexdigest() == expected,
                f"SQL changed: {name}")
    for name, expected in manifest["output_sha256"].items():
        require(hashlib.sha256((root / name).read_bytes()).hexdigest() == expected,
                f"Output changed: {name}")
    tables = {name: read_csv(root / f"{name}.csv") for name in
              ("population", "publisher_period", "dimension_counts", "mix_summary")}
    for name, rows in tables.items():
        require(len(rows) == manifest["rows"][name], f"Export row count changed: {name}")

    profile = json.loads(Path(json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))["profile"]).read_text(encoding="utf-8"))
    expected = {}
    for source in profile["sources"]:
        for tab in source["tabs"]:
            if tab.get("family") in CATEGORIES:
                expected[(source["period"], tab["family"])] = (
                    tab["row_count"], tab["key_stats"]["distinct_disputes"])
    require(len(expected) == 24, "Phase 2 profile coverage changed")
    population = {}
    for row in tables["population"]:
        key = (row["period"], row["category"])
        require(key in expected and key not in population, f"Unexpected population: {key}")
        actual = (int(row["line_rows"]), int(row["parent_rows"]))
        require(actual == expected[key], f"Phase 2 profile mismatch: {key}")
        population[key] = actual[0]
        require(int(row["parent_rows"]) - int(row["published_determinations"]) ==
                int(row["puf_minus_published"]), f"Gap arithmetic: {key}")
    require(set(population) == set(expected), "Missing period/category population")
    require(sum(population.values()) == model["files"]["determination_line"]["rows"], "Line total changed")
    require(sum(x[1] for x in expected.values()) == model["files"]["determination_parent"]["rows"],
            "Parent total changed")
    require(sum(int(x["puf_minus_published"]) for x in tables["population"]) == -41,
            "Published determination difference changed")

    publisher = {}
    for row in tables["publisher_period"]:
        key = (row["period"], row["measure"], row["scope"])
        require(key not in publisher, f"Repeated publisher measure: {key}")
        publisher[key] = int(row["value"])
    require(len(publisher) == 108, "Publisher scope coverage changed")
    source_rows = pq.read_table(model["files"]["period_summary"]["path"]).to_pylist()
    source_measures = {(x["period"], x["measure"], x["scope"]): x["value"] for x in source_rows}
    require(publisher == source_measures, "Publisher export differs from Phase 4 model")
    for period, measure, scope in publisher:
        if scope == "total":
            require(publisher[(period, measure, scope)] ==
                    sum(publisher[(period, measure, category)] for category in CATEGORIES),
                    f"Overlapping total mismatch: {period} {measure}")
    for row in tables["population"]:
        require(int(row["published_determinations"]) ==
                publisher[(row["period"], "Payment Determination Reached", row["category"])],
                "Published determination join mismatch")

    dimension_totals: Counter = Counter()
    recorded_values: dict[tuple[str, str], set[str]] = defaultdict(set)
    overall_values: Counter = Counter()
    detailed_rows = []
    for row in tables["dimension_counts"]:
        key = (row["period"], row["category"])
        require(key in population and row["dimension"] in DIMENSIONS, "Unexpected dimension row")
        dimension_totals[(*key, row["dimension"])] += int(row["line_rows"])
        if row["value"]:
            recorded_values[(row["category"], row["dimension"])].add(row["value"])
            overall_values[(row["category"], row["dimension"], row["value"])] += int(row["line_rows"])
        detailed_rows.append(row)
    selected = {}
    for category in CATEGORIES:
        for dim in DIMENSIONS:
            ranked = [(value, count) for (cat, dimension, value), count in overall_values.items()
                      if cat == category and dimension == dim]
            ranked.sort(key=lambda item: (-item[1], item[0]))
            selected[(category, dim)] = {value for value, _ in
                                         (ranked if dim == "line_item_type" else ranked[:10])}
    expected_buckets: Counter = Counter()
    for row in detailed_rows:
        value = row["value"] or None
        category, dim = row["category"], row["dimension"]
        kind, label = (("missing_or_marked", "") if value is None else
                       ("recorded", value) if value in selected[(category, dim)] else
                       ("other_recorded", ""))
        expected_buckets[(row["period"], category, dim, kind, label)] += int(row["line_rows"])
    summary_totals: Counter = Counter()
    top_values: dict[tuple[str, str], set[str]] = defaultdict(set)
    observed_buckets: Counter = Counter()
    for row in tables["mix_summary"]:
        key = (row["period"], row["category"])
        dim = row["dimension"]
        count = int(row["line_rows"])
        denominator = int(row["denominator_lines"])
        require(key in population and dim in DIMENSIONS, "Unexpected mix row")
        require(denominator == population[key], f"Mix denominator mismatch: {key}")
        require(abs(float(row["share"]) - count / denominator) <= 0.00000001,
                "Mix share mismatch")
        require(row["bucket_kind"] in {"recorded", "other_recorded", "missing_or_marked"},
                "Unexpected bucket kind")
        if row["bucket_kind"] == "recorded":
            require(row["value_bucket"] in recorded_values[(row["category"], dim)],
                    "Unrecognized recorded value")
            top_values[(row["category"], dim)].add(row["value_bucket"])
        else:
            require(not row["value_bucket"], "Nonrecorded bucket has a source value")
        summary_totals[(*key, dim)] += count
        observed_buckets[(row["period"], row["category"], dim,
                          row["bucket_kind"], row["value_bucket"])] += count
    require(observed_buckets == expected_buckets, "Displayed top-ten/other/missing buckets differ from detail")
    expected_keys = {(*key, dim) for key in population for dim in DIMENSIONS}
    require(set(dimension_totals) == expected_keys and set(summary_totals) == expected_keys,
            "Dimension coverage incomplete")
    for key in expected_keys:
        require(dimension_totals[key] == summary_totals[key] == population[key[:2]],
                f"Dimension row accounting failed: {key}")
    for (category, dim), values in top_values.items():
        if dim != "line_item_type":
            require(len(values) <= 10, f"More than ten displayed values: {category} {dim}")
    return {"period_categories": len(population), "line_rows": sum(population.values()),
            "published_gap": -41, "publisher_rows": len(publisher),
            "dimension_rows": len(tables["dimension_counts"]),
            "mix_rows": len(tables["mix_summary"])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print("PASS: " + json.dumps(validate(args.manifest), sort_keys=True))


if __name__ == "__main__":
    main()
