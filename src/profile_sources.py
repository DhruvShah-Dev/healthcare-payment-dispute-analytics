"""Profile archived CMS core sources without changing their raw bytes.

The JSON output contains aggregate diagnostics only. Temporary key and row-hash
files are created under ignored data/tmp and removed after each run.
"""

from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import io
import json
import math
import re
import tempfile
import zipfile
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Iterator

import duckdb
import openpyxl

from .acquire import validate_inventory

TOKEN_VALUES = {"REDACTED", "N/A", "N/R", "NA", "NR", "+", "^", "*", "SUPPRESSED", "NOT REPORTED", "NOT AVAILABLE"}
CATEGORY_FIELDS = {
    "Payment Determination Outcome", "Default Decision", "Type of Dispute",
    "Dispute Line Item Type", "Offer Selected from Provider or Issuer",
    "Initiating Party", "Type of Service Code",
}
NUMERIC_NAMES = {
    "QPA", "Provider/Facility Offer", "Health Plan/Issuer Offer",
    "Prevailing Offer", "Initial Payment Amount", "Cost-Sharing Amount",
    "IDRE Compensation", "Length of Time to Make Determination",
}


def family(name: str) -> str:
    value = re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()
    if "qpa and offers" in value:
        return "qpa_and_offers"
    if "air ambulance" in value:
        return "air_ambulance"
    if "emergency" in value and "non" in value:
        return "emergency_nonemergency"
    return "other"


def value_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def empty(value: object) -> bool:
    return value is None or value_text(value) == ""


def numeric_field(name: str) -> bool:
    return name in NUMERIC_NAMES or "Percent of" in name or "% of" in name


