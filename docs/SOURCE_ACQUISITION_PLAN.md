# Source acquisition plan

**Status:** Historical Phase 1 plan; acquisition verified on December 9, 2026. Phase 2 profiling is now complete; see [`PROJECT_STATUS.md`](PROJECT_STATUS.md).  
**Authority:** [`codex.md`](../codex.md), sections 4, 11, and 12.  
**Official landing page:** https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports

## Planned populations

- Core detailed window: quarterly CMS Federal IDR PUFs and corresponding supplemental tables for 2023 Q1 through 2025 Q4. These are 12 logical reporting quarters; the number and format of physical files must be verified from the publisher's inventory.
- Required supporting documents: PUF general information, supplemental tables general information, official data dictionary, disclaimer/user agreement, and background documents relevant to each release.
- Context only: 2022 launch-period reports and available 2026 aggregate updates, kept separate from detailed PUF records. Do not assume a 2026 detailed PUF exists.
- Regulatory interpretation: consult the official CMS process overview and rules when needed, using the rules applicable to the observation period.

The official portal was inspected read-only during planning on December 8, 2026. It listed the planned core quarters and supporting-document categories. This does not verify direct file access, complete content, terms, or revision precedence. Phase 1 must inventory each link and record the current page and document versions again before acquisition.

The acquisition used the refreshed `data/manifests/source_inventory_2026-12-09.json`, which contained the same 39 source URLs as the December 8 inventory. The prior read-only HTTP HEAD evidence is `data/manifests/head_probe.json`. The verified acquisition log is `data/manifests/acquisition_log_2026-12-09.jsonl`. See [`SOURCE_REGISTER.md`](SOURCE_REGISTER.md) for direct links and [`SOURCE_NOTES.md`](SOURCE_NOTES.md) for documentation limitations. All 39 files passed a separate size, SHA-256, signature, and archive-member audit. The original files are under ignored `data/raw/`.

## Commands prepared for Phase 1

Run `python -m src.discover --output data/manifests/<new-snapshot>.json` to create a new portal inventory snapshot; the default output path can be replaced only with explicit `--overwrite`. Run `python -m src.render_register --inventory <inventory> --manifest <acquisition-log>` to render the register, `python -m src.probe --output data/manifests/<new-probe>.json` for read-only HEAD checks, and `python -m src.acquire --inventory <inventory> --dry-run` for inventory validation. With explicit authorization, run `python -m src.acquire --inventory <inventory> --manifest <new-acquisition-log> --fetch` from the repository root. Verify with `python -m src.verify_acquisition --inventory <inventory> --manifest <acquisition-log>`. Raw bytes remain under ignored `data/raw/`; acquisition logs are versioned under `data/manifests/`.

## Phase 1 sequence

1. Inventory each official quarter and supporting document. Record source ID, publisher, landing and direct URLs, reporting period, publication/revision and as-of dates, format, and any missing or ambiguous items in [`SOURCE_REGISTER.md`](SOURCE_REGISTER.md). Do not infer physical file counts or dates from filenames.
2. Read the official general information, dictionary, and disclaimer/user agreement before processing or redistribution. Note access terms and any constraints on raw files, extracts, and a later dashboard.
3. For duplicate formats of the same release, select one canonical input only after the documentation is reviewed; reconcile a sample rather than concatenate formats. For multiple revisions, retain every acquired revision and document the authoritative analytical snapshot. Escalate a consequential source-selection change to the owner.
4. After explicit download authorization, use a reproducible, idempotent acquisition script to save original bytes under ignored `data/raw/`. Never overwrite a prior revision. Write manifest updates with retrieval UTC time, original filename, media type, byte size, SHA-256, archive members, documentation version, access terms, local relative path, download status, and notes.
5. Validate content signatures and ZIP integrity, detect HTML/error responses, and log HTTP errors. Reconcile acquired and missing items against the source register. Preserve raw files immutably; do not commit them.

## Exit gate and limits

Phase 1 exits with a verified official inventory, versioned manifest, archived documentation, hashes and integrity results, and a gap/error log. A link listing alone is insufficient. Source-row counts, field availability, grain, monetary units, compatibility, and KPI feasibility belong to Phase 2; no analytical conclusions are authorized by acquisition.
