"""Record read-only HTTP HEAD checks for inventoried CMS sources."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from .acquire import DEFAULT_INVENTORY, validate_inventory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--output", type=Path, default=Path("data/manifests/head_probe.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Probe file exists: {args.output}; use a new output path to retain earlier evidence")
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    sources = validate_inventory(inventory)
    results = []
    for source in sources:
        entry = {"source_id": source["source_id"], "url": source["direct_url"], "checked_utc": datetime.now(timezone.utc).isoformat()}
        try:
            request = Request(source["direct_url"], method="HEAD", headers={"User-Agent": "healthcare-idr-source-probe/1.0"})
            with urlopen(request, timeout=30) as response:
                entry.update({
                    "status": response.status,
                    "content_type": response.headers.get_content_type(),
                    "content_length": int(response.headers["Content-Length"]) if response.headers.get("Content-Length") else None,
                    "final_url": response.url,
                })
        except Exception as error:
            entry.update({"status": "error", "error": f"{type(error).__name__}: {error}"})
        results.append(entry)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"inventory_date_utc": inventory["inventory_date_utc"], "results": results}, indent=2) + "\n", encoding="utf-8")
    ok = sum(result["status"] == 200 for result in results)
    print(f"HEAD: {ok}/{len(results)} HTTP 200 -> {args.output}")
    if ok != len(results):
        raise SystemExit("Some source links did not pass HEAD checks; see probe record")


if __name__ == "__main__":
    main()
