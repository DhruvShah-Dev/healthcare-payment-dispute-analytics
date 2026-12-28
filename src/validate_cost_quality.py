"""Check the HealthcareCostQuality PBIP against its recorded files, its sources and its headline numbers.

Run from the repo root:  python -B -m src.validate_cost_quality
After an accepted report change, save a new record (an existing one is never overwritten):
    python -B -m src.validate_cost_quality --record data/manifests/<new-name>.json
The source CSVs are local and not in Git, so the lenses and phase exports must be built first.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from .build_cost_quality_pbip import MEASURES, MODEL, OUT, PAGE_GUIDE, REPORT, ROOT, TABLES, page_ids

DEFAULT = "data/manifests/powerbi_cost_quality_2026-12-28_v3.json"
Rows = list[dict[str, str]]

# Expected per page: (all visuals, data visuals that need alt text, tables used).
PAGES = {
    "overview": (19, 9, {"IdrTotal", "IdrOutcomes", "Readmissions", "PartDMix", "HospitalDRG", "PaymentTiers",
                         "AccessBurden", "StarsMix", "PageGuide"}),
    "idr_activity": (12, 6, {"IdrTotal", "IdrCategory"}),
    "idr_outcomes": (12, 6, {"IdrOutcomes", "IdrOffers"}),
    "readmissions": (12, 6, {"Readmissions"}),
    "part_d": (12, 6, {"PartDMix", "PartDGap"}),
    "nursing": (12, 6, {"NursingQuintile", "NursingOwnership"}),
    "hospital": (12, 6, {"HospitalDRG", "HospitalOwnership"}),
    "payments": (12, 6, {"PaymentTiers", "PaymentSpecialty"}),
    "access": (12, 6, {"AccessBurden", "AccessSize"}),
    "faers": (13, 7, {"FaersSignals"}),
    "stars": (12, 6, {"StarsMix", "StarsGrowth"}),
    "about": (3, 0, set()),
}


def total(rows: Rows, column: str) -> float:
    return sum(float(r[column]) for r in rows if r[column])


def mean(rows: Rows, column: str) -> float:
    values = [float(r[column]) for r in rows if r[column]]
    return sum(values) / len(values)


def pick(rows: Rows, **match: str) -> Rows:
    return [r for r in rows if all(r[k] == v for k, v in match.items())]


def ratios(rows: Rows) -> list[float]:
    return [float(r["excess_readmission_ratio"]) for r in rows if r["excess_readmission_ratio"]]


def star_gap(rows: Rows, star: int) -> float:
    return mean([r for r in rows if r["hospital_overall_rating"] and int(float(r["hospital_overall_rating"])) == star],
                "excess_readmission_ratio") - 1


def latest(rows: Rows) -> Rows:
    return pick(rows, star_year=max((r["star_year"] for r in rows), key=int))


# Every headline card: measure -> (value read in Power BI Desktop on 2026-12-24, rounding allowance, recalculation from the CSV).
# The recalculation is plain Python, written separately from the DAX.
HEADLINES: dict[str, tuple[float, float, Callable[[Rows], float]]] = {
    "IdrTotal.Disputes started": (4.7e6, 5e4, lambda r: total(r, "initiations")),
    "IdrTotal.Disputes closed": (4.5e6, 5e4, lambda r: total(r, "closures")),
    "IdrTotal.Payment decisions": (3.5e6, 5e4, lambda r: total(r, "payment_determinations")),
    "IdrTotal.Closed per started": (0.953, 5e-4, lambda r: total(r, "closures") / total(r, "initiations")),
    "IdrOutcomes.Provider share of clear decisions": (0.858, 5e-4, lambda r: total(r, "provider_parents") / total(r, "directional_parents")),
    "IdrOutcomes.Clear decisions": (3.48e6, 5e3, lambda r: total(r, "directional_parents")),
    "IdrOutcomes.Directional coverage": (0.999, 5e-4, lambda r: total(r, "directional_parents") / total(r, "all_parents")),
    "IdrOffers.Usable offer records": (1.71e6, 5e3, lambda r: total(pick(r, metric="offer_gap_abs_usd"), "eligible_rows")),
    "Readmissions.Results with a ratio": (11_720, 0, lambda r: len(ratios(r))),
    "Readmissions.Share above benchmark": (0.481, 5e-4, lambda r: sum(x > 1 for x in ratios(r)) / len(ratios(r))),
    "Readmissions.1-star difference": (0.048, 5e-4, lambda r: star_gap(r, 1)),
    "Readmissions.5-star difference": (-0.034, 5e-4, lambda r: star_gap(r, 5)),
    "PartDMix.Part D spending": (289e9, 5e8, lambda r: total(r, "spend_2024")),
    "PartDMix.Part D claims": (1.71e9, 5e6, lambda r: total(r, "claims_2024")),
    "PartDMix.Generic share of claims": (0.874, 5e-4, lambda r: total(pick(r, product_type="Generic-labeled"), "claims_2024") / total(r, "claims_2024")),
    "PartDMix.Generic share of spend": (0.127, 5e-4, lambda r: total(pick(r, product_type="Generic-labeled"), "spend_2024") / total(r, "spend_2024")),
    "NursingOwnership.For-profit nurse hours": (3.62, 5e-3, lambda r: mean(pick(r, ownership="For profit"), "median_total_nurse_hprd")),
    "NursingOwnership.Non-profit nurse hours": (4.66, 5e-3, lambda r: mean(pick(r, ownership="Non profit"), "median_total_nurse_hprd")),
    "NursingOwnership.For-profit survey score": (62, 0.5, lambda r: mean(pick(r, ownership="For profit"), "median_health_score")),
    "NursingOwnership.Non-profit survey score": (35, 0.5, lambda r: mean(pick(r, ownership="Non profit"), "median_health_score")),
    "HospitalDRG.Charge spread (P90/P10)": (4.0, 0.05, lambda r: mean(r, "charge_p90_p10")),
    "HospitalDRG.Payment spread (P90/P10)": (1.8, 0.05, lambda r: mean(r, "pay_p90_p10")),
    "HospitalOwnership.For-profit index": (1.37, 5e-3, lambda r: mean(pick(r, ownership="For-profit"), "median_relative_markup")),
    "HospitalOwnership.Non-profit index": (0.80, 5e-3, lambda r: mean(pick(r, ownership="Non-profit"), "median_relative_markup")),
    "PaymentTiers.Prescribers matched": (0.57e6, 5e3, lambda r: total(r, "prescribers")),
    "PaymentTiers.Prescribers with a payment": (0.642, 5e-4, lambda r: total([x for x in r if x["payment_tier"][0] != "0"], "prescribers") / total(r, "prescribers")),
    "PaymentTiers.Brand share, no payments": (0.133, 5e-4, lambda r: mean([x for x in r if x["payment_tier"][0] == "0"], "mean_brand_claim_share")),
    "PaymentTiers.Brand share, $10k+ payments": (0.238, 5e-4, lambda r: mean([x for x in r if x["payment_tier"][0] == "4"], "mean_brand_claim_share")),
    "AccessBurden.Counties covered": (2_956, 0, lambda r: total(r, "counties")),
    "AccessBurden.Residents covered": (317e6, 5e5, lambda r: total(r, "population")),
    "AccessBurden.Lowest-burden quartile": (0.023, 5e-4, lambda r: total(pick(r, burden_quartile="1"), "pop_share_whole_county_hpsa")),
    "AccessBurden.Highest-burden quartile": (0.218, 5e-4, lambda r: total(pick(r, burden_quartile="4"), "pop_share_whole_county_hpsa")),
    "FaersSignals.Drugs screened": (20, 0, lambda r: len({x["drug"] for x in r})),
    "FaersSignals.Signals shown": (58, 0, len),
    "FaersSignals.Highest reporting ratio": (2_423, 0.5, lambda r: max(float(x["prr"]) for x in r)),
    "FaersSignals.Cases": (14_761, 0, lambda r: total(r, "cases_with_term")),
    "StarsMix.Rated contracts, latest year": (515, 0, lambda r: total(latest(r), "contracts")),
    "StarsMix.Share in 4+ stars, latest year": (0.71, 5e-3, lambda r: total([x for x in latest(r) if int(x["bucket"][0]) >= 4], "enrollment_share")),
    "StarsGrowth.4.0 growth, latest year": (0.070, 5e-4, lambda r: mean([x for x in latest(r) if x["bucket"][2:] == "4.0"], "median_log_growth")),
    "StarsGrowth.3.5 growth, latest year": (-0.007, 5e-4, lambda r: mean([x for x in latest(r) if x["bucket"][2:] == "3.5"], "median_log_growth")),
}

# Row filters that the Power Query steps apply, repeated here in Python.
FILTERS: dict[str, Callable[[Rows], Rows]] = {
    "IdrTotal": lambda r: pick(r, scope="total"),
    "IdrCategory": lambda r: [x for x in r if x["scope"] != "total"],
    "IdrOutcomes": lambda r: [x for x in r if x["period"] != "ALL_PERIODS" and x["category"] != "all_categories"],
    "IdrOffers": lambda r: [x for x in r if x["period"] != "ALL"],
    "HospitalDRG": lambda r: sorted(r, key=lambda x: -float(x["discharges"]))[:12],
    "FaersSignals": lambda r: [x for x in r if int(x["rk"]) <= 3],
    "StarsMix": lambda r: [x for x in r if int(x["star_year"]) >= 2025 and x["enrollment_share"]],
}


def text_digest(path: Path) -> str:
    """Hash a report file with LF line endings, so the record also matches on other checkouts."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def report_files() -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): text_digest(p) for p in sorted(OUT.rglob("*"))
            if p.is_file() and ".pbi" not in p.parts and p.suffix != ".md"}


