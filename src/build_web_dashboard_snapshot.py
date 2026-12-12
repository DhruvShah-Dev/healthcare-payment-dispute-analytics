"""Create the reviewed, aggregate-only snapshot for the local web dashboard."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_ID = "dashboard:4ba4c7d8-3e35-4ca4-9b80-f960537622df"
INPUTS = {
    "publisher": "reports/phase8_2026-12-10_v3/operations_period.csv",
    "service_mix": "reports/phase5_2026-12-10_v2/mix_summary.csv",
    "outcomes": "reports/phase7_2026-12-10_v2/rates.csv",
    "financial": "reports/phase6_2026-12-10_v2/distributions.csv",
    "coverage": "reports/phase6_2026-12-10_v2/coverage.csv",
}
ACCEPTED_MANIFESTS = {
    "publisher": "data/manifests/operations_phase8_2026-12-10_v3.json",
    "service_mix": "data/manifests/eda_phase5_2026-12-10_v2.json",
    "outcomes": "data/manifests/outcomes_phase7_2026-12-10_v2.json",
    "financial": "data/manifests/financial_phase6_2026-12-10_v2.json",
    "coverage": "data/manifests/financial_phase6_2026-12-10_v2.json",
}


def verify_accepted() -> None:
    for name, relative_path in INPUTS.items():
        path = ROOT / relative_path
        manifest_path = ROOT / ACCEPTED_MANIFESTS[name]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        output_hashes = manifest["output_sha256"]
        expected = output_hashes.get(path.name, output_hashes.get(path.stem))
        if expected is None:
            raise KeyError(f"No accepted hash for {relative_path}")
        observed = hashlib.sha256(path.read_bytes()).hexdigest()
        if observed != expected:
            raise ValueError(f"Accepted SHA-256 mismatch: {relative_path}")


def read_rows(relative_path: str) -> list[dict]:
    path = ROOT / relative_path
    if not path.is_file():
        raise FileNotFoundError(f"Accepted aggregate missing: {relative_path}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError(f"Accepted aggregate is empty: {relative_path}")
    return [{key: numeric(value) for key, value in row.items()} for row in rows]


def numeric(value: str):
    if value == "":
        return None
    try:
        return float(value) if any(mark in value for mark in (".", "e", "E")) else int(value)
    except ValueError:
        return value


def source(relative_path: str, label: str, definition: str, caveat: str) -> dict:
    path = ROOT / relative_path
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "label": label,
        "files": [relative_path],
        "filters": ["Selected CMS portal snapshot, 2023 Q1–2025 Q4", caveat],
        "evidenceFlow": [
            {"title": "Accepted export", "detail": relative_path},
            {"title": "SHA-256", "detail": digest},
        ],
        "metricDefinitions": [{"label": label, "definition": definition, "sourceLineage": [{"files": [relative_path]}]}],
    }


def build() -> dict:
    verify_accepted()
    rows = {name: read_rows(path) for name, path in INPUTS.items()}
    return {
        "id": APP_ID,
        "surface": "dashboard",
        "title": "Federal IDR | Payment disputes",
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "reviewed",
        "buildStatus": "complete",
        "filters": [],
        "exportPreferences": {"selected": None, "destinations": []},
        "queries": {
            "publisher": {"rows": rows["publisher"], "source": source(INPUTS["publisher"], "Published dispute counts", "CMS reported quarterly initiations, closures, and payment determinations by scope. Total overlaps the two categories.", "Period flows; closures can come from earlier initiation cohorts.")},
            "service_mix": {"rows": rows["service_mix"], "source": source(INPUTS["service_mix"], "Observed service lines", "Counts of PUF service-detail lines by period, category, dimension, and bucket. Each dimension is a separate accounting of the same lines.", "Service-line counts are not dispute counts; the top-code export includes an Other bucket.")},
            "outcomes": {"rows": rows["outcomes"], "source": source(INPUTS["outcomes"], "Provider selection share", "Provider-favoring parent observations divided by provider- plus payer-favoring parent observations. Split and missing outcomes remain outside this directional denominator.", "Period/category parent observations; no financial population join.")},
            "financial": {"rows": rows["financial"], "source": source(INPUTS["financial"], "Single-item reimbursement distributions", "Quarterly row-level quantiles for absolute submitted-offer gap in USD and selected offer to recorded QPA ratio.", "Single-item QPA/offers rows only, 2023 Q3–2025 Q4. Medians are not additive or poolable across quarters.")},
            "coverage": {"rows": rows["coverage"], "source": source(INPUTS["coverage"], "Comparable-row coverage", "Eligible rows divided by Single-item rows for each measure and quarter.", "The two measures have different eligibility rules and denominators.")},
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    snapshot = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}: " + ", ".join(f"{key}={len(item['rows'])}" for key, item in snapshot["queries"].items()))


if __name__ == "__main__":
    main()
