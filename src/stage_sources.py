"""Create lineage-preserving Phase 3 Parquet from the approved CMS snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import zipfile
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import duckdb
import openpyxl
import pyarrow as pa
import pyarrow.parquet as pq

from .profile_sources import value_text


MONEY = {
    "QPA": "qpa", "Provider/Facility Offer": "provider_offer",
    "Health Plan/Issuer Offer": "payer_offer", "Prevailing Offer": "prevailing_offer",
    "Initial Payment Amount": "initial_payment", "Cost-Sharing Amount": "cost_sharing",
    "IDRE Compensation": "idre_compensation",
}
SELECTED = {
    "Dispute Number": "dispute_number", "DLI Number": "dli_number",
    "Dispute Line Item Type": "line_item_type",
    "Payment Determination Outcome": "outcome",
    "Offer Selected from Provider or Issuer": "offer_selected",
    "Service Code": "service_code", "Location of Service": "location_of_service",
}
MARKERS = {
    "N/R": "not_reported", "NR": "not_reported", "NOT REPORTED": "not_reported",
    "N/A": "not_applicable", "NA": "not_applicable",
    "+": "unavailable", "NOT AVAILABLE": "unavailable",
    "^": "suppressed", "SUPPRESSED": "suppressed",
    "*": "division_by_zero", "REDACTED": "redacted",
}
DECIMAL_TYPE = pa.decimal128(38, 10)
SCHEMA = pa.schema([
    pa.field("source_row_id", pa.string()), pa.field("source_id", pa.string()),
    pa.field("raw_sha256", pa.string()), pa.field("period", pa.string()),
    pa.field("tab", pa.string()), pa.field("source_row_number", pa.int64()),
    pa.field("raw_values_json", pa.string()), pa.field("field_states_json", pa.string()),
    *[pa.field(name, pa.string()) for name in SELECTED.values()],
    *[pa.field(name, DECIMAL_TYPE) for name in MONEY.values()],
    pa.field("duration_business_days", DECIMAL_TYPE),
    pa.field("duration_definition", pa.string()),
    pa.field("initiation_date", pa.date32()),
    pa.field("monetary_candidate", pa.bool_()),
    pa.field("monetary_screen_reason", pa.string()),
])
LAYOUT_SCHEMA = pa.schema([
    pa.field("source_row_id", pa.string()), pa.field("source_id", pa.string()),
    pa.field("raw_sha256", pa.string()), pa.field("period", pa.string()),
    pa.field("tab", pa.string()), pa.field("source_row_number", pa.int64()),
    pa.field("raw_values_json", pa.string()),
])


def row_id(source_id: str, tab: str, number: int) -> str:
    return hashlib.sha256(f"{source_id}\x1f{tab}\x1f{number}".encode()).hexdigest()


def raw_text(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def state(value: object) -> str:
    if value is None or value_text(value) == "":
        return "blank"
    return MARKERS.get(value_text(value).upper(), "present")


def decimal_value(value: object) -> Decimal | None:
    if state(value) != "present":
        return None
    cleaned = value_text(value).replace(",", "").replace("$", "")
    try:
        result = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric value: {value!r}") from exc
    if not result.is_finite() or len(result.as_tuple().digits) > 38 or -result.as_tuple().exponent > 10:
        raise ValueError(f"Numeric value exceeds DECIMAL(38,10): {value!r}")
    return result


def make_puf_row(values: tuple, headers: list[str], *, source: dict, tab: str,
                 number: int, group: str) -> dict:
    if len(values) != len(headers):
        raise ValueError(f"Unexpected column count: {source['period']} {tab} row {number}")
    raw = dict(zip(headers, (raw_text(value) for value in values)))
    record = {
        "source_row_id": row_id(source["source_id"], tab, number),
        "source_id": source["source_id"], "raw_sha256": source["raw_sha256"],
        "period": source["period"], "tab": tab, "source_row_number": number,
        "raw_values_json": json.dumps(raw, ensure_ascii=False, separators=(",", ":")),
        "field_states_json": json.dumps({key: state(value) for key, value in zip(headers, values)
                                          if state(value) != "present"}, separators=(",", ":")),
    }
    for header, target in SELECTED.items():
        record[target] = value_text(raw[header]) if header in raw and state(raw[header]) == "present" else None
    for header, target in MONEY.items():
        record[target] = decimal_value(raw[header]) if header in raw else None
    duration = raw.get("Length of Time to Make Determination")
    record["duration_business_days"] = decimal_value(duration) if duration is not None else None
    record["duration_definition"] = ("2025_definition" if source["period"].startswith("2025")
                                     else "2023_2024_definition") if duration is not None else None
    initiation = raw.get("Date of Initiation")
    try:
        record["initiation_date"] = date.fromisoformat(initiation[:10]) if initiation and state(initiation) == "present" else None
    except ValueError as exc:
        raise ValueError(f"Invalid initiation date: {source['period']} {tab} row {number}") from exc
    if group == "qpa_and_offers":
        if source["period"] in {"2023 Q1", "2023 Q2"}:
            reason = "line_item_type_unavailable"
        elif record["line_item_type"] != "Single":
            reason = "not_single_item"
        elif any(record[key] is None for key in ("qpa", "provider_offer", "payer_offer", "prevailing_offer")):
            reason = "amount_missing_or_marker"
        elif record["qpa"] <= 0:
            reason = "nonpositive_qpa"
        else:
            reason = "candidate_only"
        record["monetary_candidate"] = reason == "candidate_only"
        record["monetary_screen_reason"] = reason
    else:
        record["monetary_candidate"] = None
        record["monetary_screen_reason"] = None
    return record


def write_rows(rows, target: Path, schema: pa.Schema, transform, batch_size: int,
               resume: bool = False) -> tuple[int, Counter]:
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_suffix(".parquet.part")
    if draft.exists():
        raise FileExistsError(f"Incomplete staging output needs review: {draft}")
    if target.exists() and resume:
        existing = pq.ParquetFile(target)
        if not existing.schema_arrow.equals(schema):
            raise ValueError(f"Existing staging schema differs: {target}")
        count = existing.metadata.num_rows
        reasons = Counter()
        if "monetary_screen_reason" in schema.names:
            column = pq.read_table(target, columns=["monetary_screen_reason"]).column(0)
            reasons.update(value for value in column.to_pylist() if value is not None)
        if hasattr(rows, "close"):
            rows.close()
        print(f"Resumed verified Parquet: {target} ({count} rows)", flush=True)
        return count, reasons
    if target.exists():
        raise FileExistsError(f"Staging output already exists: {target}")
    count = 0
    reasons: Counter = Counter()
    batch: list[dict] = []
    writer = None
    try:
        for number, raw in rows:
            record = transform(tuple(raw), number)
            if record is None:
                continue
            batch.append(record)
            count += 1
            if record.get("monetary_screen_reason"):
                reasons[record["monetary_screen_reason"]] += 1
            if len(batch) >= batch_size:
                writer = writer or pq.ParquetWriter(draft, schema, compression="zstd")
                writer.write_table(pa.Table.from_pylist(batch, schema=schema))
                batch.clear()
        if batch:
            writer = writer or pq.ParquetWriter(draft, schema, compression="zstd")
            writer.write_table(pa.Table.from_pylist(batch, schema=schema))
        if writer is None:
            raise ValueError(f"No rows for {target}")
        writer.close()
        os.replace(draft, target)
    except Exception:
        if writer:
            writer.close()
        draft.unlink(missing_ok=True)
        raise
    return count, reasons


def puf_rows(path: Path, tab: str):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive, archive.open(tab) as binary:
            reader = csv.reader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
            yield from enumerate(reader, 1)
    else:
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            yield from enumerate(workbook[tab].values, 1)
        finally:
            workbook.close()


def stage_puf(source: dict, target_root: Path, batch_size: int, resume: bool = False) -> list[dict]:
    results = []
    for group in ("emergency_nonemergency", "air_ambulance", "qpa_and_offers"):
        tab_info = next(x for x in source["tabs"] if x.get("family") == group)
        tab = tab_info["tab"]
        rows = puf_rows(Path(source["path"]), tab)
        header_number, header_values = next(rows)
        assert header_number == 1
        headers = [value_text(x) or f"unnamed_column_{i + 1}" for i, x in enumerate(header_values)]
        if headers != tab_info["headers"] or len(set(headers)) != len(headers):
            raise ValueError(f"Schema changed or duplicate header: {source['period']} {group}")
        def transform(raw, number):
            if all(value is None or value_text(value) == "" for value in raw):
                return None
            return make_puf_row(raw, headers, source=source, tab=tab, number=number, group=group)
        target = target_root / "puf" / source["period"].replace(" ", "_").lower() / f"{group}.parquet"
        count, reasons = write_rows(rows, target, SCHEMA, transform, batch_size, resume)
        if count != tab_info["row_count"]:
            raise ValueError(f"Row mismatch: {source['period']} {group}: {count} != {tab_info['row_count']}")
        results.append({"source_id": source["source_id"], "period": source["period"],
                        "group": group, "tab": tab, "input_rows": tab_info["row_count"],
                        "staged_rows": count, "quarantined_rows": 0, "screen_reasons": dict(reasons),
                        "path": target.as_posix()})
        print(f"{source['period']} {group}: {count} staged", flush=True)
    layout_tabs = [x for x in source["tabs"] if x.get("family") not in
                   {"emergency_nonemergency", "air_ambulance", "qpa_and_offers"}]
    if layout_tabs:
        workbook = openpyxl.load_workbook(source["path"], read_only=True, data_only=True)
        try:
            for tab_info in layout_tabs:
                tab = tab_info["tab"]
                def transform(raw, number):
                    return {"source_row_id": row_id(source["source_id"], tab, number),
                            "source_id": source["source_id"], "raw_sha256": source["raw_sha256"],
                            "period": source["period"], "tab": tab, "source_row_number": number,
                            "raw_values_json": json.dumps([raw_text(x) for x in raw], ensure_ascii=False, separators=(",", ":"))}
                target = target_root / "puf_layout" / source["period"].replace(" ", "_").lower() / f"{re.sub('[^a-z0-9]+', '_', tab.lower()).strip('_')}.parquet"
                count, _ = write_rows(enumerate(workbook[tab].values, 1), target, LAYOUT_SCHEMA, transform, batch_size, resume)
                if count != tab_info["physical_rows"]:
                    raise ValueError(f"PUF layout row mismatch: {source['period']} {tab}")
                results.append({"source_id": source["source_id"], "period": source["period"],
                                "group": "puf_layout", "tab": tab, "input_rows": count,
                                "staged_rows": count, "quarantined_rows": 0,
                                "path": target.as_posix()})
        finally:
            workbook.close()
    return results


def stage_supplemental(source: dict, target_root: Path, batch_size: int,
                       resume: bool = False) -> tuple[list[dict], list[dict]]:
    workbook = openpyxl.load_workbook(source["path"], read_only=True, data_only=True)
    results, counts = [], []
    count_by_label = {}
    try:
        for tab_info in source["tabs"]:
            tab = tab_info["tab"]
            sheet = workbook[tab]
            def transform(raw, number):
                return {"source_row_id": row_id(source["source_id"], tab, number),
                        "source_id": source["source_id"], "raw_sha256": source["raw_sha256"],
                        "period": source["period"], "tab": tab, "source_row_number": number,
                        "raw_values_json": json.dumps([raw_text(x) for x in raw], ensure_ascii=False, separators=(",", ":"))}
            target = target_root / "supplemental_layout" / source["period"].replace(" ", "_").lower() / f"{re.sub('[^a-z0-9]+', '_', tab.lower()).strip('_')}.parquet"
            count, _ = write_rows(enumerate(sheet.values, 1), target, LAYOUT_SCHEMA, transform, batch_size, resume)
            if count != tab_info["physical_rows"]:
                raise ValueError(f"Supplemental row mismatch: {source['period']} {tab}")
            results.append({"source_id": source["source_id"], "period": source["period"],
                            "group": "supplemental_layout", "tab": tab,
                            "input_rows": count, "staged_rows": count, "quarantined_rows": 0,
                            "path": target.as_posix()})
            if tab == "Summary Tables":
                for row_number, raw in enumerate(sheet.values, 1):
                    label = value_text(raw[0]) if raw else ""
                    if label in {"Payment Determination Reached", "Total Closed Disputes", "Total Federal IDR disputes initiated"} and len(raw) >= 4 and raw[3] is not None:
                        count_by_label[label] = {"source_id": source["source_id"], "period": source["period"],
                                       "tab": tab, "source_row_number": row_number, "measure": label,
                                       "emergency_nonemergency": int(str(raw[1]).replace(",", "")),
                                       "air_ambulance": int(str(raw[2]).replace(",", "")),
                                       "total": int(str(raw[3]).replace(",", ""))}
        counts = list(count_by_label.values())
        if len(counts) != 3:
            raise ValueError(f"Expected three published period measures: {source['period']}")
    finally:
        workbook.close()
    return results, counts


def verify_raw(sources: list[dict]) -> None:
    for source in sources:
        path = Path(source["path"])
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != source["raw_sha256"]:
            raise ValueError(f"Raw SHA-256 mismatch: {source['source_id']}")
        print(f"Verified raw SHA-256: {source['period']} {source['category']}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--root", type=Path, default=Path("data/interim/phase3_2026-12-09"))
    parser.add_argument("--output", type=Path, default=Path("data/manifests/staging_2026-12-09.json"))
    parser.add_argument("--batch-size", type=int, default=10000)
    parser.add_argument("--resume", action="store_true", help="Reuse completed Parquet files after schema and row-count checks")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}; choose a new versioned path")
    if args.batch_size <= 0:
        parser.error("Batch size must be positive")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    sources = sorted(profile["sources"], key=lambda x: (x["period"], x["category"]))
    if len(sources) != 24:
        raise ValueError("Expected 24 core sources")
    verify_raw(sources)
    results, counts = [], []
    for source in sources:
        if source["category"] == "puf":
            results.extend(stage_puf(source, args.root, args.batch_size, args.resume))
        else:
            staged, period_counts = stage_supplemental(source, args.root, args.batch_size, args.resume)
            results.extend(staged)
            counts.extend(period_counts)
    counts_path = args.root / "supplemental_period_counts.parquet"
    if counts_path.exists() and args.resume:
        if pq.read_table(counts_path).to_pylist() != counts:
            raise ValueError("Existing period-count staging differs from source")
    elif counts_path.exists():
        raise FileExistsError(f"Period-count staging already exists: {counts_path}")
    else:
        pq.write_table(pa.Table.from_pylist(counts), counts_path, compression="zstd")
    detail_files = [x["path"] for x in results if x["group"] in {"emergency_nonemergency", "air_ambulance"}]
    con = duckdb.connect()
    try:
        con.from_parquet(detail_files).project("period, dispute_number, dli_number").create_view("detail")
        reuse_path = args.root / "identifier_reuse.parquet"
        if not (reuse_path.exists() and args.resume):
            if reuse_path.exists():
                raise FileExistsError(f"Identifier reuse output already exists: {reuse_path}")
            escaped_path = str(reuse_path).replace("'", "''")
            con.execute(f"COPY (SELECT 'dispute' AS identifier_type, dispute_number AS identifier, count(DISTINCT period) AS quarter_count FROM detail WHERE dispute_number IS NOT NULL GROUP BY 2 HAVING count(DISTINCT period)>1 UNION ALL SELECT 'dli', dli_number, count(DISTINCT period) FROM detail WHERE dli_number IS NOT NULL GROUP BY 2 HAVING count(DISTINCT period)>1) TO '{escaped_path}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        reuse_counts = dict(con.execute("SELECT identifier_type, count(*) FROM read_parquet(?) GROUP BY 1", [str(reuse_path)]).fetchall())
    finally:
        con.close()
    payload = {"staged_utc": datetime.now(timezone.utc).isoformat(), "profile": args.profile.as_posix(),
               "root": args.root.as_posix(), "rules_version": "phase3-v1", "files": results,
               "period_counts_path": counts_path.as_posix(), "identifier_reuse_path": reuse_path.as_posix(),
               "identifier_reuse_counts": reuse_counts, "quarantine": [],
               "note": "Candidate monetary flag is syntactic, not a final KPI cohort or additive dollar permission."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draft = args.output.with_suffix(args.output.suffix + ".tmp")
    draft.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(draft, args.output)
    print(f"Staged {len(results)} source groups/tabs -> {args.output}", flush=True)


if __name__ == "__main__":
    main()