def load_sources() -> tuple[dict[str, Rows], dict[str, dict]]:
    data, record = {}, {}
    for table, (relative, columns, *_) in TABLES.items():
        path = ROOT / relative
        assert path.exists(), f"missing source, build it first: {relative}"
        with path.open(encoding="utf-8", newline="") as handle:
            data[table] = list(csv.DictReader(handle))
        assert data[table] and set(columns) <= set(data[table][0]), f"{table}: missing columns or rows"
        record[relative] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "rows": len(data[table])}
    return data, record


def fields(node: object) -> set[tuple[str, str]]:
    """Every (table, column or measure) that a visual uses."""
    found: set[tuple[str, str]] = set()
    if isinstance(node, dict):
        source = node.get("Expression", {}).get("SourceRef", {}) if isinstance(node.get("Expression"), dict) else {}
        if "Entity" in source and "Property" in node:
            found.add((source["Entity"], node["Property"]))
        for child in node.values():
            found |= fields(child)
    elif isinstance(node, list):
        for child in node:
            found |= fields(child)
    return found


def check_model() -> dict[str, set[str]]:
    """The model matches the build script. Returns the fields of each table."""
    folder = MODEL / "definition" / "tables"
    assert {p.stem for p in folder.glob("*.tmdl")} == set(TABLES) | {"PageGuide"}
    assert not (MODEL / "definition" / "relationships.tmdl").exists(), "tables must stay separate"
    titles = [title for _, title in page_ids()]
    assert [page for _, page, _ in PAGE_GUIDE] == titles[1:-1], "Overview table must use the page tab names"
    guide = (folder / "PageGuide.tmdl").read_text(encoding="utf-8")
    for row in PAGE_GUIDE:
        assert ", ".join(f'"{cell}"' for cell in row) in guide, f"PageGuide: {row[1]}"
    known = {"PageGuide": {"Area", "Page", "Question"}}
    for table, (relative, columns, _, _, added, _) in TABLES.items():
        lines = [x.strip() for x in (folder / f"{table}.tmdl").read_text(encoding="utf-8").splitlines()]
        assert any(relative.replace("/", "\\") in x for x in lines), f"{table}: source path"
        for name, expression, _ in MEASURES.get(table, []):
            assert any(x in lines for x in (f"measure '{name}' = {expression}", f"measure {name} = {expression}")), f"{table}: measure {name}"
        measures = sum(x.startswith("measure ") for x in lines)
        assert measures == len(MEASURES.get(table, [])), f"{table}: {measures} measures"
        known[table] = set(columns) | set(added) | {name for name, *_ in MEASURES.get(table, [])}
    return known


