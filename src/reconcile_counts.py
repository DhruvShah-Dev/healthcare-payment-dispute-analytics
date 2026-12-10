"""Compare source-defined supplemental totals with PUF profile populations."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import openpyxl


def integer(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError(f"Unexpected boolean total: {value}")
    return int(str(value).replace(",", ""))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/acquisition_log_2026-12-09.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/count_reconciliation_2026-12-09.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    records = {x["source_id"]: x for x in (json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip())}
    by_period = {source["period"]: source for source in profile["sources"] if source["category"] == "puf"}
    rows = []
    for source in sorted((x for x in profile["sources"] if x["category"] == "supplemental_tables"), key=lambda x:x["period"]):
        record = records[source["source_id"]]
        workbook = openpyxl.load_workbook(record["local_relative_path"], read_only=True, data_only=True)
        try:
            found = {}
            for row_number, row in enumerate(workbook["Summary Tables"].values, 1):
                if not row:
                    continue
                name = str(row[0]).strip() if row[0] is not None else ""
                if name in {"Payment Determination Reached", "Total Closed Disputes", "Total Federal IDR disputes initiated"} and len(row) >= 4 and row[3] is not None:
                    found[name] = {"row": row_number, "emergency_nonemergency": integer(row[1]),
                                   "air_ambulance": integer(row[2]), "total": integer(row[3])}
            if len(found) != 3:
                raise ValueError(f"Expected three published totals for {source['period']}; found {list(found)}")
        finally:
            workbook.close()
        puf = by_period[source["period"]]
        tabs = {tab["family"]: tab for tab in puf["tabs"] if tab["kind"].startswith("puf_")}
        detail_counts = {family: tabs[family]["key_stats"]["distinct_disputes"]
                         for family in ("emergency_nonemergency", "air_ambulance")}
        detail_rows = sum(tabs[family]["row_count"] for family in detail_counts)
        comparisons = {family: {
            "published_determinations": found["Payment Determination Reached"][family],
            "puf_distinct_disputes": detail_counts[family],
            "puf_minus_published": detail_counts[family] - found["Payment Determination Reached"][family],
        } for family in detail_counts}
        rows.append({"period": source["period"], "supplemental_source_id": source["source_id"],
                     "puf_source_id": puf["source_id"], "published": found,
                     "comparisons": comparisons, "puf_detail_rows": detail_rows,
                     "puf_qpa_rows": tabs["qpa_and_offers"]["row_count"],
                     "qpa_minus_detail_rows": tabs["qpa_and_offers"]["row_count"] - detail_rows})
        print(f"{source['period']}: {comparisons}", flush=True)
    payload = {"checked_utc": datetime.now(timezone.utc).isoformat(),
               "profile": args.profile.as_posix(), "method": "published Summary Tables rows selected by exact label; PUF distinct Dispute Number counted within each service-detail tab",
               "rows": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draft = args.output.with_suffix(args.output.suffix + ".tmp")
    draft.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    draft.replace(args.output)
    print(f"Reconciled {len(rows)} quarters -> {args.output}")


if __name__ == "__main__":
    main()
