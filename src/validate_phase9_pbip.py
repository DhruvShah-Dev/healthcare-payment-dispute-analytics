"""Validate the accepted Phase 9 PBIP against hashed aggregate exports."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from .build_phase9_pbip import ROOT, PROJECT, REPORT, MODEL, TABLES


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def valid_rows(data: list[dict[str, str]], filters: dict[str, str]) -> list[dict[str, str]]:
    return [r for r in data if all(
        (r[k] != v[1:] if v.startswith("!") else r[k] == v)
        for k, v in filters.items()
    )]


def entities(node: object) -> set[str]:
    result: set[str] = set()
    if isinstance(node, dict):
        if "SourceRef" in node and isinstance(node["SourceRef"], dict):
            result.add(node["SourceRef"].get("Entity", ""))
        for value in node.values():
            result.update(entities(value))
    elif isinstance(node, list):
        for value in node:
            result.update(entities(value))
    return result


def validate(manifest_path: Path) -> dict[str, object]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["rules_version"] == "phase9-v1"
    assert len(manifest["pages"]) == 5
    assert len(set(manifest["pages"].values())) == 5
    for entry in manifest["source_manifests"].values():
        assert digest(ROOT / entry["path"]) == entry["sha256"], entry["path"]
    for relative, expected in manifest["artifacts_sha256"].items():
        assert digest(ROOT / relative) == expected, relative
    assert not (MODEL / "definition" / "relationships.tmdl").exists()

    source_data: dict[str, list[dict[str, str]]] = {}
    for table, (phase, stem, filters, columns) in TABLES.items():
        source_manifest = json.loads((ROOT / manifest["source_manifests"][str(phase)]["path"]).read_text(encoding="utf-8"))
        source_file = ROOT / source_manifest["output_root"] / f"{stem}.csv"
        expected_hash = source_manifest["output_sha256"].get(f"{stem}.csv", source_manifest["output_sha256"].get(stem))
        assert expected_hash and digest(source_file) == expected_hash
        data = valid_rows(rows(source_file), filters)
        assert len(data) == manifest["source_table_rows"][table], table
        assert all(set(columns).issubset(r) for r in data), table
        tmdl = (MODEL / "definition" / "tables" / f"{table}.tmdl").read_text(encoding="utf-8")
        assert f"table {table}" in tmdl and f"\\{stem}.csv" in tmdl, table
        source_data[table] = data

    pages = json.loads((REPORT / "pages" / "pages.json").read_text(encoding="utf-8"))
    assert pages["pageOrder"] == list(manifest["pages"].values())
    mix_page = json.loads((REPORT / "pages" / "service_mix" / "page.json").read_text(encoding="utf-8"))
    protected_targets = {"other_code", "missing_code", "bars_0", "bars_1", "bars_2"}
    disabled_pairs = {(v["source"], v["target"]) for v in mix_page["visualInteractions"]
                      if v["type"] == "NoFilter"}
    assert all((source, target) in disabled_pairs for source in ("bars_0", "bars_1", "bars_2")
               for target in protected_targets if source != target)
    visual_count = 0
    for title, page_id in manifest["pages"].items():
        page = REPORT / "pages" / page_id
        assert json.loads((page / "page.json").read_text(encoding="utf-8"))["displayName"] == title
        for path in (page / "visuals").glob("*/visual.json"):
            visual = json.loads(path.read_text(encoding="utf-8"))
            refs = entities(visual.get("visual", {}).get("query", {}))
            assert len(refs) <= 1 and refs.issubset(TABLES), str(path)
            visual_count += 1
    assert visual_count >= 30

    total = source_data["PublisherTotal"]
    assert len({r["period"] for r in total}) == 12
    assert sum(int(r["initiations"]) for r in total) == 4_702_403
    assert sum(int(r["closures"]) for r in total) == 4_482_968
    assert sum(int(r["payment_determinations"]) for r in total) == 3_484_207
    assert sum(int(r["parent_rows"]) for r in source_data["PUFPopulation"]) == 3_484_166
    assert sum(int(r["puf_minus_published"]) for r in source_data["PUFPopulation"]) == -41
    assert sum(int(r["line_rows"]) for r in source_data["PUFPopulation"]) == 8_338_286
    for r in total + source_data["PublisherCategory"]:
        expected = int(r["closures"]) / int(r["initiations"]) if int(r["initiations"]) else None
        actual = float(r["closure_to_initiation_throughput"]) if r["closure_to_initiation_throughput"] else None
        assert expected is None and actual is None or expected is not None and abs(expected - actual) < 1e-12
    for r in source_data["OutcomeRates"]:
        directional = int(r["provider_parents"]) + int(r["payer_parents"])
        assert directional == int(r["directional_parents"])
        assert abs(int(r["provider_parents"]) / directional - float(r["provider_rate"])) < 1e-12
    for r in source_data["FinancialDistribution"]:
        assert r["period"] != "ALL" and r["metric"] in ("offer_gap_abs_usd", "prevailing_to_qpa_ratio")
        assert float(r["p25"]) <= float(r["median"]) <= float(r["p75"])
    financial = {(r["period"], r["metric"]): r for r in source_data["FinancialDistribution"]}
    coverage = {(r["period"], r["metric"]): r for r in source_data["FinancialCoverage"]}
    assert len(financial) == len(coverage) == 20 and financial.keys() == coverage.keys()
    for key, r in coverage.items():
        eligible = int(r["eligible_rows"])
        reviewed = int(r["denominator_rows"])
        assert reviewed > 0 and 0 <= eligible <= reviewed
        assert eligible == int(financial[key]["eligible_rows"])
        assert abs(eligible / reviewed - float(r["coverage"])) < 1e-7
    mix_totals: dict[tuple[str, str, str], int] = defaultdict(int)
    for r in source_data["ServiceMix"]:
        assert r["bucket_kind"] in ("recorded", "other_recorded", "missing_or_marked")
        key = (r["period"], r["category"], r["dimension"])
        mix_totals[key] += int(r["line_rows"])
        assert int(r["denominator_lines"]) > 0
    for r in source_data["ServiceMix"]:
        key = (r["period"], r["category"], r["dimension"])
        assert mix_totals[key] == int(r["denominator_lines"])
    assert len(mix_totals) == 72
    assert sum(int(r["line_rows"]) for r in source_data["ServiceMix"]
               if r["dimension"] == "service_code" and r["bucket_kind"] == "other_recorded") == 4_482_178
    assert sum(int(r["line_rows"]) for r in source_data["ServiceMix"]
               if r["dimension"] == "service_code" and r["bucket_kind"] == "missing_or_marked") == 114
    eras = defaultdict(set)
    for r in source_data["DurationAudit"]:
        eras[r["period"][:4]].add(r["expected_definition"])
        assert int(r["conflicting_numeric_parents"]) == 0
        assert int(r["wrong_definition_lines"]) == 0
    assert len(set.union(*eras.values())) == 2
    assert all(len(values) == 1 for values in eras.values())
    return {"pages": len(manifest["pages"]), "visuals": visual_count,
            "tables": len(TABLES), "source_rows": manifest["source_table_rows"],
            "publisher_initiations": 4_702_403, "publisher_closures": 4_482_968,
            "publisher_determinations": 3_484_207, "puf_parents": 3_484_166,
            "puf_lines": 8_338_286, "puf_gap": -41, "status": "PASS"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="data/manifests/powerbi_phase9_2026-12-12_v18.json")
    args = parser.parse_args()
    print(json.dumps(validate(ROOT / args.manifest), indent=2))


if __name__ == "__main__":
    main()