def check_pages(known: dict[str, set[str]]) -> tuple[int, int, set[str]]:
    root = REPORT / "definition" / "pages"
    settings = json.loads((root / "pages.json").read_text(encoding="utf-8"))
    assert settings["pageOrder"] == [p for p, _ in page_ids()] == list(PAGES)
    assert settings["activePageName"] == "overview", "report must open on Overview"
    visuals, data_visuals, cards = 0, 0, set()
    for page_id, title in page_ids():
        page = root / page_id
        assert json.loads((page / "page.json").read_text(encoding="utf-8"))["displayName"] == title, f"{title}: page name"
        items = [json.loads(p.read_text(encoding="utf-8")) for p in page.glob("visuals/*/visual.json")]
        items.sort(key=lambda v: v["position"]["tabOrder"])
        assert [v["position"]["tabOrder"] for v in items] == list(range(len(items))), f"{title}: reading order"
        assert items == sorted(items, key=lambda v: tuple(v["position"][k] for k in ("y", "x", "z"))), f"{title}: reading order"
        used: set[str] = set()
        charts = 0
        for item in items:
            label, visual = f"{title}/{item['name']}", item["visual"]
            refs = fields(visual.get("query", {}))
            unknown = {r for r in refs if r[1] not in known.get(r[0], set())}
            assert not unknown, f"{label}: unknown fields {unknown}"
            assert len({t for t, _ in refs}) <= 1, f"{label}: mixes populations"
            used |= {t for t, _ in refs}
            if visual["visualType"] == "textbox":
                continue
            charts += 1
            assert refs, f"{label}: shows no data"
            general = visual.get("visualContainerObjects", {}).get("general") or [{}]
            alt = general[0].get("properties", {}).get("altText", {}).get("expr", {}).get("Literal", {}).get("Value", "")
            assert len(alt) > 10, f"{label}: alt text"
            if visual["visualType"] in ("card", "cardVisual"):
                cards |= {f"{t}.{name}" for t, name in refs}
        assert (len(items), charts, used) == PAGES[page_id], f"{title}: {len(items)} visuals, {charts} with data, tables {sorted(used)}"
        visuals += len(items)
        data_visuals += charts
    return visuals, data_visuals, cards


