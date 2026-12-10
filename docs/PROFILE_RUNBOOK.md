# Phase 2 profiling runbook

This is a feasibility audit of the archived official CMS Federal IDR files, not a transformation or KPI calculation. The selected source snapshot is `data/manifests/source_inventory_2026-12-09.json` with `data/manifests/acquisition_log_2026-12-09.jsonl`. Raw files remain immutable.

## Environment and command

Use Python 3.11.9 and install the pinned packages in `requirements-profile.txt`. Run from the repository root:

```powershell
python -m src.profile_sources --inventory data/manifests/source_inventory_2026-12-09.json --manifest data/manifests/acquisition_log_2026-12-09.jsonl --output data/manifests/profile_2026-12-09.json
python -m src.reconcile_2025 --profile data/manifests/profile_2026-12-09.json --output data/manifests/reconciliation_2026-12-09.json
python -m src.profile_supplemental --output data/manifests/supplemental_profile_2026-12-09.json
python -m src.reconcile_counts --profile data/manifests/profile_2026-12-09.json --output data/manifests/count_reconciliation_2026-12-09.json
python -m src.profile_amounts --profile data/manifests/profile_2026-12-09.json --output data/manifests/amount_feasibility_2026-12-09.json
python -m src.render_profile_docs --profile data/manifests/profile_2026-12-09.json
python -m src.validate_profile --manifest-dir data/manifests
python -m unittest discover -s tests -v
```

Use a new versioned output path for a later run; the profiler refuses to overwrite existing evidence. Row-hash extracts and XLSX working copies live briefly in ignored `data/tmp/`. A resumable checkpoint and DuckDB key store live under ignored `data/interim/` until the full profile is written successfully, then they are removed. The JSON output retains aggregate counts and source provenance, not source records, identifiers, or names.

## Counting and checks

- A PUF data-tab `row_count` excludes the header and wholly blank rows. `blank_rows`, short rows, and long rows are separate accounting fields. Supplemental workbooks have irregular aggregate layouts; their physical and nonempty row counts are **not** counts of disputes or determinations.
- `duplicate_exact_rows` counts repeated normalized entire-row hashes within the same tab. A repeated value is not automatically an erroneous duplicate, and no row is removed.
- The two service-detail groups expose `Dispute Number` and `DLI Number`. DuckDB counts nonblank distinct identifiers, pairs, and cross-quarter reuse. It cannot establish whether a later-quarter repeat is an erroneous duplicate or a documented correction. The QPA and Offers group has neither identifier, so no row-level link is made to service-detail records.
- A `blank` is an empty cell or empty string. Literal markers including `N/R`, `N/A`, `+`, `^`, `*`, and `REDACTED` are counted separately and never converted to zero; CMS documents their distinct meanings in the PUF General Information. Other observed marker-like strings need field-level review. The profiler records observed Python types and basic parseability and ranges for fields whose raw names indicate amounts, percentages, duration, or initiation date. It does **not** infer a valid business range from syntax alone.
- 2025 CSV members are canonical inputs. For each corresponding XLSX group, including Excel continuation sheets, the check compares headers after trimming formatting-only trailing blanks, summed workbook-reported row counts, and the first 100 corresponding rows after midnight-date normalization. A mismatch is reported for investigation; the representations are never concatenated.
- The complete source ID, relative raw path, raw SHA-256 from the acquisition manifest, quarter, and tab name are retained with every profile. The prior Phase 1 independent audit verified raw hashes; Phase 2 checks local file existence and byte size before reading.
- `src.reconcile_counts` reads exact published labels in supplemental Table 1 and Table 5, then compares category-aligned payment-determination totals with distinct PUF dispute identifiers. Differences are logged, not forced to zero; snapshot and inclusion rules must be reviewed before interpreting them.
- `src.profile_amounts` quantifies positive, zero, negative, small, and very large amount values, plus same-row syntactic coverage of offers and QPA. These checks do not certify that a QPA is accurate or that line-item dollars are additive.

## Limits

CMS defines the PUF as payment determinations closed in the quarter, with some corrections appearing in later quarters. The 2025 duration field has a different starting event from 2023–2024. The CMS disclaimer warns that captured QPAs can be placeholders or unit prices. Profiling does not make monetary records comparable, prove additive dollars, validate published underlying submissions, or authorize downstream modeling.
