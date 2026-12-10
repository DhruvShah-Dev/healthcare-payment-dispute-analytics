"""Quantify monetary-field feasibility in the QPA and Offers PUF group."""

from __future__ import annotations

import argparse
import csv
import io
import json
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

from .profile_sources import family, parse_number, value_text

AMOUNTS = ("QPA", "Provider/Facility Offer", "Health Plan/Issuer Offer",
           "Prevailing Offer", "Initial Payment Amount", "Cost-Sharing Amount")


def profile_rows(rows) -> dict:
    iterator = iter(rows)
    headers = [value_text(value) for value in next(iterator)]
    columns = {name: headers.index(name) for name in AMOUNTS if name in headers}
    line_idx = headers.index("Dispute Line Item Type") if "Dispute Line Item Type" in headers else None
    counts = {name: Counter() for name in columns}
    line_types: Counter[str] = Counter()
    total = pair = comparable = 0
    for row in iterator:
        if not any(value_text(value) for value in row):
            continue
        total += 1
        numbers = {}
        for name, index in columns.items():
            value = row[index] if index < len(row) else None
            number = parse_number(value)
            numbers[name] = number
            if number is None:
                counts[name]["not_numeric"] += 1
            else:
                counts[name]["numeric"] += 1
                if number < 0:
                    counts[name]["negative"] += 1
                elif number == 0:
                    counts[name]["zero"] += 1
                elif number < 1:
                    counts[name]["positive_under_one"] += 1
                if number > 1_000_000:
                    counts[name]["above_one_million"] += 1
        if line_idx is not None:
            line_types[value_text(row[line_idx] if line_idx < len(row) else None)] += 1
        offers = numbers.get("Provider/Facility Offer") is not None and numbers.get("Health Plan/Issuer Offer") is not None
        pair += offers
        comparable += offers and numbers.get("QPA") is not None and numbers["QPA"] > 0 and numbers.get("Prevailing Offer") is not None
    return {"rows": total, "available_amount_fields": list(columns),
            "field_counts": {name: dict(counter) for name, counter in counts.items()},
            "line_item_types": dict(line_types) if line_idx is not None else None,
            "both_offers_numeric": pair,
            "both_offers_prevailing_numeric_and_positive_qpa": comparable,
            "note": "Syntactic same-row coverage only; QPA reliability and additive eligibility are not established."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/amount_feasibility_2026-12-09.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    results = []
    for source in sorted((x for x in profile["sources"] if x["category"] == "puf"), key=lambda x:x["period"]):
        path = Path(source["path"])
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                member = next(name for name in archive.namelist() if name.lower().endswith(".csv") and family(name) == "qpa_and_offers")
                with archive.open(member) as binary:
                    rows = csv.reader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
                    result = profile_rows(rows)
        else:
            workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
            try:
                sheet = next(sheet for sheet in workbook.worksheets if family(sheet.title) == "qpa_and_offers")
                result = profile_rows(sheet.values)
            finally:
                workbook.close()
        result.update({"period": source["period"], "source_id": source["source_id"],
                       "raw_sha256": source["raw_sha256"]})
        results.append(result)
        print(f"{source['period']}: {result['rows']} QPA/offer rows", flush=True)
    payload = {"checked_utc": datetime.now(timezone.utc).isoformat(),
               "profile": args.profile.as_posix(), "sources": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draft = args.output.with_suffix(args.output.suffix + ".tmp")
    draft.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    draft.replace(args.output)
    print(f"Profiled monetary feasibility for {len(results)} quarters -> {args.output}")


if __name__ == "__main__":
    main()
