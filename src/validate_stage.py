"""Validate Phase 3 Parquet accounting, key semantics, and period measures."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import duckdb
import pyarrow.parquet as pq


def validate(manifest: dict, profile: dict, counts: dict) -> dict:
    expected = {(source["source_id"], tab["tab"]): tab
                for source in profile["sources"] for tab in source["tabs"]}
    source_by_id = {source["source_id"]: source for source in profile["sources"]}
    seen = set()
    puf_files = []
    detail_files = []
    result = {"files": 0, "puf_rows": 0, "layout_rows": 0,
              "candidate_rows": 0, "publisher_gap": 0, "key_collisions": 0}
    for entry in manifest["files"]:
        key = (entry["source_id"], entry["tab"])
        if key not in expected or key in seen:
            raise ValueError(f"Unexpected or repeated staged tab: {key}")
        seen.add(key)
        source_tab = expected[key]
        source_rows = source_tab.get("row_count", source_tab.get("physical_rows"))
        if entry["input_rows"] != source_rows or entry["input_rows"] != entry["staged_rows"] + entry["quarantined_rows"]:
            raise ValueError(f"Row accounting failed: {key}")
        path = Path(entry["path"])
        if pq.ParquetFile(path).metadata.num_rows != entry["staged_rows"]:
            raise ValueError(f"Parquet row count failed: {path}")
        if entry["group"] in {"supplemental_layout", "puf_layout"}:
            result["layout_rows"] += entry["staged_rows"]
            identity = pq.read_table(path, columns=["source_id", "raw_sha256", "period", "tab"]).to_pylist()
            if any(row != {"source_id": entry["source_id"],
                           "raw_sha256": source_by_id[entry["source_id"]]["raw_sha256"],
                           "period": entry["period"], "tab": entry["tab"]} for row in identity):
                raise ValueError(f"Layout source identity mismatch: {path}")
        else:
            puf_files.append(path.as_posix())
            result["puf_rows"] += entry["staged_rows"]
            if entry["group"] != "qpa_and_offers":
                detail_files.append(path.as_posix())
        result["files"] += 1
    if seen != set(expected) or result["files"] != 104:
        raise ValueError("Core tab coverage incomplete")

    con = duckdb.connect()
    try:
        con.from_parquet(puf_files).create_view("puf")
        con.from_parquet(detail_files).create_view("detail")
        source_meta = {source["source_id"]: (source["period"], source["raw_sha256"])
                       for source in profile["sources"] if source["category"] == "puf"}
        staged_groups = con.execute("""SELECT source_id, tab, period, raw_sha256, count(*)
            FROM puf GROUP BY 1,2,3,4""").fetchall()
        if len(staged_groups) != 36:
            raise ValueError("PUF source identity groups differ from profile")
        for source_id, tab, period, raw_sha, rows in staged_groups:
            expected_period, expected_sha = source_meta[source_id]
            if (period, raw_sha) != (expected_period, expected_sha) or rows != expected[source_id, tab]["row_count"]:
                raise ValueError(f"PUF source identity mismatch: {source_id} {tab}")
        candidate = con.execute("""SELECT count(*) FILTER (WHERE monetary_candidate),
            count(*) FILTER (WHERE monetary_candidate AND
              (line_item_type IS DISTINCT FROM 'Single' OR qpa IS NULL OR qpa<=0 OR
               provider_offer IS NULL OR payer_offer IS NULL OR prevailing_offer IS NULL OR
               period IN ('2023 Q1','2023 Q2'))),
            count(*) FILTER (WHERE source_row_id IS NULL)
            FROM puf""").fetchone()
        if candidate[1] or candidate[2]:
            raise ValueError(f"Candidate or lineage rule failed: {candidate}")
        result["candidate_rows"] = candidate[0]
        if con.execute("SELECT count(*) FROM puf WHERE (dispute_number IS NOT NULL OR dli_number IS NOT NULL) AND tab ILIKE '%qpa%'").fetchone()[0]:
            raise ValueError("QPA rows contain unsupported detail IDs")
        group_keys = con.execute("""SELECT source_id, tab, count(*) AS rows,
            count(DISTINCT dispute_number) AS disputes,
            count(DISTINCT (dispute_number,dli_number)) AS pairs,
            count(*) FILTER (WHERE dispute_number IS NULL OR dli_number IS NULL) AS blank_keys,
            count(DISTINCT source_row_id) AS lineage_ids
            FROM detail GROUP BY 1,2""").fetchall()
        for source_id, tab, rows, disputes, pairs, blank_keys, lineage_ids in group_keys:
            stats = expected[source_id, tab]["key_stats"]
            if rows != stats["rows"] or disputes != stats["distinct_disputes"] or pairs != stats["distinct_nonblank_pairs"] or blank_keys or lineage_ids != rows:
                raise ValueError(f"Detail key mismatch: {source_id} {tab}")
            result["key_collisions"] += rows - pairs
        multi_dli_disputes = con.execute("""SELECT count(*) FROM (
            SELECT period, dispute_number FROM detail
            GROUP BY 1,2 HAVING count(DISTINCT dli_number)>1)""").fetchone()[0]
        cross_tab_dlis = con.execute("""SELECT count(*) FROM (
            SELECT period, dli_number FROM detail
            GROUP BY 1,2 HAVING count(DISTINCT tab)>1)""").fetchone()[0]
        if (multi_dli_disputes != profile["cross_release_keys"]["period_disputes_with_multiple_dlis"] or
                cross_tab_dlis != profile["cross_release_keys"]["period_dlis_in_multiple_tabs"]):
            raise ValueError("Dispute-to-DLI or cross-tab cardinality differs from source profile")
        result["period_disputes_with_multiple_dlis"] = multi_dli_disputes
        result["period_dlis_in_multiple_tabs"] = cross_tab_dlis
        wrong_duration = con.execute("""SELECT count(*) FROM detail WHERE
            duration_business_days IS NOT NULL AND
            duration_definition IS DISTINCT FROM
              CASE WHEN period LIKE '2025%' THEN '2025_definition' ELSE '2023_2024_definition' END""").fetchone()[0]
        if wrong_duration:
            raise ValueError("Duration definition label mismatch")
    finally:
        con.close()

    reuse = pq.read_table(manifest["identifier_reuse_path"], columns=["identifier_type"]).column("identifier_type").to_pylist()
    reuse_counts = {kind: reuse.count(kind) for kind in set(reuse)}
    if reuse_counts != manifest["identifier_reuse_counts"] or reuse_counts.get("dli") != profile["cross_release_keys"]["dli_ids_in_multiple_quarters"] or reuse_counts.get("dispute") != profile["cross_release_keys"]["dispute_ids_in_multiple_quarters"]:
        raise ValueError(f"Cross-quarter reuse mismatch: {reuse_counts}")
    result["identifier_reuse_counts"] = reuse_counts

    staged_counts = pq.read_table(manifest["period_counts_path"]).to_pylist()
    by_period = defaultdict(dict)
    for row in staged_counts:
        by_period[row["period"]][row["measure"]] = row
    if len(staged_counts) != 36 or len(by_period) != 12:
        raise ValueError("Period measure coverage failed")
    for item in counts["rows"]:
        period = item["period"]
        if set(by_period[period]) != set(item["published"]):
            raise ValueError(f"Period measure labels differ: {period}")
        for label, published in item["published"].items():
            staged = by_period[period][label]
            for column in ("emergency_nonemergency", "air_ambulance", "total"):
                if staged[column] != published[column]:
                    raise ValueError(f"Published count mismatch: {period} {label} {column}")
        result["publisher_gap"] += sum(x["puf_minus_published"] for x in item["comparisons"].values())
    if result["publisher_gap"] != -41:
        raise ValueError("Known published determination gap changed")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/staging_2026-12-09.json"))
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--counts", type=Path, default=Path("data/manifests/count_reconciliation_2026-12-09.json"))
    args = parser.parse_args()
    summary = validate(*(json.loads(path.read_text(encoding="utf-8")) for path in
                         (args.manifest, args.profile, args.counts)))
    print("PASS: " + json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
