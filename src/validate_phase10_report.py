"""Independent release-candidate audit of aggregate sources and PBIP semantics."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "powerbi/HealthcareIDR"
REPORT = PROJECT / "HealthcareIDR.Report/definition/pages"
MODEL = PROJECT / "HealthcareIDR.SemanticModel/definition"
SOURCE_FILES = {
    "operations": (8, "operations_period.csv"),
    "duration": (8, "duration_audit.csv"),
    "population": (5, "population.csv"),
    "mix": (5, "mix_summary.csv"),
    "coverage": (6, "coverage.csv"),
    "distributions": (6, "distributions.csv"),
    "rates": (7, "rates.csv"),
    "defaults": (7, "default_rates.csv"),
}
PAGE_TABLES = {
    "Publisher overview": {"PublisherTotal"},
    "Observed service mix": {"ServiceMix"},
    "Reimbursement distributions": {"FinancialDistribution", "FinancialCoverage"},
    "Determination outcomes": {"OutcomeRates", "DefaultRatesAll"},
    "Operational performance": {"PublisherTotal", "PublisherCategory", "DurationAudit"},
    "About the data": set(),
}
# Expected visuals per page: (all, data visuals that need alt text).
PAGE_VISUALS = {
    "Publisher overview": (12, 6),
    "Observed service mix": (11, 7),
    "Reimbursement distributions": (5, 3),
    "Determination outcomes": (13, 7),
    "Operational performance": (10, 4),
    "About the data": (9, 0),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def number(value: str) -> Decimal:
    return Decimal(value)


def references(value: object) -> set[str]:
    if isinstance(value, dict):
        found = {value["SourceRef"]["Entity"]} if isinstance(value.get("SourceRef"), dict) else set()
        for child in value.values():
            found |= references(child)
        return found
    if isinstance(value, list):
        found: set[str] = set()
        for child in value:
            found |= references(child)
        return found
    return set()


def check(manifest_path: Path) -> dict[str, object]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    present = {p.relative_to(ROOT).as_posix() for p in PROJECT.rglob("*") if p.is_file() and ".pbi" not in p.parts}
    assert present == set(manifest["artifacts_sha256"]), sorted(present ^ set(manifest["artifacts_sha256"]))
    assert list(manifest["pages"]) == list(PAGE_TABLES), list(manifest["pages"])
    assert len(manifest["source_manifests"]) == 4
    for entry in manifest["source_manifests"].values():
        assert digest(ROOT / entry["path"]) == entry["sha256"]
    for name, expected in manifest["artifacts_sha256"].items():
        assert digest(ROOT / name) == expected, name
    assert not (MODEL / "relationships.tmdl").exists()

    data: dict[str, list[dict[str, str]]] = {}
    for label, (phase, filename) in SOURCE_FILES.items():
        source_manifest = json.loads((ROOT / manifest["source_manifests"][str(phase)]["path"]).read_text(encoding="utf-8"))
        source = ROOT / source_manifest["output_root"] / filename
        expected = source_manifest["output_sha256"].get(filename, source_manifest["output_sha256"].get(filename.removesuffix(".csv")))
        assert expected and digest(source) == expected
        data[label] = read_csv(source)

    operations = data["operations"]
    totals = {r["period"]: r for r in operations if r["scope"] == "total"}
    categories = [r for r in operations if r["scope"] != "total"]
    assert len(totals) == 12 and len(categories) == 24
    for period, total in totals.items():
        parts = [r for r in categories if r["period"] == period]
        assert len(parts) == 2
        for field in ("initiations", "closures", "payment_determinations"):
            assert sum(int(p[field]) for p in parts) == int(total[field])
    for r in operations:
        started = number(r["initiations"])
        expected = number(r["closures"]) / started if started else None
        observed = number(r["closure_to_initiation_throughput"]) if r["closure_to_initiation_throughput"] else None
        assert (expected is None and observed is None) or (expected is not None and abs(expected - observed) < Decimal("1e-12"))

    population = data["population"]
    assert len(population) == 24
    assert sum(int(r["parent_rows"]) for r in population) == 3_484_166
    assert sum(int(r["line_rows"]) for r in population) == 8_338_286
    assert sum(int(r["puf_minus_published"]) for r in population) == -41
    mix = data["mix"]
    grouped: dict[tuple[str, str, str], int] = defaultdict(int)
    for r in mix:
        grouped[r["period"], r["category"], r["dimension"]] += int(r["line_rows"])
    assert len(grouped) == 72
    for r in mix:
        key = (r["period"], r["category"], r["dimension"])
        assert grouped[key] == int(r["denominator_lines"])
    for r in population:
        for dimension in ("service_code", "location_of_service", "line_item_type"):
            assert grouped[r["period"], r["category"], dimension] == int(r["line_rows"])

    distributions = {(r["period"], r["metric"]): r for r in data["distributions"] if r["period"] != "ALL"}
    coverage = {(r["period"], r["metric"]): r for r in data["coverage"] if r["period"] != "ALL"}
    assert len(distributions) == len(coverage) == 20 and distributions.keys() == coverage.keys()
    for key, r in coverage.items():
        assert int(r["eligible_rows"]) == int(distributions[key]["eligible_rows"])
        assert abs(number(r["eligible_rows"]) / number(r["denominator_rows"]) - number(r["coverage"])) <= Decimal("0.00000001")
        assert number(distributions[key]["p25"]) <= number(distributions[key]["median"]) <= number(distributions[key]["p75"])

    rates = [r for r in data["rates"] if r["period"] != "ALL_PERIODS" and r["category"] != "all_categories"]
    assert len(rates) == 24
    for r in rates:
        directional = int(r["provider_parents"]) + int(r["payer_parents"])
        full = directional + sum(int(r[f]) for f in ("split_parents", "missing_or_other_parents", "inconsistent_parents"))
        assert directional == int(r["directional_parents"]) and full == int(r["all_parents"])
        assert abs(Decimal(r["provider_parents"]) / directional - number(r["provider_rate"])) < Decimal("1e-12")
    air = next(r for r in rates if r["period"] == "2023 Q1" and r["category"] == "air_ambulance")
    assert round(number(air["provider_rate"]) * 100, 1) == Decimal("89.3")
    defaults = [r for r in data["defaults"] if r["period"] == "ALL_PERIODS" and r["category"] == "all_categories"]
    assert len(defaults) == 3
    for r in defaults:
        assert int(r["directional_parents"]) == int(r["provider_parents"]) + int(r["payer_parents"])
    duration = data["duration"]
    assert len(duration) == 24 and sum(int(r["parent_rows"]) for r in duration) == 3_484_166
    for r in duration:
        assert r["expected_definition"] == ("2023_2024_definition" if int(r["period"][:4]) < 2025 else "2025_definition")
        assert int(r["conflicting_numeric_parents"]) == int(r["wrong_definition_lines"]) == 0

    page_settings = json.loads((REPORT / "pages.json").read_text(encoding="utf-8"))
    assert page_settings["pageOrder"] == list(manifest["pages"].values())
    assert page_settings["activePageName"] == manifest["pages"]["Publisher overview"], "report must open on Publisher overview"
    visuals = 0
    data_visuals = 0
    for title, page_id in manifest["pages"].items():
        page = REPORT / page_id
        assert json.loads((page / "page.json").read_text(encoding="utf-8"))["displayName"] == title
        items = [json.loads(p.read_text(encoding="utf-8")) for p in page.glob("visuals/*/visual.json")]
        assert sorted(v["position"]["tabOrder"] for v in items) == list(range(len(items)))
        ordered = sorted(items, key=lambda v: v["position"]["tabOrder"])
        assert ordered == sorted(items, key=lambda v: (v["position"]["y"], v["position"]["x"]))
        page_data_visuals = sum(v["visual"]["visualType"] != "textbox" for v in items)
        assert (len(items), page_data_visuals) == PAGE_VISUALS[title], (title, len(items), page_data_visuals)
        for item in items:
            refs = references(item["visual"].get("query", {}))
            assert len(refs) <= 1 and refs.issubset(PAGE_TABLES[title]), (title, item["name"], refs)
            if item["visual"]["visualType"] != "textbox":
                general = item["visual"].get("visualContainerObjects", {}).get("general", [])
                alt = general[0]["properties"]["altText"]["expr"]["Literal"]["Value"]
                assert 10 < len(alt) <= 252 and alt.startswith("'") and alt.endswith("'")
                data_visuals += 1
            visuals += 1
    return {
        "status": "PASS", "pages": len(manifest["pages"]), "files": len(present), "visuals": visuals, "data_visuals_with_alt_text": data_visuals,
        "publisher_starts": sum(int(r["initiations"]) for r in totals.values()),
        "publisher_closures": sum(int(r["closures"]) for r in totals.values()),
        "publisher_decisions": sum(int(r["payment_determinations"]) for r in totals.values()),
        "puf_gap": -41, "mix_partitions": len(grouped), "financial_period_measures": len(coverage),
        "outcome_scopes": len(rates), "duration_scopes": len(duration),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="data/manifests/powerbi_phase9_2026-12-24_v22.json")
    args = parser.parse_args()
    print(json.dumps(check(ROOT / args.manifest), indent=2))


if __name__ == "__main__":
    main()
