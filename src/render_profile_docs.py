"""Render Phase 2 grain, schema, and dictionary records from measured evidence."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import openpyxl

FAMILIES = ("emergency_nonemergency", "air_ambulance", "qpa_and_offers")
FAMILY_LABELS = {
    "emergency_nonemergency": "OON Emergency and Non-Emergency",
    "air_ambulance": "OON Air Ambulance",
    "qpa_and_offers": "QPA and Offers",
}


def label(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ") if value is not None else "—"


def tab_map(profile: dict) -> dict:
    return {(source["period"], tab["family"]): tab for source in profile["sources"]
            for tab in source["tabs"] if tab["kind"].startswith("puf_")}


def grain_doc(profile: dict, counts: dict | None = None) -> str:
    tabs = tab_map(profile)
    periods = sorted({period for period, _ in tabs})
    lines = ["# Data grain and key audit", "",
        "**Evidence:** `data/manifests/profile_2026-12-09.json`; `python -m src.profile_sources`.",
        "**Publisher definition:** CMS PUF General Information and official data dictionary archived in `data/raw/`; direct links in `docs/SOURCE_REGISTER.md`.", "",
        "CMS defines the three PUF groups as line-item-level records for payment determinations closed in the quarter. Dispute Number is documented as a dispute identifier and DLI Number as a line-item identifier in the two service-detail groups. Batched and bundled disputes can have multiple DLIs. The QPA and Offers group contains line-item amounts but publishes neither identifier, so it has no validated row-level join to the service-detail groups. Equal row counts do not establish a join key.", "",
        "| Quarter | Emergency/non-emergency rows | Air ambulance rows | QPA/offers rows | Detail distinct disputes (sum of tab counts; overlap not removed) | Detail blank DLIs | Detail repeated normalized rows |",
        "|---|---:|---:|---:|---:|---:|---:|",]
    for period in periods:
        e, a, q = [tabs.get((period, f), {}) for f in FAMILIES]
        detail = [e, a]
        disputes = sum((t.get("key_stats") or {}).get("distinct_disputes", 0) for t in detail)
        blank = sum((t.get("key_stats") or {}).get("blank_dli", 0) for t in detail)
        dup = sum(t.get("duplicate_exact_rows", 0) for t in detail)
        lines.append(f"| {period} | {e.get('row_count','—')} | {a.get('row_count','—')} | {q.get('row_count','—')} | {disputes} | {blank} | {dup} |")
    cross = profile["cross_release_keys"]
    lines += ["", "## Identifier checks", "",
        f"The profiler inspected {cross['key_rows']:,} service-detail key rows. "
        f"It found {cross['period_disputes_with_multiple_dlis']:,} quarter/dispute groups with multiple distinct DLIs, "
        f"{cross['period_dlis_in_multiple_tabs']:,} quarter/DLI identifiers present in both service-detail tabs, "
        f"{cross['dli_ids_in_multiple_quarters']:,} DLI identifiers and {cross['dispute_ids_in_multiple_quarters']:,} dispute identifiers appearing in multiple quarters. "
        "Cross-quarter reuse must be interpreted against CMS correction rules; these counts alone do not prove duplicate determinations.", "",
        "The machine profile field `duplicate_exact_rows` counts repeats after converting values to trimmed text and hashing the whole row; it is not a byte-exact source comparison or a business-key test. Do not sum dispute-level fields such as IDRE Compensation across DLIs.", "",
        "## Supplemental tables", "",
        "Supplemental workbooks are publisher-defined aggregate layouts, not one fact row per spreadsheet row. The profile records physical and nonempty rows for every tab; table populations and periods must be selected from the CMS supplemental-table documentation before KPI implementation.", "",
        "| Quarter | Tab | Physical rows | Nonempty rows |",
        "|---|---|---:|---:|",]
    for source in sorted((s for s in profile["sources"] if s["category"] == "supplemental_tables"), key=lambda x:x["period"]):
        for tab in source["tabs"]:
            lines.append(f"| {source['period']} | {label(tab['tab'])} | {tab['physical_rows']} | {tab['nonempty_rows']} |")
    lines += ["", "## Unresolved grain limits", "",
        "The QPA and Offers tab lacks public DLI and dispute identifiers. Its line-item values cannot be linked to service-detail outcomes or geography using row order or shared counts. Bundled components and batched items require separate treatment; source rows are not interchangeable with distinct disputes or claims. Publication snapshots and later corrections can change which quarter contains a dispute.", ""]
    if counts:
        lines += ["## Published determination reconciliation", "",
                  "CMS Supplemental Table 5 reports payment determinations by quarter and service category. The table below compares that published total with the sum of distinct Dispute Number counts in the two PUF service-detail tabs. The PUF excludes some closed disputes and uses release snapshots, so differences are evidence to investigate, not an instruction to alter source records.", "",
                  "| Quarter | Published determinations | PUF detail distinct disputes | PUF minus published | QPA rows minus detail rows |",
                  "|---|---:|---:|---:|---:|"]
        for row in counts["rows"]:
            published = row["published"]["Payment Determination Reached"]["total"]
            puf = sum(item["puf_distinct_disputes"] for item in row["comparisons"].values())
            lines.append(f"| {row['period']} | {published} | {puf} | {puf-published} | {row['qpa_minus_detail_rows']} |")
        lines += ["", "**Machine evidence:** `data/manifests/count_reconciliation_2026-12-09.json`, including source IDs, exact supplemental row labels and row numbers, and category-level comparisons.", ""]
    return "\n".join(lines)


def schema_doc(profile: dict) -> str:
    tabs = tab_map(profile)
    periods = sorted({period for period, _ in tabs})
    lines = ["# Schema compatibility by quarter", "",
        "**Evidence:** `data/manifests/profile_2026-12-09.json`, based on exact raw headers. A check mark means the raw column exists; a dash means it is absent, not zero.", "",
        "The 2025 PUF uses CSV as the canonical profiling input. Its XLSX member is a duplicate representation checked separately below. Raw label variants remain distinct until a documented standardization rule is approved.", ""]
    for family in FAMILIES:
        lines += [f"## {FAMILY_LABELS[family]}", "",
                  "| Raw field | " + " | ".join(periods) + " |",
                  "|---|" + "---:|" * len(periods)]
        names = sorted({name for period in periods for name in tabs.get((period,family),{}).get("headers",[])})
        for name in names:
            cells = ["✓" if name in tabs.get((period,family),{}).get("headers",[]) else "—" for period in periods]
            lines.append("| " + label(name) + " | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## 2025 duplicate-format checks", "",
              "`xlsx_reported_rows` comes from workbook metadata; the profiler compared the first 100 corresponding rows and headers after trimming formatting-only trailing blank columns and normalizing midnight date values. A difference requires investigation before treating the two representations as equivalent.", "",
              "| Quarter | CSV group | CSV rows | XLSX reported rows | Header match | Sample mismatches / compared | Status |",
              "|---|---|---:|---:|---|---:|---|"]
    for source in sorted((s for s in profile["sources"] if s["category"] == "puf" and s["period"].startswith("2025")), key=lambda x:x["period"]):
        for check in source["reconciliation"]:
            lines.append(f"| {source['period']} | {label(check.get('csv_tab','—'))} | {check.get('csv_profiled_rows','—')} | {check.get('xlsx_reported_rows','—')} | {check.get('header_match','—')} | {check.get('sample_mismatches','—')} / {check.get('sample_rows_compared','—')} | {check['status']} |")
    lines.append("")
    return "\n".join(lines)


def dictionary_doc(profile: dict, dictionary_path: Path) -> str:
    workbook = openpyxl.load_workbook(dictionary_path, read_only=True, data_only=True)
    tabs = tab_map(profile)
    periods = sorted({period for period, _ in tabs})
    lines = ["# CMS PUF field dictionary and observed availability", "",
        "**Official source:** CMS Federal IDR PUF Data Dictionary archived under `data/raw/`; source ID and URL are in `docs/SOURCE_REGISTER.md`. Row numbers below refer to the official workbook. Definitions are shortened descriptions of the CMS text; consult the workbook for full qualifications.",
        "**Observed source:** `data/manifests/profile_2026-12-09.json`. Availability refers to raw header presence, not nonmissing coverage.", ""]
    try:
        for family, sheet in zip(FAMILIES, workbook.worksheets):
            lines += [f"## {FAMILY_LABELS[family]}", "",
                      "| CMS row | Official field | Reported level | Observed quarters | CMS definition summary |",
                      "|---:|---|---|---|---|"]
            observed = {name: [period for period in periods if name in tabs.get((period,family),{}).get("headers",[])]
                        for name in {name for period in periods for name in tabs.get((period,family),{}).get("headers",[])}}
            official_names = set()
            for row_num, row in enumerate(sheet.values, 1):
                if row_num == 1 or not row[0]:
                    continue
                name, level, definition = str(row[0]).strip(), row[1], str(row[2] or "").strip()
                official_names.add(name)
                summary = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", definition), maxsplit=1)[0]
                if len(summary) > 240:
                    summary = summary[:237].rstrip() + "..."
                matches = observed.get(name, [])
                if not matches:
                    # Older releases spell out Percent where the current dictionary uses %.
                    alias = name.replace("% of", "Percent of")
                    matches = observed.get(alias, [])
                availability = ", ".join(matches) if matches else "No exact raw-header match"
                lines.append(f"| {row_num} | {label(name)} | {label(level)} | {availability} | {label(summary)} |")
            extras = sorted(set(observed) - official_names)
            lines += ["", "Raw headers without an exact current-dictionary label: " + (", ".join(f"`{x}`" for x in extras) if extras else "none") + ".", ""]
    finally:
        workbook.close()
    lines += ["## Interpretation constraints", "",
              "Dispute-level values repeat on line-item rows. Dollar offers, QPA, cost sharing, and initial payment are line-item fields where published; percentage fields are not dollars. The current dictionary states that initiation date, initial payment, cost sharing, and certified entity appear beginning in 2025 Q3; the schema matrix shows actual raw-header availability. The dictionary's Initiating Party note refers to the PUF overall: it first appears in the QPA and Offers group in 2023 Q3, then in service-detail groups in 2024 Q3. Length of Time to Make Determination changes its starting event in 2025, so periods cannot be pooled without qualification.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("data/manifests/profile_2026-12-09.json"))
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/acquisition_log_2026-12-09.jsonl"))
    parser.add_argument("--reconciliation", type=Path, default=Path("data/manifests/reconciliation_2026-12-09.json"))
    parser.add_argument("--counts", type=Path, default=Path("data/manifests/count_reconciliation_2026-12-09.json"))
    parser.add_argument("--docs", type=Path, default=Path("docs"))
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    if args.reconciliation.exists():
        checks = json.loads(args.reconciliation.read_text(encoding="utf-8"))
        by_id = {item["source_id"]: item["checks"] for item in checks["sources"]}
        for source in profile["sources"]:
            if source["source_id"] in by_id:
                source["reconciliation"] = by_id[source["source_id"]]
    counts = json.loads(args.counts.read_text(encoding="utf-8")) if args.counts.exists() else None
    records = [json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    dictionary = next(Path(record["local_relative_path"]) for record in records
                      if record.get("original_filename") and "data-dictionary" in record["original_filename"].lower())
    outputs = {
        "DATA_GRAIN.md": grain_doc(profile, counts),
        "SCHEMA_COMPATIBILITY.md": schema_doc(profile),
        "DATA_DICTIONARY.md": dictionary_doc(profile, dictionary),
    }
    args.docs.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (args.docs / name).write_text(content, encoding="utf-8")
        print(f"Rendered {args.docs / name}")


if __name__ == "__main__":
    main()
