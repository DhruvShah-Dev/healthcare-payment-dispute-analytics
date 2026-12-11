"""Read-only validation of accepted Phase 7 outcome exports."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from .outcomes_phase7 import EXPORTS, SQL_FILES, SQL_ROOT


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_rate(row: dict, provider: int, payer: int, all_parents: int) -> None:
    directional = provider + payer
    require(int(row["directional_parents"]) == directional, "Directional denominator")
    for field, numerator in (("provider_rate", provider), ("payer_rate", payer)):
        value = row[field]
        require((value == "") if directional == 0 else
                abs(float(value) - numerator / directional) < 1e-12, f"Rate arithmetic: {field}")
    if "directional_coverage" in row:
        require(abs(float(row["directional_coverage"]) - directional / all_parents) < 1e-12,
                "Directional coverage")
        require(abs(float(row["split_share"]) - int(row["split_parents"]) / all_parents) < 1e-12,
                "Split share")


def validate(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest["rules_version"] == "phase7-v1", "Unexpected rules")
    model_path = Path(manifest["model_manifest"])
    require(digest(model_path) == manifest["model_manifest_sha256"], "Model manifest changed")
    model = json.loads(model_path.read_text(encoding="utf-8"))
    require(set(manifest["inputs"]) == {"determination_line", "determination_parent", "period_summary"},
            "Input coverage")
    for name, item in manifest["inputs"].items():
        path = Path(item["path"])
        require(path.as_posix() == model["files"][name]["path"], f"Input path: {name}")
        require(digest(path) == item["sha256"], f"Input hash: {name}")
        require(pq.ParquetFile(path).metadata.num_rows == model["files"][name]["rows"],
                f"Input rows: {name}")
    require(set(manifest["sql_sha256"]) == set(SQL_FILES), "SQL inventory")
    for name, expected in manifest["sql_sha256"].items():
        require(digest(SQL_ROOT / f"{name}.sql") == expected, f"SQL hash: {name}")
    require(set(manifest["output_sha256"]) == set(EXPORTS), "Output inventory")
    root = Path(manifest["output_root"])
    tables = {}
    for name in EXPORTS:
        path = root / f"{name}.csv"
        require(digest(path) == manifest["output_sha256"][name], f"Output hash: {name}")
        tables[name] = rows(path)
        require(len(tables[name]) == manifest["rows"][name], f"Output row count: {name}")

    stage = json.loads(Path(model["stage_manifest"]).read_text(encoding="utf-8"))
    profile = json.loads(Path(stage["profile"]).read_text(encoding="utf-8"))
    expected = {}
    for source in profile["sources"]:
        for tab in source["tabs"]:
            if tab.get("family") in {"emergency_nonemergency", "air_ambulance"}:
                expected[(source["period"], tab["family"])] = (
                    tab["row_count"], tab["key_stats"]["distinct_disputes"])
    require(len(expected) == 24, "Profile source coverage")
    population = {}
    for row in tables["population"]:
        key = row["period"], row["category"]
        require(key in expected and key not in population, f"Population key: {key}")
        require((int(row["line_rows"]), int(row["parent_rows"])) == expected[key],
                f"Profile mismatch: {key}")
        require(int(row["parent_rows"]) - int(row["published_determinations"]) ==
                int(row["puf_minus_published"]), f"Published gap arithmetic: {key}")
        population[key] = row
    require(set(population) == set(expected), "Missing population")
    require(sum(int(x["line_rows"]) for x in population.values()) == 8338286, "Line total")
    require(sum(int(x["parent_rows"]) for x in population.values()) == 3484166, "Parent total")
    require(sum(int(x["puf_minus_published"]) for x in population.values()) == -41,
            "Published gap")
    require(sum(int(x["outcome_conflicts"]) for x in population.values()) == 0,
            "Outcome parent conflicts changed")
    require(sum(int(x["default_conflicts"]) for x in population.values()) == 5,
            "Default parent conflicts changed")

    expected_labels = {
        "outcome": {"In Favor of Provider/Facility/AA Provider", "In Favor of Plan/Issuer",
                    "Split Decision", "<NULL>"},
        "offer_selected": {"In Favor of Provider/Facility/AA Provider", "In Favor of Plan/Issuer", "<NULL>"},
        "default_decision": {"Yes", "No", "NR", "N/R", "N/A", "<NULL>"},
    }
    label_totals = Counter()
    for row in tables["source_labels"]:
        key = row["period"], row["category"]
        require(key in population and row["raw_value"] in expected_labels[row["field"]],
                f"Unknown source label: {row}")
        label_totals[(*key, row["field"])] += int(row["line_rows"])
    for key, pop in population.items():
        for field in expected_labels:
            require(label_totals[(*key, field)] == int(pop["line_rows"]),
                    f"Source label accounting: {key} {field}")
    published = {(x["period"], x["scope"]): x["value"] for x in
                 pq.read_table(model["files"]["period_summary"]["path"]).to_pylist()
                 if x["measure"] == "Payment Determination Reached"}
    for key, pop in population.items():
        require(int(pop["published_determinations"]) == published[key],
                f"Publisher source value: {key}")
    source_label_counts = Counter()
    for row in tables["source_labels"]:
        if row["field"] in {"outcome", "offer_selected"}:
            source_label_counts[(row["field"], row["raw_value"])] += int(row["line_rows"])
    con = duckdb.connect()
    try:
        actual = con.execute("SELECT outcome, offer_selected, count(*) FROM read_parquet(?) GROUP BY 1, 2",
                             [model["files"]["determination_line"]["path"]]).fetchall()
        reused = con.execute("SELECT sum(cross_quarter_id_reused::INTEGER) FROM read_parquet(?)",
                             [model["files"]["determination_parent"]["path"]]).fetchone()[0]
    finally:
        con.close()
    actual_labels = Counter()
    for outcome, selected, count in actual:
        actual_labels[("outcome", outcome or "<NULL>")] += count
        actual_labels[("offer_selected", selected or "<NULL>")] += count
    require(source_label_counts == actual_labels, "Source label totals differ from modeled lines")
    require(sum(int(x["reused_id_parents"]) for x in population.values()) == reused,
            "Cross-quarter reuse flags differ from modeled parents")

    ledger = Counter()
    scoped_totals = Counter()
    for row in tables["outcome_ledger"]:
        key = row["period"], row["category"]
        status, default = row["outcome_status"], row["default_status"]
        require(status in {"provider", "payer", "split", "missing_or_other", "inconsistent"},
                "Unknown outcome status")
        require(default in {"yes", "no", "unknown_or_inconsistent"}, "Unknown default status")
        count = int(row["parent_rows"])
        require(count > 0 and (*key, status, default) not in ledger, "Duplicate/empty ledger row")
        ledger[(*key, status, default)] = count
        scoped_totals[key] += count
    for key, pop in population.items():
        require(scoped_totals[key] == int(pop["parent_rows"]), f"Ledger population: {key}")
    for category in ("emergency_nonemergency", "air_ambulance"):
        require(scoped_totals[("ALL_PERIODS", category)] ==
                sum(int(v["parent_rows"]) for k, v in population.items() if k[1] == category),
                f"Pooled category: {category}")
    require(scoped_totals[("ALL_PERIODS", "all_categories")] == 3484166,
            "Pooled overall")
    for category in ("emergency_nonemergency", "air_ambulance"):
        for status in ("provider", "payer", "split", "missing_or_other", "inconsistent"):
            for default in ("yes", "no", "unknown_or_inconsistent"):
                require(ledger[("ALL_PERIODS", category, status, default)] ==
                        sum(ledger[(period, category, status, default)] for period, cat in population if cat == category),
                        "Pooled quarter ledger")
    for (period, category, status, default), count in list(ledger.items()):
        if period != "ALL_PERIODS":
            require(ledger[("ALL_PERIODS", category, status, default)] >= count,
                    "Pooled ledger smaller than quarter")
    for status in ("provider", "payer", "split", "missing_or_other", "inconsistent"):
        for default in ("yes", "no", "unknown_or_inconsistent"):
            require(ledger[("ALL_PERIODS", "all_categories", status, default)] ==
                    sum(ledger[("ALL_PERIODS", cat, status, default)] for cat in
                        ("emergency_nonemergency", "air_ambulance")), "Overall ledger scope")

    rates = {}
    for row in tables["rates"]:
        key = row["period"], row["category"]
        require(key in scoped_totals and key not in rates, "Rate scope")
        rates[key] = row
        statuses = {status: sum(ledger[(*key, status, default)] for default in
                                ("yes", "no", "unknown_or_inconsistent")) for status in
                    ("provider", "payer", "split", "missing_or_other", "inconsistent")}
        for status, field in (("provider", "provider_parents"), ("payer", "payer_parents"),
                              ("split", "split_parents"), ("missing_or_other", "missing_or_other_parents"),
                              ("inconsistent", "inconsistent_parents")):
            require(int(row[field]) == statuses[status], f"Rate count: {key} {status}")
        all_parents = int(row["all_parents"])
        require(all_parents == scoped_totals[key] == sum(statuses.values()), "Rate ledger sum")
        check_rate(row, statuses["provider"], statuses["payer"], all_parents)
    require(set(rates) == set(scoped_totals), "Rate scope coverage")

    default_scopes = set()
    for row in tables["default_rates"]:
        key = row["period"], row["category"]
        default = row["default_status"]
        require((key, default) not in default_scopes and key in rates, "Default scope")
        default_scopes.add((key, default))
        counts = {status: ledger[(*key, status, default)] for status in
                  ("provider", "payer", "split", "missing_or_other", "inconsistent")}
        require(int(row["all_parents"]) == sum(counts.values()), "Default ledger sum")
        for status, field in (("provider", "provider_parents"), ("payer", "payer_parents"),
                              ("split", "split_parents")):
            require(int(row[field]) == counts[status], "Default outcome count")
        require(int(row["other_parents"]) == counts["missing_or_other"] + counts["inconsistent"],
                "Default other count")
        check_rate(row, counts["provider"], counts["payer"], int(row["all_parents"]))
    require(default_scopes == {(key, default) for key in rates for default in
                               ("yes", "no", "unknown_or_inconsistent") if
                               any(ledger[(*key, status, default)] for status in
                                   ("provider", "payer", "split", "missing_or_other", "inconsistent"))},
            "Default scope coverage")
    return {"period_categories": len(population), "parents": 3484166,
            "lines": 8338286, "gap": -41, "outcome_conflicts": 0,
            "default_conflicts": 5, "rate_scopes": len(rates)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print("PASS: " + json.dumps(validate(args.manifest), sort_keys=True))


if __name__ == "__main__":
    main()