def parse_number(value: object) -> float | None:
    if empty(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
    else:
        text = value_text(value).replace(",", "").replace("$", "").replace("%", "")
        try:
            number = float(text)
        except ValueError:
            return None
    return number if math.isfinite(number) else None


def canonical_row(values: tuple | list) -> bytes:
    return json.dumps([value_text(value) for value in values], ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def display_row(values: tuple | list) -> list[str]:
    """Trim spreadsheet formatting-only blank columns for CSV/XLSX comparison."""
    result = [value.date().isoformat() if isinstance(value, datetime) and value.time() == time.min
              else value_text(value) for value in values]
    while result and result[-1] == "":
        result.pop()
    return result


class FieldStats:
    def __init__(self, name: str) -> None:
        self.name = name
        self.blank = 0
        self.tokens: Counter[str] = Counter()
        self.types: Counter[str] = Counter()
        self.invalid_numeric = 0
        self.numeric_count = 0
        self.numeric_min: float | None = None
        self.numeric_max: float | None = None
        self.categories: Counter[str] | None = Counter() if name in CATEGORY_FIELDS else None
        self.date_min: str | None = None
        self.date_max: str | None = None
        self.invalid_date = 0

    def add(self, value: object) -> None:
        if empty(value):
            self.blank += 1
            return
        text = value_text(value)
        token = text.upper()
        if token in TOKEN_VALUES:
            self.tokens[token] += 1
            return
        self.types[type(value).__name__] += 1
        if self.categories is not None:
            self.categories[text] += 1
        if numeric_field(self.name):
            number = parse_number(value)
            if number is None:
                self.invalid_numeric += 1
            else:
                self.numeric_count += 1
                self.numeric_min = number if self.numeric_min is None else min(self.numeric_min, number)
                self.numeric_max = number if self.numeric_max is None else max(self.numeric_max, number)
        if self.name == "Date of Initiation":
            try:
                parsed = value.date() if isinstance(value, datetime) else date.fromisoformat(text[:10])
                iso = parsed.isoformat()
                self.date_min = iso if self.date_min is None else min(self.date_min, iso)
                self.date_max = iso if self.date_max is None else max(self.date_max, iso)
            except ValueError:
                self.invalid_date += 1

    def result(self) -> dict:
        return {
            "name": self.name, "blank": self.blank, "tokens": dict(self.tokens),
            "observed_python_types": dict(self.types), "invalid_numeric": self.invalid_numeric,
            "numeric_count": self.numeric_count, "numeric_min": self.numeric_min,
            "numeric_max": self.numeric_max, "date_min": self.date_min,
            "date_max": self.date_max, "invalid_date": self.invalid_date,
            "categories": dict(self.categories) if self.categories is not None else None,
        }


def profile_rows(rows: Iterator[tuple | list], *, source_id: str, period: str,
                 tab: str, kind: str, con: duckdb.DuckDBPyConnection,
                 temporary: Path) -> dict:
    iterator = iter(rows)
    try:
        header_raw = tuple(next(iterator))
    except StopIteration:
        return {"source_id": source_id, "period": period, "tab": tab,
                "kind": kind, "row_count": 0, "error": "empty tab"}
    headers = [value_text(x) or f"unnamed_column_{i + 1}" for i, x in enumerate(header_raw)]
    stats = [FieldStats(name) for name in headers]
    dli_idx = headers.index("DLI Number") if "DLI Number" in headers else None
    dispute_idx = headers.index("Dispute Number") if "Dispute Number" in headers else None
    hash_path = temporary / "hashes.csv"
    key_path = temporary / "keys.csv"
    rows_seen = blank_rows = short_rows = long_rows = 0
    with hash_path.open("w", newline="", encoding="utf-8") as hash_file, \
         key_path.open("w", newline="", encoding="utf-8") as key_file:
        hash_writer, key_writer = csv.writer(hash_file), csv.writer(key_file)
        hash_writer.writerow(["row_hash"])
        key_writer.writerow(["dispute", "dli"])
        for raw in iterator:
            values = tuple(raw)
            if all(empty(value) for value in values):
                blank_rows += 1
                continue
            rows_seen += 1
            short_rows += len(values) < len(headers)
            long_rows += len(values) > len(headers)
            padded = values[:len(headers)] + (None,) * max(0, len(headers) - len(values))
            for stat, value in zip(stats, padded):
                stat.add(value)
            hash_writer.writerow([hashlib.blake2b(canonical_row(padded), digest_size=16).hexdigest()])
            if dli_idx is not None and dispute_idx is not None:
                key_writer.writerow([value_text(padded[dispute_idx]), value_text(padded[dli_idx])])
    hashes = con.execute("SELECT count(*) AS n, count(DISTINCT row_hash) AS u FROM read_csv(?, header=true, all_varchar=true)", [str(hash_path)]).fetchone()
    keys = None
    if dli_idx is not None and dispute_idx is not None:
        keys = con.execute("""SELECT count(*) AS n, count(DISTINCT NULLIF(dispute,'')) AS disputes,
            count(DISTINCT NULLIF(dli,'')) AS dlis,
            count(*) FILTER (WHERE coalesce(dispute,'')='') AS blank_dispute,
            count(*) FILTER (WHERE coalesce(dli,'')='') AS blank_dli,
            count(DISTINCT (dispute,dli)) FILTER (WHERE coalesce(dispute,'')<>'' AND coalesce(dli,'')<>'') AS pairs
            FROM read_csv(?, header=true, all_varchar=true)""", [str(key_path)]).fetchone()
        con.execute("""INSERT INTO all_keys
            SELECT ?, ?, ?, nullif(dispute,''), nullif(dli,'')
            FROM read_csv(?, header=true, all_varchar=true)""",
            [period, source_id, tab, str(key_path)])
    hash_path.unlink()
    key_path.unlink()
    return {
        "source_id": source_id, "period": period, "tab": tab, "family": family(tab),
        "kind": kind, "row_count": rows_seen, "blank_rows": blank_rows,
        "short_rows": short_rows, "long_rows": long_rows, "headers": headers,
        "duplicate_exact_rows": hashes[0] - hashes[1],
        "key_stats": None if keys is None else {
            "rows": keys[0], "distinct_disputes": keys[1], "distinct_dlis": keys[2],
            "blank_dispute": keys[3], "blank_dli": keys[4],
            "distinct_nonblank_pairs": keys[5],
        },
        "fields": [x.result() for x in stats],
    }


@contextmanager
def xlsx_from_zip(archive: zipfile.ZipFile, member: str, temporary: Path):
    target = temporary / "duplicate.xlsx"
    with archive.open(member) as source, target.open("wb") as output:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            output.write(chunk)
    try:
        workbook = openpyxl.load_workbook(target, read_only=True, data_only=True)
        yield workbook
        workbook.close()
    finally:
        # On Windows, read-only worksheet generators can retain the ZIP handle.
        gc.collect()
        target.unlink(missing_ok=True)


def compare_2025(archive: zipfile.ZipFile, xlsx_member: str, csv_profiles: list[dict],
                 temporary: Path) -> list[dict]:
    result = []
    with xlsx_from_zip(archive, xlsx_member, temporary) as workbook:
        for profile in csv_profiles:
            fam = profile["family"]
            matches = [sheet for sheet in workbook.worksheets if family(sheet.title) == fam]
            if not matches:
                result.append({"csv_tab": profile["tab"], "match_count": len(matches), "status": "unmatched"})
                continue
            sheet_rows = []
            headers = []
            for sheet in matches:
                iterator = iter(sheet.values)
                headers.append(display_row(next(iterator)))
                sheet_rows.append(iterator)
            header_match = all(header == display_row(profile["headers"]) for header in headers)
            csv_member = profile["tab"]
            mismatch = 0
            compared = 0
            try:
                with archive.open(csv_member) as source:
                    csv_rows = csv.reader(io.TextIOWrapper(source, encoding="utf-8-sig", newline=""))
                    next(csv_rows)
                    for iterator in sheet_rows:
                        for excel_row in iterator:
                            csv_row = next(csv_rows, None)
                            if csv_row is None:
                                break
                            compared += 1
                            if display_row(excel_row) != display_row(csv_row):
                                mismatch += 1
                            if compared == 100:
                                break
                        if compared == 100:
                            break
            finally:
                for iterator in sheet_rows:
                    iterator.close()
            reported = sum(sheet.max_row - 1 for sheet in matches if sheet.max_row)
            result.append({"csv_tab": csv_member, "xlsx_tabs": [sheet.title for sheet in matches],
                           "xlsx_reported_rows": reported,
                           "csv_profiled_rows": profile["row_count"],
                           "header_match": header_match, "sample_rows_compared": compared,
                           "sample_mismatches": mismatch,
                           "status": "matched" if header_match and mismatch == 0 and reported == profile["row_count"] else "difference"})
    return result


def profile_source(source: dict, record: dict, con: duckdb.DuckDBPyConnection,
                   temporary: Path) -> dict:
    path = Path(record["local_relative_path"])
    if not path.is_file() or path.stat().st_size != record["byte_size"]:
        raise ValueError(f"Missing or size-changed raw file: {path}")
    result = {"source_id": source["source_id"], "period": source["reporting_period"],
              "category": source["category"], "raw_sha256": record["sha256"],
              "path": path.as_posix(), "tabs": [], "reconciliation": []}
    if source["category"] == "puf" and path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = archive.namelist()
            csv_members = [m for m in members if m.lower().endswith(".csv")]
            xlsx_members = [m for m in members if m.lower().endswith(".xlsx")]
            result["archive_members"] = members
            for member in csv_members:
                with archive.open(member) as binary:
                    rows = csv.reader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
                    result["tabs"].append(profile_rows(rows, source_id=source["source_id"],
                        period=source["reporting_period"], tab=member, kind="puf_csv",
                        con=con, temporary=temporary))
                print(f"{source['reporting_period']} {member}: {result['tabs'][-1]['row_count']}", flush=True)
            if len(xlsx_members) == 1:
                result["reconciliation"] = compare_2025(archive, xlsx_members[0], result["tabs"], temporary)
            else:
                result["reconciliation"] = [{"status": "xlsx_member_count", "count": len(xlsx_members)}]
        return result
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet in workbook.worksheets:
            if source["category"] == "puf" and family(sheet.title) != "other":
                result["tabs"].append(profile_rows(sheet.values, source_id=source["source_id"],
                    period=source["reporting_period"], tab=sheet.title, kind="puf_xlsx",
                    con=con, temporary=temporary))
            else:
                rows = nonempty = 0
                for row in sheet.values:
                    rows += 1
                    nonempty += any(not empty(value) for value in row)
                result["tabs"].append({"source_id": source["source_id"],
                    "period": source["reporting_period"], "tab": sheet.title,
                    "kind": "layout_or_aggregate", "physical_rows": rows,
                    "nonempty_rows": nonempty, "reported_max_column": sheet.max_column,
                    "note": "Irregular published table; rows are not a fact-record count."})
            print(f"{source['reporting_period']} {sheet.title}: {result['tabs'][-1].get('row_count', result['tabs'][-1].get('nonempty_rows'))}", flush=True)
    finally:
        workbook.close()
    return result


def run(inventory_path: Path, manifest_path: Path, work_root: Path,
        checkpoint_path: Path) -> dict:
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    sources = validate_inventory(inventory)
    records = {r["source_id"]: r for r in (json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip())}
    core = [s for s in sources if s["category"] in {"puf", "supplemental_tables"}]
    if any(s["source_id"] not in records or records[s["source_id"]]["download_status"] not in {"verified", "already_present"} for s in core):
        raise ValueError("Core inventory and acquisition manifest do not reconcile")
    work_root.mkdir(parents=True, exist_ok=True)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    if checkpoint_path.exists():
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if checkpoint.get("inventory") != inventory_path.as_posix() or checkpoint.get("manifest") != manifest_path.as_posix():
            raise ValueError("Checkpoint belongs to a different inventory or manifest")
        results = checkpoint["sources"]
    else:
        results = []
    db_path = checkpoint_path.with_suffix(".duckdb")
    with tempfile.TemporaryDirectory(dir=work_root, prefix="profile-") as directory:
        temporary = Path(directory)
        con = duckdb.connect(str(db_path))
        con.execute("SET temp_directory=?", [str(temporary)])
        con.execute("CREATE TABLE IF NOT EXISTS all_keys (period VARCHAR, source_id VARCHAR, tab VARCHAR, dispute VARCHAR, dli VARCHAR)")
        try:
            for source in sorted(core, key=lambda s: (s["reporting_period"], s["category"])):
                if any(result["source_id"] == source["source_id"] for result in results):
                    print(f"Checkpoint: {source['reporting_period']} {source['category']}", flush=True)
                    continue
                con.execute("DELETE FROM all_keys WHERE source_id=?", [source["source_id"]])
                results.append(profile_source(source, records[source["source_id"]], con, temporary))
                partial = {"inventory": inventory_path.as_posix(), "manifest": manifest_path.as_posix(), "sources": results}
                draft = checkpoint_path.with_suffix(checkpoint_path.suffix + ".tmp")
                draft.write_text(json.dumps(partial, ensure_ascii=False) + "\n", encoding="utf-8")
                draft.replace(checkpoint_path)
            cross_release = {
                "key_rows": con.execute("SELECT count(*) FROM all_keys").fetchone()[0],
                "dli_ids_in_multiple_quarters": con.execute("""SELECT count(*) FROM (
                    SELECT dli FROM all_keys WHERE dli IS NOT NULL
                    GROUP BY dli HAVING count(DISTINCT period)>1)""").fetchone()[0],
                "dispute_ids_in_multiple_quarters": con.execute("""SELECT count(*) FROM (
                    SELECT dispute FROM all_keys WHERE dispute IS NOT NULL
                    GROUP BY dispute HAVING count(DISTINCT period)>1)""").fetchone()[0],
                "period_disputes_with_multiple_dlis": con.execute("""SELECT count(*) FROM (
                    SELECT period, dispute FROM all_keys WHERE dispute IS NOT NULL
                    GROUP BY period, dispute HAVING count(DISTINCT dli)>1)""").fetchone()[0],
                "period_dlis_in_multiple_tabs": con.execute("""SELECT count(*) FROM (
                    SELECT period, dli FROM all_keys WHERE dli IS NOT NULL
                    GROUP BY period, dli HAVING count(DISTINCT tab)>1)""").fetchone()[0],
            }
        finally:
            con.close()
    return {"profiled_utc": datetime.now(timezone.utc).isoformat(),
            "inventory": inventory_path.as_posix(), "manifest": manifest_path.as_posix(),
            "versions": {"python": "3.11", "openpyxl": openpyxl.__version__,
                         "duckdb": duckdb.__version__}, "cross_release_keys": cross_release,
            "sources": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=Path("data/manifests/source_inventory_2026-12-09.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/acquisition_log_2026-12-09.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--work-root", type=Path, default=Path("data/tmp"))
    parser.add_argument("--checkpoint", type=Path, default=Path("data/interim/profile_checkpoint_2026-12-09.json"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    output = run(args.inventory, args.manifest, args.work_root, args.checkpoint)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp_output = args.output.with_suffix(args.output.suffix + ".tmp")
    temp_output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_output.replace(args.output)
    args.checkpoint.unlink(missing_ok=True)
    args.checkpoint.with_suffix(".duckdb").unlink(missing_ok=True)
    print(f"Profiled {len(output['sources'])} core sources -> {args.output}")


if __name__ == "__main__":
    main()