def check_headlines(data: dict[str, Rows], cards: set[str]) -> None:
    assert cards == set(HEADLINES), f"cards without an expected value: {sorted(cards ^ set(HEADLINES))}"
    for key, (shown, allowance, recalculate) in HEADLINES.items():
        table = key.split(".", 1)[0]
        value = recalculate(FILTERS.get(table, lambda r: r)(data[table]))
        assert abs(value - shown) <= allowance * 1.000001, f"{key}: report shows {shown}, source gives {value}"


def audit() -> tuple[dict, dict]:
    """All checks that need no saved record. Returns a summary and the source fingerprints."""
    data, sources = load_sources()
    visuals, data_visuals, cards = check_pages(check_model())
    check_headlines(data, cards)
    return {"pages": len(PAGES), "visuals": visuals, "data_visuals_with_alt_text": data_visuals,
            "tables": len(TABLES) + 1, "source_files": len(sources), "headline_measures": len(HEADLINES)}, sources


def check(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files, recorded = report_files(), manifest["artifacts_sha256"]
    changed = sorted(k for k in files.keys() | recorded.keys() if files.get(k) != recorded.get(k))
    assert not changed, f"{len(changed)} report files differ from the record, first: {changed[0]}"
    summary, sources = audit()
    assert sources == manifest["sources"], [k for k in sources if sources[k] != manifest["sources"].get(k)]
    return summary | {"files": len(files), "status": "PASS"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", default=DEFAULT)
    parser.add_argument("--record", help="check the report, then save its file and source hashes here")
    args = parser.parse_args()
    if args.record:
        target = ROOT / args.record
        if target.exists():
            raise FileExistsError(target)
        summary, sources = audit()
        target.write_text(json.dumps({"rules_version": "cost-quality-v1", "summary": summary, "sources": sources,
                                      "artifacts_sha256": report_files()}, indent=2) + "\n", encoding="utf-8")
        args.manifest = args.record
    print(json.dumps(check(ROOT / args.manifest), indent=2))


if __name__ == "__main__":
    main()
