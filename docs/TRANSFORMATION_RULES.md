# Phase 3 staging rules (v1)

**Approval:** D-0008 in `DECISION_LOG.md`. **Working snapshot:** `data/manifests/profile_2026-12-09.json` and its acquisition manifest. **Implementation:** `python -m src.stage_sources`.

## Source selection and row lineage

- Process the 12 PUFs and 12 supplemental workbooks already profiled. For 2025 PUF ZIPs, use the three CSV members only. Older PUF XLSX sheets are read directly. Never concatenate the 2025 XLSX duplicate.
- Recompute every core raw-file SHA-256 against its archived acquisition record before staging. Reject a changed file or schema.
- Every staged record carries source ID, raw SHA-256, reporting quarter, tab/member name, source row number (Excel sheet row or CSV record ordinal), and a deterministic SHA-256 source-row ID over source ID, tab/member, and that number. The source-row ID is lineage only, not a dispute or DLI business key. The eight PUF workbook `Contents` tabs are retained as layout rows alongside the 60 supplemental tabs.
- `raw_values_json` preserves source field labels and original cell text (or a positional array for supplemental layout rows). Source blanks remain null or empty strings as recorded. PUF rows are written once per canonical source row. Supplemental layout rows retain physical positions, including blank layout rows.

## Standardization and missingness

- Typed, shared columns expose the documented dispute/DLI IDs, line-item type, outcome, selected side, service code, service location, monetary fields, initiation date, and published business-day duration where available. Other source fields remain in `raw_values_json` for later mapping review. Existing field labels are not silently conflated.
- `field_states_json` records observed non-present values: blank, not reported (`N/R`, `NR`), not applicable (`N/A`), unavailable (`+`), suppressed (`^`), division by zero (`*`), and redacted. Unknown numeric text raises an error. A field absent from a release is null in the typed schema and remains distinguishable by the source header matrix in `SCHEMA_COMPATIBILITY.md`.
- Monetary and duration values are parsed as `DECIMAL(38,10)` without converting percentages into dollars or scaling percentages. Literal zero remains zero. Outlying and negative values are retained for later review. Date of Initiation is parsed only where published.
- Published business-day duration carries `2023_2024_definition` or `2025_definition` according to the source period. No calendar-day duration is derived.

## Populations and safeguards

- Service-detail emergency/non-emergency and air-ambulance rows retain their public dispute and DLI identifiers. QPA/offers rows remain separate because they have no public identifier suitable for a join. Do not match rows by order or count.
- Cross-quarter dispute and DLI reuse is recorded in `identifier_reuse.parquet` with the number of published quarters containing each ID. Every source row remains in its published quarter; no deduplication is applied.
- The QPA/offers candidate flag requires a published `Single` line-item type in 2023 Q3 or later, numeric provider/payer/prevailing offers, and positive numeric QPA. All other QPA/offers rows retain a screen reason. This is a syntactic review cohort only; it does not certify QPA validity, monetary comparability, additivity, or a final KPI.
- The extracted supplemental period-count staging table contains the three source-labeled initiation/closure/determination rows from each workbook Summary Tables tab. It is kept separate from PUF detail and from all other supplemental layout rows.
- The staging manifest accounts for every profiled PUF group and supplemental tab. Unexpected structural or parse errors stop the run rather than silently changing data. The quarantine ledger is empty if no source rows require quarantine. No source value is imputed, capped, or removed by the candidate screen.

## Output and gate

Parquet is under ignored `data/interim/phase3_2026-12-09/`; the complete versioned staging manifest is `data/manifests/staging_2026-12-09_v2.json`. The first manifest omitted the eight `Contents` tabs and failed the Phase 3 coverage gate; it is retained as a superseded validation artifact. The command refuses to overwrite a completed manifest or existing group output unless `--resume` is explicitly used for schema-checked reuse. The Phase 3 validator checks file accounting, business-key counts, row lineage, candidate-rule integrity, cross-quarter reuse, and supplemental period-count reconciliation. A gate pass authorizes only owner review for Phase 4, not KPI publication.
