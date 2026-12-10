"""Write a new model manifest with repository-relative SQL paths, retaining evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from .model_phase4 import MODEL_NAMES, SQL_ROOT


NOTE = ("Metadata-only revision of v2: SQL paths are repository-relative; "
        "Parquet outputs and SQL hashes are unchanged.")


def normalize(source: Path, output: Path) -> None:
    if output.exists():
        raise FileExistsError(output)
    payload = json.loads(source.read_text(encoding="utf-8"))
    if set(payload["files"]) != set(MODEL_NAMES) or payload["rules_version"] != "phase4-v2":
        raise ValueError("Unexpected source model manifest")
    for name, entry in payload["files"].items():
        sql = SQL_ROOT / f"{name}.sql"
        if hashlib.sha256(sql.read_bytes()).hexdigest() != entry["sql_sha256"]:
            raise ValueError(f"SQL hash mismatch: {name}")
        entry["sql_path"] = f"sql/phase4/{name}.sql"
    payload["manifest_note"] = NOTE
    output.parent.mkdir(parents=True, exist_ok=True)
    draft = output.with_suffix(output.suffix + ".tmp")
    try:
        draft.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(draft, output)
    except Exception:
        draft.unlink(missing_ok=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    normalize(args.input, args.output)
    print(f"NORMALIZED: {args.output}")


if __name__ == "__main__":
    main()
