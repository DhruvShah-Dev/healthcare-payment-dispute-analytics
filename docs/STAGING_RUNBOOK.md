# Phase 3 staging runbook

Use Python 3.11.9 and `requirements-profile.txt` from the repository root. The commands write only versioned manifests and ignored interim outputs; raw files remain immutable.

```powershell
python -u -B -m src.stage_sources --profile data/manifests/profile_2026-12-09.json --root data/interim/phase3_2026-12-09 --output data/manifests/staging_2026-12-09_v2.json --resume
python -B -m src.validate_stage --manifest data/manifests/staging_2026-12-09_v2.json
python -B -m unittest discover -s tests -v
```

The staging command verifies all 24 core raw SHA-256 hashes before reading source rows, then writes each Parquet group atomically. Its final manifest is written only after all groups, supplemental period counts, and cross-quarter identifier-reuse output complete. Do not use the manifest as evidence of a partial run. On an interruption, inspect existing group outputs, then rerun with `--resume`; the command rechecks raw hashes, existing Parquet schemas, and source-to-stage row counts. An incomplete `.part` file requires investigation. Never replace the existing manifest or raw artifacts in place.

The staging command above records the completed v2 run and is not needed to re-establish project state. Because its output manifest now exists, repeating it verbatim will stop without overwriting evidence. For a deliberate independent restage, choose a new versioned output root and manifest path and omit `--resume`; run the validator against that new manifest. For ordinary handover review, run only `src.validate_stage` against the accepted v2 manifest.

The validator reads staged Parquet, the Phase 2 profile, and the previously recorded published-count reconciliation. It compares source-to-stage rows and source identifiers and retains the 41-count PUF-versus-published determination difference. The staged candidate monetary flag has no dollar aggregation meaning. Full results and any failures belong in `VALIDATION_REPORT.md`.

The initial 96-entry manifest (`staging_2026-12-09.json`) failed validation because it omitted eight PUF workbook `Contents` tabs. It is retained for audit. The resumed v2 run stages those layout tabs and checks all 104 profiled tabs without changing earlier Parquet files.
