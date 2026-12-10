"""Render the human-readable source register from the versioned JSON inventory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .acquire import DEFAULT_INVENTORY, validate_inventory


def render(inventory: dict, records: dict[str, dict] | None = None, manifest_name: str | None = None) -> str:
    sources = validate_inventory(inventory)
    records = records or {}
    acquired = set(records) == {source["source_id"] for source in sources} and all(record["download_status"] in {"verified", "already_present"} for record in records.values())
    lines = [
        "# Source register",
        "",
        "**State:** All listed source bytes acquired and independently verified." if acquired else "**State:** Official portal links inventoried; acquisition or verification incomplete.",
        f"**Portal:** {inventory['portal_url']}",
        f"**Inventory retrieval (UTC):** {inventory['inventory_date_utc']}",
        "**Machine inventory:** Versioned JSON inventory under `data/manifests/`.",
        f"**Acquisition log:** [`{manifest_name}`](../data/manifests/{manifest_name})." if manifest_name else "**Acquisition log:** Not supplied to renderer.",
        "",
        "An 'as of' date is a CMS listing label, not a verified publication date. The PUF and supplemental-table entries cover all 12 logical quarters. Additional revisions discovered later must receive separate inventory records.",
        "",
        "| Scope | Category | Period | CMS listing / direct link | As of | Status |",
        "|---|---|---|---|---|---|",
    ]
    for source in sources:
        label = source["label"].replace("|", "\\|")
        period = source.get("reporting_period") or "—"
        as_of = source.get("as_of_date") or "not stated"
        status = records.get(source["source_id"], {}).get("download_status", "listed, not acquired")
        lines.append(f"| {source['scope']} | {source['category']} | {period} | [{label}]({source['direct_url']}) | {as_of} | {status} |")
    lines += [
        "",
        "## Required acquisition record",
        "",
        "For each successful or failed acquisition, record source ID, publisher, landing/direct URLs, publication or revision date when verified, retrieval UTC time, reporting period and date basis, original filename, media type, byte size, SHA-256, archive members, documentation version, access terms, local relative path, download status, and notes. Record HTTP errors and missing periods. Unknown values remain null, never inferred from a filename.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--output", type=Path, default=Path("docs/SOURCE_REGISTER.md"))
    parser.add_argument("--manifest", type=Path, help="Acquisition JSON Lines log used for source statuses")
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    records = None
    if args.manifest:
        records = {record["source_id"]: record for record in (json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip())}
    args.output.write_text(render(inventory, records, args.manifest.name if args.manifest else None), encoding="utf-8")
    print(f"Rendered {len(inventory['sources'])} entries -> {args.output}")


if __name__ == "__main__":
    main()
