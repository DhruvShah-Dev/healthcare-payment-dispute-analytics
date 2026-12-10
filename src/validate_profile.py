"""Check internal consistency of versioned Phase 2 aggregate evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(profile: dict, supplemental: dict, duplicate_formats: dict,
             counts: dict, amounts: dict) -> tuple[int, int]:
    sources = profile["sources"]
    if len(sources) != 24 or len({x["source_id"] for x in sources}) != 24:
        raise ValueError("Expected 24 unique core source profiles")
    pufs = [x for x in sources if x["category"] == "puf"]
    supplements = [x for x in sources if x["category"] == "supplemental_tables"]
    if len(pufs) != 12 or len(supplements) != 12:
        raise ValueError("Expected 12 PUF and 12 supplemental sources")
    by_period = {x["period"]: x for x in pufs}
    if set(by_period) != {f"{year} Q{quarter}" for year in range(2023, 2026) for quarter in range(1, 5)}:
        raise ValueError("Missing or duplicated PUF quarter")
    detail_rows = 0
    for source in pufs:
        tabs = {x["family"]: x for x in source["tabs"] if x["kind"].startswith("puf_")}
        if set(tabs) != {"emergency_nonemergency", "air_ambulance", "qpa_and_offers"}:
            raise ValueError(f"Unexpected PUF groups in {source['period']}")
        detail = tabs["emergency_nonemergency"]["row_count"] + tabs["air_ambulance"]["row_count"]
        if detail != tabs["qpa_and_offers"]["row_count"]:
            raise ValueError(f"QPA/detail row-count mismatch: {source['period']}")
        detail_rows += detail
        for tab in tabs.values():
            if tab["row_count"] <= 0:
                raise ValueError(f"Empty PUF group: {source['period']} {tab['tab']}")
            for field in tab["fields"]:
                accounted = field["blank"] + sum(field["tokens"].values()) + sum(field["observed_python_types"].values())
                if accounted != tab["row_count"]:
                    raise ValueError(f"Field accounting mismatch: {source['period']} {field['name']}")
    if detail_rows != profile["cross_release_keys"]["key_rows"]:
        raise ValueError("Cross-release key-row count mismatch")
    if len(supplemental["sources"]) != 12 or any(len(x["tabs"]) != 5 for x in supplemental["sources"]):
        raise ValueError("Supplemental workbook/tab coverage mismatch")
    if any(sum(len(tab["table_titles"]) for tab in source["tabs"]) != 14 for source in supplemental["sources"]):
        raise ValueError("Supplemental table-title coverage mismatch")
    checks = [item for source in duplicate_formats["sources"] for item in source["checks"]]
    if len(duplicate_formats["sources"]) != 4 or len(checks) != 12 or any(item["status"] != "matched" for item in checks):
        raise ValueError("2025 duplicate-format reconciliation incomplete")
    if len(counts["rows"]) != 12:
        raise ValueError("Published-total reconciliation incomplete")
    for item in counts["rows"]:
        source = by_period[item["period"]]
        tabs = {x["family"]: x for x in source["tabs"] if x["kind"].startswith("puf_")}
        for family, comparison in item["comparisons"].items():
            if comparison["puf_distinct_disputes"] != tabs[family]["key_stats"]["distinct_disputes"]:
                raise ValueError(f"Distinct-dispute reconciliation mismatch: {item['period']} {family}")
            if comparison["puf_minus_published"] != comparison["puf_distinct_disputes"] - comparison["published_determinations"]:
                raise ValueError(f"Published difference arithmetic mismatch: {item['period']} {family}")
    if len(amounts["sources"]) != 12:
        raise ValueError("Amount-feasibility quarter coverage mismatch")
    for source in amounts["sources"]:
        qpa = next(x for x in by_period[source["period"]]["tabs"] if x.get("family") == "qpa_and_offers")
        if source["rows"] != qpa["row_count"]:
            raise ValueError(f"Amount row-count mismatch: {source['period']}")
        for name, stats in source["field_counts"].items():
            if stats.get("numeric", 0) + stats.get("not_numeric", 0) != source["rows"]:
                raise ValueError(f"Amount field accounting mismatch: {source['period']} {name}")
        if not (0 <= source["both_offers_prevailing_numeric_and_positive_qpa"] <= source["both_offers_numeric"] <= source["rows"]):
            raise ValueError(f"Amount cohort accounting mismatch: {source['period']}")
    return len(sources), detail_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, default=Path("data/manifests"))
    args = parser.parse_args()
    root = args.manifest_dir
    n, rows = validate(read(root / "profile_2026-12-09.json"),
                       read(root / "supplemental_profile_2026-12-09.json"),
                       read(root / "reconciliation_2026-12-09.json"),
                       read(root / "count_reconciliation_2026-12-09.json"),
                       read(root / "amount_feasibility_2026-12-09.json"))
    print(f"PASS: {n} core source profiles, {rows} service-detail rows, 12 quarterly supplemental and amount audits, 12 matched 2025 format checks")


if __name__ == "__main__":
    main()
