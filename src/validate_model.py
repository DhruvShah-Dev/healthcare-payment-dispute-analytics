"""Read-only Phase 4 model validation against accepted staging evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from .model_phase4 import MODEL_NAMES, SQL_ROOT, select_inputs


def assert_zero(con: duckdb.DuckDBPyConnection, sql: str, label: str) -> None:
    value = con.execute(sql).fetchone()[0]
    if value:
        raise ValueError(f"{label}: {value}")


def validate(model: dict, stage: dict, counts: dict) -> dict:
    inputs = select_inputs(stage)
    if set(model["files"]) != set(MODEL_NAMES) or model["rules_version"] != "phase4-v2":
        raise ValueError("Unexpected Phase 4 model manifest")
    for entry in model["files"].values():
        if pq.ParquetFile(entry["path"]).metadata.num_rows != entry["rows"]:
            raise ValueError(f"Manifest/Parquet row mismatch: {entry['path']}")
        sql_path = Path(entry["sql_path"])
        if not sql_path.is_file():
            sql_path = SQL_ROOT / sql_path.name
        if hashlib.sha256(sql_path.read_bytes()).hexdigest() != entry["sql_sha256"]:
            raise ValueError(f"Model SQL changed after build: {entry['sql_path']}")
    con = duckdb.connect()
    try:
        con.from_parquet(inputs["emergency_nonemergency"] + inputs["air_ambulance"]).create_view("sd")
        con.from_parquet(inputs["qpa_and_offers"]).create_view("sq")
        con.from_parquet(stage["period_counts_path"]).create_view("sp")
        con.from_parquet(stage["identifier_reuse_path"]).create_view("sr")
        for name, view in (("determination_line", "ml"), ("determination_parent", "mp"),
                           ("qpa_offers", "mq"), ("period_summary", "ms")):
            con.from_parquet(model["files"][name]["path"]).create_view(view)
        expected_detail = sum(x["staged_rows"] for x in stage["files"]
                              if x["group"] in {"emergency_nonemergency", "air_ambulance"})
        expected_qpa = sum(x["staged_rows"] for x in stage["files"] if x["group"] == "qpa_and_offers")
        actual = dict(con.execute("SELECT 'line', count(*) FROM ml UNION ALL SELECT 'qpa', count(*) FROM mq UNION ALL SELECT 'parent', count(*) FROM mp UNION ALL SELECT 'summary', count(*) FROM ms").fetchall())
        if actual["line"] != expected_detail or actual["qpa"] != expected_qpa or actual["summary"] != 108:
            raise ValueError(f"Population row accounting failed: {actual}")
        assert_zero(con, "SELECT count(*) FROM (SELECT period, tab, dispute_number, dli_number FROM ml GROUP BY ALL HAVING count(*) <> 1)", "Line key collisions")
        assert_zero(con, "SELECT count(*) FROM (SELECT period, tab, dispute_number FROM mp GROUP BY ALL HAVING count(*) <> 1)", "Parent key collisions")
        assert_zero(con, "SELECT count(*) FROM ml l LEFT JOIN mp p USING (period,tab,dispute_number) WHERE p.dispute_number IS NULL", "Orphan lines")
        assert_zero(con, "SELECT count(*) FROM (SELECT p.period,p.tab,p.dispute_number,p.line_count,count(l.source_row_id) AS observed FROM mp p LEFT JOIN ml l USING (period,tab,dispute_number) GROUP BY 1,2,3,4 HAVING p.line_count <> observed)", "Parent line-count mismatch")
        profile = json.loads(Path(stage["profile"]).read_text(encoding="utf-8"))
        multi_dli = con.execute("SELECT count(*) FROM mp WHERE distinct_dli_count > 1").fetchone()[0]
        if multi_dli != profile["cross_release_keys"]["period_disputes_with_multiple_dlis"]:
            raise ValueError(f"Multi-DLI parent count changed: {multi_dli}")
        cross_tab_dlis = con.execute("SELECT count(*) FROM (SELECT period,dli_number FROM ml GROUP BY 1,2 HAVING count(DISTINCT tab)>1)").fetchone()[0]
        if cross_tab_dlis != profile["cross_release_keys"]["period_dlis_in_multiple_tabs"]:
            raise ValueError(f"Cross-tab DLI overlap changed: {cross_tab_dlis}")
        assert_zero(con, "SELECT count(*) FROM ml WHERE source_row_id IS NULL OR source_id IS NULL OR raw_sha256 IS NULL", "Missing line lineage")
        assert_zero(con, "SELECT count(*) FROM mq WHERE source_row_id IS NULL OR source_id IS NULL OR raw_sha256 IS NULL OR dispute_number IS NOT NULL OR dli_number IS NOT NULL", "QPA lineage or forbidden business key")
        for stage_view, model_view, label in (("sd", "ml", "line"), ("sq", "mq", "QPA")):
            for left, right in ((stage_view, model_view), (model_view, stage_view)):
                assert_zero(con, f"SELECT count(*) FROM (SELECT source_row_id FROM {left} EXCEPT SELECT source_row_id FROM {right})", f"{label} lineage difference")
            assert_zero(con, f"SELECT count(*)-count(DISTINCT source_row_id) FROM {model_view}", f"{label} repeated lineage")
        assert_zero(con, "SELECT count(*) FROM mp p LEFT JOIN sr r ON r.identifier_type='dispute' AND r.identifier=p.dispute_number WHERE p.published_quarter_count <> coalesce(r.quarter_count,1) OR p.cross_quarter_id_reused <> (coalesce(r.quarter_count,1)>1)", "Cross-quarter reuse flags")
        assert_zero(con, "SELECT count(*) FROM (SELECT period,measure,scope FROM ms GROUP BY ALL HAVING count(*) <> 1)", "Period measure key collisions")
        assert_zero(con, "SELECT count(*) FROM ms WHERE overlaps_category_values <> (scope='total') OR value IS NULL", "Period total-scope labels")
        assert_zero(con, "SELECT count(*) FROM (SELECT period,measure,sum(value) FILTER (WHERE scope<>'total') AS parts,max(value) FILTER (WHERE scope='total') AS total FROM ms GROUP BY 1,2 HAVING parts <> total)", "Published category-total arithmetic")
        assert_zero(con, "SELECT count(*) FROM ((SELECT source_id,period,tab,source_row_number,measure,emergency_nonemergency,air_ambulance,total FROM sp) EXCEPT ALL (SELECT source_id,period,tab,source_row_number,measure,max(value) FILTER (WHERE scope='emergency_nonemergency'),max(value) FILTER (WHERE scope='air_ambulance'),max(value) FILTER (WHERE scope='total') FROM ms GROUP BY 1,2,3,4,5))", "Published period source-row mismatch")
        by_period = dict(con.execute("SELECT period, sum(value) FROM ms WHERE measure='Payment Determination Reached' AND scope='total' GROUP BY 1").fetchall())
        if len(by_period) != 12:
            raise ValueError("Published payment-determination period coverage failed")
        expected_published = {item["period"]: item["published"]["Payment Determination Reached"]["total"] for item in counts["rows"]}
        if by_period != expected_published:
            raise ValueError("Published determination totals changed")
        detail_counts = dict(con.execute("SELECT period, count(*) FROM mp GROUP BY 1").fetchall())
        gap = sum(detail_counts[p] - by_period[p] for p in by_period)
        if gap != -41:
            raise ValueError(f"Known PUF-to-publisher gap changed: {gap}")
        candidate = con.execute("SELECT count(*) FROM mq WHERE monetary_candidate").fetchone()[0]
        if candidate != 1641118:
            raise ValueError(f"Phase 3 candidate screen changed: {candidate}")
        duration_break = con.execute("SELECT count(*) FROM ml WHERE duration_definition IS NOT NULL AND duration_definition <> CASE WHEN period LIKE '2025%' THEN '2025_definition' ELSE '2023_2024_definition' END").fetchone()[0]
        if duration_break:
            raise ValueError(f"Duration definition mismatch: {duration_break}")
        return {"line_rows": actual["line"], "parent_rows": actual["parent"],
                "qpa_rows": actual["qpa"], "period_scope_rows": actual["summary"],
                "candidate_rows": candidate, "publisher_gap": gap,
                "multi_dli_parents": multi_dli, "cross_tab_dlis": cross_tab_dlis}
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--counts", type=Path, default=Path("data/manifests/count_reconciliation_2026-12-09.json"))
    args = parser.parse_args()
    model = json.loads(args.manifest.read_text(encoding="utf-8"))
    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    counts = json.loads(args.counts.read_text(encoding="utf-8"))
    print("PASS: " + json.dumps(validate(model, stage, counts), sort_keys=True))


if __name__ == "__main__":
    main()
