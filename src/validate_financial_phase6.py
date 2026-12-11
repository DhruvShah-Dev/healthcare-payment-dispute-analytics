"""Read-only checks for accepted Phase 6 financial distribution exports."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from .financial_phase6 import QUERIES, SQL_ROOT


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest["rules_version"] == "phase6-v1", "Unexpected Phase 6 rules")
    model_path = Path(manifest["model_manifest"])
    require(hash_file(model_path) == manifest["model_manifest_sha256"], "Model manifest hash changed")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    qpa_path = Path(manifest["qpa_model_path"])
    require(qpa_path == Path(model["files"]["qpa_offers"]["path"]), "QPA input differs from model")
    require(hash_file(qpa_path) == manifest["qpa_model_sha256"], "QPA input hash changed")
    require(pq.ParquetFile(qpa_path).metadata.num_rows == 8338286, "QPA source row count changed")
    root = Path(manifest["output_root"])
    require(set(manifest["sql_sha256"]) == set(QUERIES), "SQL coverage changed")
    require(set(manifest["output_sha256"]) == {f"{name}.csv" for name in QUERIES}, "Export coverage changed")
    tables = {}
    for name in QUERIES:
        require(hash_file(SQL_ROOT / f"{name}.sql") == manifest["sql_sha256"][name], f"SQL hash: {name}")
        path = root / f"{name}.csv"
        require(hash_file(path) == manifest["output_sha256"][path.name], f"Export hash: {name}")
        tables[name] = read_rows(path)
        require(len(tables[name]) == manifest["rows"][name], f"Export rows: {name}")

    diag = {(x["period"], x["line_item_type"]): x for x in tables["diagnostics"]}
    require(len(diag) == len(tables["diagnostics"]), "Duplicate diagnostic grain")
    require(sum(int(x["rows"]) for x in diag.values()) == 8338286, "Diagnostic source accounting")
    require(sum(int(x["phase3_candidates"]) for x in diag.values()) == 1641118,
            "Phase 3 candidate screen changed")
    by_metric: Counter = Counter()
    by_group: Counter = Counter()
    candidate_by_metric: Counter = Counter()
    for row in tables["eligibility"]:
        key = (row["period"], row["line_item_type"])
        require(key in diag, "Eligibility outside diagnostic grain")
        metric = row["metric"]
        require(metric in {"offer_gap_abs_usd", "prevailing_to_qpa_ratio"}, "Unknown measure")
        count = int(row["rows"])
        by_metric[(metric, row["status"])] += count
        by_group[(*key, metric)] += count
        candidates = int(row["phase3_candidates"])
        require(candidates <= count, "Candidate subset exceeds group")
        candidate_by_metric[metric] += candidates
        if candidates:
            require(row["status"] == "eligible", "Phase 3 candidate fails a Phase 6 measure")
        if row["status"] == "eligible":
            require(row["line_item_type"] == "Single" and row["period"] not in {"2023 Q1", "2023 Q2"},
                    "Ineligible type or period in primary cohort")
    for (period, line_type), row in diag.items():
        for metric in ("offer_gap_abs_usd", "prevailing_to_qpa_ratio"):
            require(by_group[(period, line_type, metric)] == int(row["rows"]),
                    f"Eligibility ledger does not partition {period} {line_type} {metric}")
    for metric in ("offer_gap_abs_usd", "prevailing_to_qpa_ratio"):
        require(sum(value for (name, _), value in by_metric.items() if name == metric) == 8338286,
                f"Full population not accounted for: {metric}")
        require(candidate_by_metric[metric] == 1641118, f"Candidate intersection changed: {metric}")

    marker_totals: Counter = Counter()
    for row in tables["markers"]:
        require((row["period"], row["line_item_type"]) in diag, "Marker outside diagnostic grain")
        marker_totals[(row["period"], row["line_item_type"], row["field"])] += int(row["rows"])
    for (period, line_type), row in diag.items():
        for field in ("QPA", "Provider/Facility Offer", "Health Plan/Issuer Offer", "Prevailing Offer"):
            require(marker_totals[(period, line_type, field)] == int(row["rows"]),
                    f"Marker accounting: {period} {line_type} {field}")

    eligible_by_period: Counter = Counter()
    for row in tables["eligibility"]:
        if row["status"] == "eligible":
            eligible_by_period[(row["period"], row["metric"])] += int(row["rows"])
    coverage_seen = set()
    primary_by_period: Counter = Counter()
    for (period, line_type), row in diag.items():
        if line_type == "Single" and period not in {"2023 Q1", "2023 Q2"}:
            primary_by_period[period] += int(row["rows"])
    for row in tables["coverage"]:
        key = (row["period"], row["metric"])
        require(key not in coverage_seen, "Repeated coverage row")
        coverage_seen.add(key)
        denominator = (sum(primary_by_period.values()) if row["period"] == "ALL"
                       else primary_by_period[row["period"]])
        eligible = (sum(value for (period, metric), value in eligible_by_period.items()
                        if metric == row["metric"]) if row["period"] == "ALL"
                    else eligible_by_period[key])
        require(int(row["denominator_rows"]) == denominator and int(row["eligible_rows"]) == eligible,
                f"Coverage count mismatch: {key}")
        require(abs(float(row["coverage"]) - eligible / denominator) <= 0.00000001,
                f"Coverage fraction mismatch: {key}")
    require(len(coverage_seen) == 22, "Expected ten quarter and one overall coverage row per measure")
    seen = set()
    for row in tables["distributions"]:
        key = (row["period"], row["metric"])
        require(key not in seen, "Repeated distribution")
        seen.add(key)
        expected = (sum(value for (period, metric), value in eligible_by_period.items() if metric == row["metric"])
                    if row["period"] == "ALL" else eligible_by_period[key])
        require(int(row["eligible_rows"]) == expected, f"Distribution denominator: {key}")
        values = [float(row[x]) for x in ("minimum", "p25", "median", "p75", "p90", "p95", "maximum")]
        require(all(a <= b for a, b in zip(values, values[1:])), f"Quantile order: {key}")
        require(values[0] >= 0, f"Negative primary measure: {key}")
    require(len(seen) == 22 and seen == coverage_seen,
            "Expected matching coverage and distribution periods/measures")
    for metric in ("offer_gap_abs_usd", "prevailing_to_qpa_ratio"):
        require(("ALL", metric) in seen, f"Missing overall {metric}")

    sensitivity: Counter = Counter()
    for row in tables["sensitivity"]:
        require(row["qpa_band"] in {"qpa_under_one", "qpa_above_million", "qpa_1_to_1m"},
                "Unknown QPA band")
        sensitivity[row["period"]] += int(row["eligible_rows"])
    for period in ["ALL", *(f"{year} Q{quarter}" for year, quarter in
                              [(2023,3),(2023,4),*( (y,q) for y in (2024,2025) for q in range(1,5))])]:
        require(sensitivity[period] == (sum(v for (p,m),v in eligible_by_period.items()
                                            if m == "prevailing_to_qpa_ratio") if period == "ALL"
                                        else eligible_by_period[(period,"prevailing_to_qpa_ratio")]),
                f"Sensitivity partition: {period}")

    # Independent direct source queries verify selected quarter counts and an overall median.
    con = duckdb.connect()
    try:
        con.from_parquet(str(qpa_path)).create_view("source")
        for period in ("2023 Q3", "2025 Q4"):
            direct = con.execute("""SELECT count(*) FILTER (WHERE provider_offer>=0 AND payer_offer>=0),
                count(*) FILTER (WHERE prevailing_offer>=0 AND qpa>0)
                FROM source WHERE period=? AND line_item_type='Single'""", [period]).fetchone()
            require(direct[0] == eligible_by_period[(period,"offer_gap_abs_usd")], "Direct gap count")
            require(direct[1] == eligible_by_period[(period,"prevailing_to_qpa_ratio")], "Direct ratio count")
        direct_median = con.execute("""SELECT median(CAST(abs(provider_offer-payer_offer) AS DOUBLE))
            FROM source WHERE line_item_type='Single' AND period NOT IN ('2023 Q1','2023 Q2')
            AND provider_offer>=0 AND payer_offer>=0""").fetchone()[0]
        exported = next(x for x in tables["distributions"]
                        if x["period"] == "ALL" and x["metric"] == "offer_gap_abs_usd")
        require(abs(direct_median - float(exported["median"])) < 1e-7, "Independent median differs")
    finally:
        con.close()
    return {"qpa_rows": 8338286, "phase3_candidates": 1641118,
            "eligible_gap_rows": by_metric[("offer_gap_abs_usd", "eligible")],
            "eligible_ratio_rows": by_metric[("prevailing_to_qpa_ratio", "eligible")],
            "distribution_rows": len(seen), "publisher_join": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print("PASS: " + json.dumps(validate(args.manifest), sort_keys=True))


if __name__ == "__main__":
    main()
