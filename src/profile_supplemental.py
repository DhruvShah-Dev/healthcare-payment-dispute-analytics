"""Audit cells and table headings in CMS supplemental aggregate workbooks."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

from .acquire import validate_inventory
from .profile_sources import TOKEN_VALUES, empty, value_text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=Path("data/manifests/source_inventory_2026-12-09.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/acquisition_log_2026-12-09.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/supplemental_profile_2026-12-09.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    sources = [x for x in validate_inventory(inventory) if x["category"] == "supplemental_tables"]
    records = {x["source_id"]: x for x in (json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip())}
    results = []
    for source in sorted(sources, key=lambda x: x["reporting_period"]):
        record = records[source["source_id"]]
        path = Path(record["local_relative_path"])
        if path.stat().st_size != record["byte_size"]:
            raise ValueError(f"Raw size changed: {path}")
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        tabs = []
        try:
            for sheet in workbook.worksheets:
                columns: list[dict] = []
                titles = []
                rows = 0
                nonempty = 0
                for index, row in enumerate(sheet.values, 1):
                    rows += 1
                    nonempty += any(not empty(value) for value in row)
                    if row and isinstance(row[0], str) and row[0].strip().startswith("Table "):
                        titles.append({"row": index, "title": value_text(row[0])})
                    for col, value in enumerate(row):
                        while len(columns) <= col:
                            columns.append({"blank": 0, "types": Counter(), "tokens": Counter()})
                        if empty(value):
                            columns[col]["blank"] += 1
                        elif value_text(value).upper() in TOKEN_VALUES:
                            columns[col]["tokens"][value_text(value).upper()] += 1
                        else:
                            columns[col]["types"][type(value).__name__] += 1
                tabs.append({"tab": sheet.title, "physical_rows": rows,
                             "nonempty_rows": nonempty, "columns": columns, "table_titles": titles})
        finally:
            workbook.close()
        results.append({"source_id": source["source_id"], "period": source["reporting_period"],
                        "raw_sha256": record["sha256"], "tabs": tabs})
        print(f"{source['reporting_period']}: {len(tabs)} tabs", flush=True)
    payload = {"profiled_utc": datetime.now(timezone.utc).isoformat(),
               "inventory": args.inventory.as_posix(), "manifest": args.manifest.as_posix(),
               "sources": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draft = args.output.with_suffix(args.output.suffix + ".tmp")
    draft.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    draft.replace(args.output)
    print(f"Profiled {len(results)} supplemental workbooks -> {args.output}")


if __name__ == "__main__":
    main()
