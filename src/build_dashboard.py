"""Build the standalone Federal IDR dashboard (dashboard/index.html).

Reads only the accepted Phase 5-8 aggregate CSVs (SHA-256 checked against their
accepted manifests), reshapes them into one compact JSON payload, and injects it
into dashboard/template.html. No raw PUF rows are read or embedded. No metric is
recomputed with new methodology: every number shown is an accepted export value
or a plain sum/ratio of accepted counts (documented inline).

    python -B -m src.build_dashboard
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (export, accepted manifest)
INPUTS = {
    "ops": ("reports/phase8_2026-12-10_v3/operations_period.csv", "data/manifests/operations_phase8_2026-12-10_v3.json"),
    "duration": ("reports/phase8_2026-12-10_v3/duration_audit.csv", "data/manifests/operations_phase8_2026-12-10_v3.json"),
    "population": ("reports/phase5_2026-12-10_v2/population.csv", "data/manifests/eda_phase5_2026-12-10_v2.json"),
    "dims": ("reports/phase5_2026-12-10_v2/dimension_counts.csv", "data/manifests/eda_phase5_2026-12-10_v2.json"),
    "rates": ("reports/phase7_2026-12-10_v2/rates.csv", "data/manifests/outcomes_phase7_2026-12-10_v2.json"),
    "defaults": ("reports/phase7_2026-12-10_v2/default_rates.csv", "data/manifests/outcomes_phase7_2026-12-10_v2.json"),
    "dist": ("reports/phase6_2026-12-10_v2/distributions.csv", "data/manifests/financial_phase6_2026-12-10_v2.json"),
    "coverage": ("reports/phase6_2026-12-10_v2/coverage.csv", "data/manifests/financial_phase6_2026-12-10_v2.json"),
}
CATS = {"emergency_nonemergency": "emerg", "air_ambulance": "air"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_and_read(key: str) -> tuple[list[dict], str]:
    rel, manifest_rel = INPUTS[key]
    path = ROOT / rel
    if not path.is_file():
        raise FileNotFoundError(f"Accepted aggregate missing: {rel} (reports/ is local-only)")
    manifest = json.loads((ROOT / manifest_rel).read_text(encoding="utf-8"))
    hashes = manifest["output_sha256"]
    expected = hashes.get(path.name, hashes.get(path.stem))
    if expected is None:
        raise KeyError(f"No accepted hash for {rel}")
    digest = sha(path)
    if digest != expected:
        raise ValueError(f"Accepted SHA-256 mismatch: {rel}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh)), digest


def num(v):
    if v in ("", None):
        return None
    f = float(v)
    return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f


def build() -> dict:
    data, hashes = {}, {}
    for key in INPUTS:
        data[key], hashes[INPUTS[key][0]] = verify_and_read(key)

    periods = sorted({r["period"] for r in data["ops"]})

    # 1. Publisher flows ---------------------------------------------------
    flows = {}
    for r in data["ops"]:
        flows.setdefault(r["scope"], {})[r["period"]] = [
            num(r["initiations"]), num(r["closures"]), num(r["payment_determinations"])]
    flows = {s: [v[p] for p in periods] for s, v in flows.items()}

    # 2. Outcomes ----------------------------------------------------------
    outcomes = {}
    for r in data["rates"]:
        scope = {"emergency_nonemergency": "emerg", "air_ambulance": "air"}.get(r["category"], "all")
        if r["period"] == "ALL_PERIODS":
            outcomes.setdefault(scope, {})["pooled"] = {
                k: num(r[k]) for k in ("all_parents", "provider_parents", "payer_parents", "split_parents",
                                       "missing_or_other_parents", "directional_parents", "directional_coverage")}
        else:
            outcomes.setdefault(scope, {}).setdefault("q", {})[r["period"]] = [
                num(r["all_parents"]), num(r["provider_parents"]), num(r["payer_parents"]),
                num(r["split_parents"]), num(r["missing_or_other_parents"])]
    # No publisher "all" row per quarter in rates.csv for the quarter series: sum categories (disjoint populations).
    allq = {}
    for p in periods:
        a, b = outcomes["emerg"]["q"][p], outcomes["air"]["q"][p]
        allq[p] = [x + y for x, y in zip(a, b)]
    outcomes["all"]["q"] = allq
    outcomes = {s: {"pooled": v["pooled"], "q": [v["q"][p] for p in periods]} for s, v in outcomes.items()}

    # Default-decision strata, pooled over all quarters (sum of accepted counts)
    dstrata = {}
    for r in data["defaults"]:
        scope = CATS.get(r["category"])
        if not scope:
            continue
        for sc in (scope, "all"):
            d = dstrata.setdefault(sc, {}).setdefault(r["default_status"], [0, 0, 0])
            d[0] += num(r["all_parents"]); d[1] += num(r["provider_parents"]); d[2] += num(r["payer_parents"])

    # 3. Reimbursement -----------------------------------------------------
    fin = defaultdict(dict)
    for r in data["dist"]:
        fin[r["metric"]][r["period"]] = {k: num(r[k]) for k in ("eligible_rows", "p25", "median", "p75", "p90", "p95")}
    cov = defaultdict(dict)
    for r in data["coverage"]:
        cov[r["metric"]][r["period"]] = [num(r["eligible_rows"]), num(r["denominator_rows"])]
    fperiods = [p for p in periods if p in fin["offer_gap_abs_usd"]]
    finance = {
        "periods": fperiods,
        "gap": [fin["offer_gap_abs_usd"][p] for p in fperiods],
        "ratio": [fin["prevailing_to_qpa_ratio"][p] for p in fperiods],
        "gap_all": fin["offer_gap_abs_usd"]["ALL"],
        "ratio_all": fin["prevailing_to_qpa_ratio"]["ALL"],
        "cov_gap": [cov["offer_gap_abs_usd"][p] for p in fperiods],
        "cov_ratio": [cov["prevailing_to_qpa_ratio"][p] for p in fperiods],
    }

    # 4. Service mix (line-item composition; sum of quarter rows, as in EDA_FINDINGS) --
    lines = defaultdict(int)
    for r in data["population"]:
        lines[CATS[r["category"]]] += num(r["line_rows"])
    mix = {c: {"lines": lines[c]} for c in lines}
    tot = defaultdict(int)
    for r in data["dims"]:
        tot[(CATS[r["category"]], r["dimension"], r["value"])] += num(r["line_rows"])
    for c in mix:
        for dim, key, n in (("service_code", "codes", 10), ("location_of_service", "locations", 10),
                            ("line_item_type", "types", 10)):
            items = sorted(((v, k[2]) for k, v in tot.items() if k[0] == c and k[1] == dim), reverse=True)[:n]
            mix[c][key] = [[name, count] for count, name in items]

    # 5. Data integrity & duration definitions ------------------------------
    gaps = [[r["period"], CATS[r["category"]], num(r["line_rows"]), num(r["parent_rows"]),
             num(r["published_determinations"]), num(r["puf_minus_published"])] for r in data["population"]]
    dur = defaultdict(lambda: [0, 0])
    for r in data["duration"]:
        d = dur[r["expected_definition"]]
        d[0] += num(r["parent_rows"]); d[1] += num(r["line_rows"])
    duration = {k: v for k, v in dur.items()}

    return {
        "periods": periods,
        "flows": flows,
        "outcomes": outcomes,
        "default_strata": dstrata,
        "finance": finance,
        "mix": mix,
        "gaps": gaps,
        "duration": duration,
        "sources": hashes,
    }


def main() -> None:
    payload = build()
    template = (ROOT / "dashboard" / "template.html").read_text(encoding="utf-8")
    marker = "/*__DATA__*/null"
    if marker not in template:
        raise ValueError("template.html missing data marker")
    out = ROOT / "dashboard" / "index.html"
    out.write_text(template.replace(marker, json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes); {len(payload['sources'])} accepted inputs verified")


if __name__ == "__main__":
    main()
