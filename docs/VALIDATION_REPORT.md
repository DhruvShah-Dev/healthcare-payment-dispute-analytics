# Validation report

## Visual refresh check on 2026-12-28

| Check | Result |
|---|---|
| `python -B -m src.validate_cost_quality` | **PASS** using `data/manifests/powerbi_cost_quality_2026-12-28_v3.json`: 12 pages, 17 source files, 188 report files. The validator now also accepts Power BI's newer card visual. |
| `python -B -m src.validate_phase9_pbip` and `python -B -m src.validate_phase10_report` | **PASS** using `data/manifests/powerbi_phase9_2026-12-28_v23.json`: 6 pages, 60 visuals, 89 files, 4,702,403 starts, 4,482,968 closures, 3,484,207 decisions and the -41 gap. |
| `python -B -m pytest tests` | **25 passed**. |
| Semantic models | No differences from the committed versions apart from line endings. |
| Readmissions workbook | 11,720 rows, the total score, risk bands and priority counts match the source; no unexpected error cells. |

## HealthcareCostQuality report check on 2026-12-24

`python -B -m src.validate_cost_quality` **PASS** using `data/manifests/powerbi_cost_quality_2026-12-24_v2.json`: 12 pages, 143 visuals, 70 data visuals with alt text, 19 tables, 17 source files and 187 report files.

| Check | What it does |
|---|---|
| Files | Report files and source CSVs match their recorded hashes; no file is missing or unlisted. |
| Model | Tables, source paths and measure formulas match the build script. |
| Pages | Page order, names, the Overview list of pages, opening page, visual counts, reading order and alt text are as expected. Each visual uses fields that exist, from one table only. |
| Headline numbers | All 40 measures shown on cards are recalculated from the CSVs in plain Python and agree with the values read in Power BI Desktop, within display rounding. |

In a temporary copy it caught all 14 planted faults, and it passed unchanged and Windows line-ending copies.

Limits: it does not run Power BI, so it cannot see layout, filters or chart values. The source CSVs are not in Git, so a fresh clone must build them first.

## HealthcareIDR report audit on 2026-12-24

`python -B -m src.validate_phase10_report` **PASS** on the current six-page report, using `data/manifests/powerbi_phase9_2026-12-24_v22.json`: 88 files, 60 visuals, 27 data visuals with alt text, 4,702,403 starts, 4,482,968 closures, 3,484,207 decisions and the -41 gap.

The audit also requires that the manifest lists exactly the files present, that each page has the expected visuals, and that the report opens on Publisher overview. In a temporary copy it caught all seven planted faults: an edited file, an unlisted file, a wrong opening page, a deleted visual, a table from another population, missing alt text and a duplicated reading order.

This is a file and data audit. It does not test filter or no-data behavior in Power BI Desktop, so it does not complete the proposed Phase 10 release criteria.

## Phase 9 local Power BI report on 2026-12-12

**Authority:** D-0025 and D-0026. **Accepted project:** `powerbi/HealthcareIDR/HealthcareIDR.pbip` with `data/manifests/powerbi_phase9_2026-12-12_v18.json`. Earlier v1-v17 manifests are preliminary build/rendering iterations. The PBIP imports only the accepted, hashed Phase 5-8 aggregate CSVs. It contains five pages, 46 visuals, and nine disconnected tables; no source-population relationship or raw record is embedded in the versioned report.

| Check | Result |
|---|---|
| Source and report audit | `python -B -m src.validate_phase9_pbip` **PASS**. It checked four accepted source-manifest hashes, all accepted CSV hashes, 73 PBIP artifact hashes, 9 import row counts, single-population visual bindings, service-mix line accounting, financial eligibility and coverage, publisher throughput arithmetic, outcome-rate arithmetic, two duration eras, and the fixed -41 published/PUF difference. |
| Reconciled headline counts | 4,702,403 published dispute starts; 4,482,968 closures; 3,484,207 payment decisions; 3,484,166 PUF parent observations; 8,338,286 PUF service lines. Cards abbreviate millions for readability. The `other_recorded` service-code bucket has 4,482,178 lines; missing/marked codes have 114. |
| PBIP structure | `powerbi-report-author validate powerbi/HealthcareIDR/HealthcareIDR.pbip --no-schema --format text` **PASS: 0 errors, 0 warnings**. Schema fetching was disabled; this is a structural check, not a substitute for Desktop rendering. |
| Desktop rendering | A cache-free copy of v18 opened in Power BI Desktop. After **Refresh now**, all five pages rendered and `screenshot-all` reported zero failures. Local screenshots are ignored under `reports/phase9_2026-12-12_v18/screenshots/`. The observed service code bars rank by line count; the offer-gap, QPA-relative, outcome, and throughput trends render with distinct page colors. |
| Filters and interactions | On a cache-free v16 copy, the outcomes page Air ambulance selection changed the 2023 Q1 provider share from **73.7%** across categories to **89.3%**, matching the accepted Phase 7 rate; its fixed full-period default table did not change. On v17, selecting a recorded service code left the separate other/missing code cards unchanged after `NoFilter` interaction rules were added. v18 changed chart colors only; its page definitions retain those same filters and interaction rules. |
| Regression and Git safeguards | `python -B -m unittest discover -s tests -q` **PASS: 25 tests**. `python -B -m src.validate_operations_phase8 --manifest data/manifests/operations_phase8_2026-12-10_v3.json` **PASS** (36 period scopes, 24 duration scopes, 3,484,166 parents, 8,338,286 lines, -41 gap, zero duration conflicts). Phase 9 syntax compilation, `git diff --check`, and `git diff --exit-code -- codex.md` passed. No commit, push, or public release was run. |

**Gate verdict:** Phase 9 local implementation **ready for owner review**. The report presents descriptive counts, distributions, shares, and timing-field quality checks. It does not establish final KPIs, insurer loss, an additive financial total, a duration KPI, a financial service/geography ranking, or a cross-population join. Fresh Desktop opens require a local refresh; some tables scroll. Arbitrary empty filter combinations, accessibility, and independent release validation remain for a separately approved Phase 10 gate. Historical source revisions, QPA reliability, the 41-record difference, and final measure definitions remain unresolved.

### D-0027 handover recheck

The accepted report remains v18. `python -B -m src.validate_phase9_pbip` passed: five pages, 46 visuals, nine import tables, 73 hashed PBIP files, source rows of 12/24/24/628/20/20/24/3/24 by table order in the manifest, and the same 4,702,403 starts, 4,482,968 closures, 3,484,207 published determinations, 3,484,166 PUF parents, 8,338,286 lines, and -41 gap. `python -B -m unittest discover -s tests -q` passed 25 tests; the accepted Phase 8 validator passed 36 period scopes, 24 duration scopes, and zero duration conflicts. Phase 9 Python syntax compilation, `git diff --check`, and `git diff --exit-code -- codex.md` passed. A relative Markdown-link check found 112 links and zero broken targets after the handover edits. The PBIP structural validator reported zero errors and warnings, and the fresh Desktop render of v18 reported zero page screenshot failures; those are implementation evidence, not an independently executed Phase 10 release gate.

Git review included tracked changes and the 94 untracked nonignored files that `git diff` omits. At review time `main` and `origin/main` matched at `5f7ee0e4a0adfc9c2b1369141fc1fb0f7a900b96`. No raw-file SHA audit, final KPI verification, release validation, commit, push, or publication was performed in this handover.

## Phase 8 operations and prioritization feasibility on 2026-12-10

**Authority:** D-0022. **Input:** accepted Phase 4 `data/manifests/model_phase4_2026-12-09_v3.json`. **Accepted output:** `data/manifests/operations_phase8_2026-12-10_v3.json`, three hashed SQL files, and two ignored CSVs under `reports/phase8_2026-12-10_v3/`. The v1 and v2 manifests and ignored exports are retained as preliminary evidence; v2 added explicit wrong-era duration-label accounting, and v3 limits duration exports to audit counts.

| Check | Result and evidence |
|---|---|
| Build | `python -u -B -m src.operations_phase8 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase8_2026-12-10_v3 --manifest data/manifests/operations_phase8_2026-12-10_v3.json` **PASS**: 36 operations period/scope rows and 24 duration quarter/category rows. The builder checked publisher key coverage, unique source measures/scopes, model parent/line accounting, and parent linkage before export. |
| Independent validator | `python -B -m src.validate_operations_phase8 --manifest data/manifests/operations_phase8_2026-12-10_v3.json` **PASS**: 36 publisher scopes, 24 duration scopes, 3,484,166 parents, 8,338,286 lines, 0 duration conflicts, 0 wrong-era labels, retained -41 gap. It checked input/SQL/output hashes, 108 publisher values with source IDs and rows, total/category overlap, ratio arithmetic, Phase 2 profile counts, and a separate direct Parquet duration aggregation. |
| Fixtures and syntax | `python -B -m unittest tests.test_operations_phase8 -v` **2/2 PASS** for same-scope/zero-denominator throughput and consistent, missing, marked, mixed, conflicting, negative, fractional duration cases. `python -B -m unittest discover -s tests -q` **25/25 PASS**. `python -B -m py_compile src/operations_phase8.py src/validate_operations_phase8.py tests/test_operations_phase8.py` **PASS**. |
| Documentation and Git scope | `git diff --check` and `git diff --exit-code -- codex.md` **PASS**; 100 relative Markdown links had 0 broken targets. `git status --short` shows only local Phase 8 code, SQL, tests, metadata manifests, findings, and documentation changes. Raw/interim/processed data and generated CSVs remain ignored. No commit or push was run. |

**Gate verdict:** Phase 8 **PASS** for the approved descriptive throughput, duration feasibility audit, and priority-matrix feasibility verdict. Every modeled duration line is numeric and every parent is internally consistent in this snapshot, but 2023–24 and 2025 have different publisher definitions. No duration KPI, ranking, new closure-reason extraction, financial linkage, final KPI, dashboard, or publication was validated. The raw CMS files were not rehashed or reprofiled in this phase; the accepted Phase 4 inputs were hashed and independently queried. Historical source revisions, cross-quarter correction identity, QPA reliability, full 2025 CSV/XLSX cell equality, and the 41-record gap remain open. Owner review is the next gate before Phase 9.

### D-0023 next-session handover recheck

`python -B -m src.validate_operations_phase8 --manifest data/manifests/operations_phase8_2026-12-10_v3.json` **PASS** again for 36 publisher scopes, 24 duration scopes, 3,484,166 parents, 8,338,286 lines, 0 duration conflicts, and the retained -41 gap. `python -B -m unittest discover -s tests -q` **PASS: 25/25**; `python -B -m py_compile src/operations_phase8.py src/validate_operations_phase8.py tests/test_operations_phase8.py` **PASS**. A read-only documentation check found **103 relative Markdown links and 0 broken targets**. Both accepted v3 aggregate CSVs are present. A file-stat check found **39 raw files totaling 4,496,271,597 bytes**; it did not recompute their SHA-256 hashes.

`git diff --check` and `git diff --exit-code -- codex.md` **PASS**. The review covered eight modified tracked files and ten new nonignored files; `git diff --cached --stat` was empty. `main` and `origin/main` both resolved to `052b4db44edee68da7c26ec7cc94c21984578ac9`. Raw/interim/processed files and generated reports remain ignored. No commit, push, Phase 9 work, or public publication occurred. The proposed Phase 9 acceptance criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) are not an implementation authorization.

## Phase 7 descriptive dispute outcomes on 2026-12-10

**Authority:** D-0019. **Input:** accepted Phase 4 `data/manifests/model_phase4_2026-12-09_v3.json`. **Accepted output:** `data/manifests/outcomes_phase7_2026-12-10_v2.json` and five ignored aggregate CSVs under `reports/phase7_2026-12-10_v2/`. The preliminary v1 output is retained locally; v2's SQL and CSV hashes match v1.

| Check | Result and evidence |
|---|---|
| Build | `python -u -B -m src.outcomes_phase7 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase7_2026-12-10_v2 --manifest data/manifests/outcomes_phase7_2026-12-10_v2.json` completed. It wrote 217 source-label, 24 population, 198 outcome-ledger, 27 rate, and 78 default-rate rows. The builder checked unique parent keys and source-line accounting before export. |
| Independent validator | `python -B -m src.validate_outcomes_phase7 --manifest data/manifests/outcomes_phase7_2026-12-10_v2.json` **PASS**: 3,484,166 parents, 8,338,286 lines, 24 quarter/categories, 27 rate scopes, 0 outcome conflicts, 5 default conflicts, and retained -41 PUF/publisher gap. It checks input/SQL/output hashes, Phase 2 profile counts, source-label totals against a separate Parquet query, period-summary values, ledger partitions, pooled scopes, denominators, rates, and default strata. |
| Fixtures and syntax | `python -B -m unittest discover -s tests -v` **23/23 PASS**. The new fixture covers a multi-line parent, split decision, missing outcome, conflicting default labels, and directional denominator. `python -B -m py_compile src/outcomes_phase7.py src/validate_outcomes_phase7.py tests/test_outcomes_phase7.py` **PASS**. |
| Git and documentation | `git diff --check` and `git diff --exit-code -- codex.md` **PASS**. A read-only check found 86 relative Markdown links and 0 broken targets. Phase 7 code, SQL, both metadata manifests, findings, and documentation are local and uncommitted; generated CSVs remain ignored. |

**Gate verdict:** Phase 7 descriptive dispute outcomes **PASS** for the selected snapshot. Its rates are period-observation descriptions, not a final KPI or unique-lifetime-dispute probability. The QPA/offers population remains separate. This run did not rehash raw CMS files, repeat full source-row profiling, classify cross-quarter corrections, or resolve the 41-record gap. Owner review is required before Phase 8, final KPI publication, statistical modeling, Power BI, or external release. The Phase 6 sections below describe earlier gates.

### D-0020 next-session handover recheck

`python -B -m src.validate_outcomes_phase7 --manifest data/manifests/outcomes_phase7_2026-12-10_v2.json` **PASS** again for 24 quarter/category populations, 8,338,286 lines, 3,484,166 parents, 27 rate scopes, 0 outcome conflicts, 5 default conflicts, and the retained -41 gap. `python -B -m unittest discover -s tests -q` **PASS: 23/23**; `python -B -m py_compile src/outcomes_phase7.py src/validate_outcomes_phase7.py tests/test_outcomes_phase7.py` **PASS**. A read-only Markdown-link check found **89 relative links and 0 broken targets**. Local file-stat review found **39 raw files totaling 4,496,271,597 bytes** and all five accepted v2 CSVs present; no raw SHA-256 audit or source-row reprofiling was repeated. The Phase 7 validator verified the three accepted model-input hashes and all six SQL/five export hashes.

`git diff --check` and `git diff --exit-code -- codex.md` **PASS**. `main` and `origin/main` both resolved to `ae8c5e4e96f266ba0ed0cd41d1ed0050b4df164e`; seven tracked files were edited, and `git ls-files --others --exclude-standard` identified 12 new nonignored files. Raw/interim/processed data and generated reports remain ignored. No commit, push, Phase 8 implementation, or external publication occurred. Proposed Phase 8 checks in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) are not an implementation authorization.

## Phase 6 financial distributions on 2026-12-10

**Authority:** D-0016. **Input:** accepted Phase 4 `data/manifests/model_phase4_2026-12-09_v3.json`. **Accepted output:** `data/manifests/financial_phase6_2026-12-10_v2.json` and ignored CSVs in `reports/phase6_2026-12-10_v2/`. Preliminary v1 remains local for audit; v2 adds explicit coverage rows.

| Check | Result and evidence |
|---|---|
| Versioned build | `python -u -B -m src.financial_phase6 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase6_2026-12-10_v2 --manifest data/manifests/financial_phase6_2026-12-10_v2.json` **PASS**: six hashed SQL queries and six aggregate CSVs. Existing paths are refused. |
| Independent validator | `python -B -m src.validate_financial_phase6 --manifest data/manifests/financial_phase6_2026-12-10_v2.json` **PASS**: 8,338,286 source rows partitioned for each measure; 1,641,118 Phase 3 candidates; 1,707,963 eligible offer-gap rows; 1,979,423 eligible ratio rows; 22 coverage and 22 distribution rows. It checks source/model, SQL and export hashes; field-marker partitions; period/type row ledgers; eligible denominators and coverage fractions; QPA sensitivity bands; direct source counts for 2023 Q3 and 2025 Q4; and an independently queried overall gap median. |
| Source diagnostics | All 8,338,286 QPA/offers rows scanned. The primary Single population is 2,312,486 rows. No negative provider/plan/prevailing offers were observed; 86 nonpositive QPAs, 10,651 positive QPAs below $1, and 54 QPAs above $1 million were counted across all rows. No row with three numeric offer amounts had a prevailing offer different from both submitted offers by more than one cent. These are source observations, not a publisher certification of validity. |
| Fixture and syntax tests | `python -B -m unittest discover -s tests -v`: **22/22 PASS**, including a new synthetic fixture for separate denominators, zero offer inclusion, missing values, and type/period exclusions. `python -B -m py_compile src/financial_phase6.py src/validate_financial_phase6.py`: **PASS**. |

**Gate verdict:** Phase 6 descriptive distributions **PASS** for the selected portal snapshot. The extreme recorded offer gaps and QPA-relative ratios remain in the primary distributions; sensitivity bands are separate diagnostics. No additive sum, final KPI, Phase 7 analysis, dashboard, or publication was run. The Phase 6 build did not rehash raw CMS files or reprofile raw source rows; it hashed and scanned the accepted Phase 4 QPA Parquet. Historical revision completeness, QPA reliability, and the unrelated 41-record service-detail/publisher gap remain unresolved. Owner review is the next gate.

### D-0017 next-session handover recheck

`python -B -m src.validate_financial_phase6 --manifest data/manifests/financial_phase6_2026-12-10_v2.json` **PASS** again for 8,338,286 QPA rows, 1,641,118 Phase 3 candidates, 1,707,963 gap-eligible rows, 1,979,423 ratio-eligible rows, and 22 distribution rows. `python -B -m unittest discover -s tests -q` **PASS: 22/22**; `python -B -m py_compile src/financial_phase6.py src/validate_financial_phase6.py` **PASS**. `git diff --check` and `git diff --exit-code -- codex.md` passed. A read-only documentation check found **79 relative links and 0 broken targets**. A file-stat check found **39 raw files totaling 4,496,271,597 bytes**; it did **not** recompute raw SHA-256 hashes or rescan source rows. The validator did verify the accepted Phase 4 QPA Parquet hash and all Phase 6 SQL/output hashes. `main` and `origin/main` matched at `f462cf48551d358c9994788650e658858d026e42`; all Phase 6 changes remain local. The Git review included untracked files, which ordinary `git diff` omits. No commit, push, Phase 7 execution, or external publication occurred.

**As of:** 2026-12-10
**Scope:** The current Phase 6 gate is recorded above. Historical sections below record Phases 0–5. Final KPI implementation, additive financial totals, inferential analysis, and release validation are **NOT RUN**.

## Checks actually performed

| Check | Result | Command or evidence |
|---|---|---|
| Phase 1 source inventory and raw integrity | Previously PASS: 39 acquired files, 4,496,271,597 bytes; independent size/SHA-256/signature/archive-member audit | `data/manifests/acquisition_log_2026-12-09.jsonl`; prior `python -u -m src.verify_acquisition` result in `PROJECT_STATUS.md` |
| Current raw presence and byte size | PASS: 39/39 files present and size matched acquisition manifest | Read-only Python manifest/file-stat check on December 9; full SHA-256 audit was **not rerun** in Phase 2 |
| Core input coverage | PASS: 12 PUFs and 12 supplemental files; 36 canonical PUF groups and 60 supplemental tabs | `python -u -B -m src.profile_sources`; `python -u -B -m src.profile_supplemental`; profile JSONs under `data/manifests/` |
| PUF row accounting | PASS: 8,338,286 service-detail rows and 8,338,286 QPA/offers rows; 0 wholly blank, short, or long rows | `profile_2026-12-09.json`; `python -B -m src.validate_profile` |
| 2025 duplicate-format comparison | PASS: all 12 CSV groups matched XLSX sheet-total metadata, normalized headers, and 100 corresponding rows per group | `python -u -B -m src.reconcile_2025`; `reconciliation_2026-12-09.json`. Four initial date-format flags in the main profile were resolved by the separate normalized comparison. |
| Supplemental table layout | PASS: all 12 workbooks, five tabs each, and 14 numbered table headings per workbook inventoried | `python -u -B -m src.profile_supplemental`; `supplemental_profile_2026-12-09.json` |
| Publisher-total comparison | PASS as a completed comparison; **41-record difference remains** between 3,484,207 published determinations and summed PUF distinct disputes | `python -u -B -m src.reconcile_counts`; `count_reconciliation_2026-12-09.json`; quarter details in `DATA_GRAIN.md` |
| Monetary source screening | PASS: all 12 QPA/offers groups audited for syntactic numeric coverage, zero/negative/small/large source values, and line-item-type availability | `python -u -B -m src.profile_amounts`; `amount_feasibility_2026-12-09.json` |
| Evidence consistency | PASS: source counts, row/field accounting, format checks, published-difference arithmetic, and amount coverage reconciled | `python -B -m src.validate_profile --manifest-dir data/manifests` returned `PASS: 24 core source profiles, 8338286 service-detail rows, 12 quarterly supplemental and amount audits, 12 matched 2025 format checks` |
| Local fixture tests | PASS: 11 tests | `python -B -m unittest discover -s tests -v`; covers acquisition safety, family naming, markers/keys, duplicate-format differences, and amount eligibility |
| Python syntax | PASS | `python -B -m py_compile src/profile_sources.py src/reconcile_2025.py src/profile_supplemental.py src/reconcile_counts.py src/profile_amounts.py src/render_profile_docs.py src/validate_profile.py` |
| Git/raw-file safeguards | PASS: no commits; raw directory ignored | `git status --short --branch` reported “No commits yet on main”; `data/raw/` remains ignored |

## Interpretation and unresolved checks

An initial full-profile attempt stopped during 2025 Q1 XLSX cleanup with Windows `WinError 32`; it produced no completed profile. The reader now closes worksheet generators before deleting its working copy, and the rerun completed all 24 sources. A resumable checkpoint was added so a later interruption retains completed aggregate profiles. The abandoned ignored temporary directory was removed after verifying its path was inside `data/tmp/`.

The 2025 format check samples 100 rows per group and trusts workbook row-count metadata; full cell-by-cell equivalence is **not verified**. The Phase 2 profile checks current file sizes and source provenance but does not repeat Phase 1's 4.5 GB hash audit. The publisher-total difference of 41 records is retained, not forced to match. Cross-quarter IDs may include corrections; the audit does not classify each reuse. QPA reliability, monetary comparability, bundled-component additivity, and source values above screening thresholds require explicit Phase 3 rules and owner review. Historical revisions missing from the current portal inventory remain unverified.

**Gate verdict:** Phase 2 profiling and its documented acceptance checks passed for the selected source snapshot. Analytical modeling, final KPI definitions, and publication are **not approved or validated**. Owner review is the next gate.

## Handover recheck on 2026-12-09

The handover review reran `python -B -m src.validate_profile --manifest-dir data/manifests` (**PASS: 24 core profiles, 8,338,286 service-detail rows, 12 supplemental/amount audits, 12 matched 2025 format checks**) and `python -B -m unittest discover -s tests -v` (**11/11 passed**). A read-only manifest/file-stat check found **39/39** raw files present with matching sizes, totaling **4,496,271,597 bytes**. No full SHA-256 or source-row scan was repeated for the handover.

A local Markdown-link check across the six updated handover, quality, KPI, and validation documents found **0 broken relative file links**.

`git rev-list --all --count` returned **0**. `git diff --stat` and `git diff --cached --stat` returned no tracked changes because there are no tracked files; `git ls-files --others --exclude-standard` supplied the nonignored review inventory. `git status --short --ignored` showed `data/raw/` ignored. No commit, push, or next-phase execution occurred during this handover.

## Phase 3 validation on 2026-12-09

**Approved scope:** D-0008. **Accepted machine evidence:** `data/manifests/staging_2026-12-09_v2.json`; local Parquet under ignored `data/interim/phase3_2026-12-09/`. Rules and commands are in [`TRANSFORMATION_RULES.md`](TRANSFORMATION_RULES.md) and [`STAGING_RUNBOOK.md`](STAGING_RUNBOOK.md).

| Check | Result and evidence |
|---|---|
| Core raw integrity before staging | PASS: `python -u -B -m src.stage_sources` recomputed and matched SHA-256 for all 24 core PUF and supplemental files. The 15 other context/document artifacts were not rehashed in Phase 3. |
| Source-to-stage accounting | PASS: `python -u -B -m src.validate_stage --manifest data/manifests/staging_2026-12-09_v2.json` checked all 104 profiled groups/tabs. Manifest totals are 16,679,215 input = 16,679,215 staged + 0 quarantined: 16,676,572 PUF data rows and 2,643 layout rows. |
| Source identity and lineage | PASS: validator checked PUF source ID, period, raw SHA-256, tab, row counts, and distinct source-row IDs; layout source identity and Parquet metadata also matched. |
| Detail grain and cross-quarter reuse | PASS: staged detail dispute and DLI key counts match the Phase 2 profile; 0 within-group key collisions were found. The validator reproduced 960,213 period/dispute groups with multiple DLIs and 0 period/DLI IDs shared across the two service-detail tabs. The separate reuse table has 3,310 dispute IDs and 8,649 DLI IDs observed in multiple quarters. These are flags, not correction classifications. |
| Monetary screen | PASS: 1,641,118 QPA/offers rows meet the conservative single-item numeric screen. The validator found 0 flagged candidates with a missing offer/prevailing amount, nonpositive QPA, non-single type, or 2023 Q1–Q2 period. This is syntactic coverage only. |
| Published counts | PASS as a comparison: the three source-labeled period measures per supplemental workbook match the Phase 2 published-count extraction. The PUF detail remains 41 determinations below Table 5 across the full window; this unresolved source-population gap was not forced to zero. |
| Fixture tests and syntax | PASS: `python -B -m unittest discover -s tests -v` ran 16 tests; `python -B -m py_compile src/stage_sources.py src/validate_stage.py` passed. |
| Git/raw safeguards | PASS: `git rev-list --all --count` returned 0; `git status --short --ignored` shows `data/raw/` and `data/interim/` ignored. No commit or push was made. |

**Failed gate retained:** The first staging run produced `staging_2026-12-09.json` with 96 entries. `src.validate_stage` failed its core-tab coverage check because eight PUF workbook `Contents` tabs had not been staged. The implementation was corrected, the missing layout tabs were added, and a new v2 manifest was written. Neither raw source bytes nor the first manifest were overwritten.

**Gate verdict:** Phase 3 staging and its documented checks **PASS** for the selected portal snapshot. Phase 4 relational/semantic modeling, final KPI calculation, monetary additivity, statistical analysis, Power BI, and publication are **NOT RUN**. Historical revisions outside the portal snapshot, the 41-count difference, unclassified cross-quarter corrections, QPA reliability, and full 2025 CSV/XLSX cell equivalence remain unresolved.

## Next-session handover recheck on 2026-12-09

| Check | Result and limit |
|---|---|
| Accepted staging evidence | Reran `python -u -B -m src.validate_stage --manifest data/manifests/staging_2026-12-09_v2.json`: **PASS** for 104 files, 16,676,572 PUF rows, 2,643 layout rows, 1,641,118 candidate-screen rows, 0 detail key collisions, 960,213 period/dispute groups with multiple DLIs, 0 cross-tab DLI IDs, 3,310 reused dispute IDs, 8,649 reused DLI IDs, and the retained -41 published-total gap. |
| Manifest row ledger | Read-only JSON sum: 16,679,215 input = 16,679,215 staged + 0 quarantined. Screen-reason counts total the 8,338,286 QPA/offers rows; they describe ordered screening outcomes, not error exclusions. |
| Tests and syntax | `python -B -m unittest discover -s tests -v`: **16/16 PASS**. `python -B -m py_compile src/stage_sources.py src/validate_stage.py`: **PASS**. |
| Local raw/interim presence | Read-only file-stat check: **39** raw files, **4,496,271,597** combined bytes; no `.part` file under the accepted interim root. The handover did **not** repeat the full SHA-256 scan or all source-row reads. The Phase 3 run did hash all 24 core raw files before staging. |
| Git scope | `git rev-list --all --count`: **0**. `git diff --stat` and `git diff --cached --stat`: empty because no files are tracked yet. `git ls-files --others --exclude-standard` supplied the review inventory; `git status --short --ignored` showed raw and interim data ignored. No commit or push was made. |
| Documentation links | Local relative-link check across nine handover and supporting Markdown files found **0 broken links**. |

**Handover verdict:** Phase 3 remains complete for the approved working snapshot. The current request changed documentation only; Phase 4 and all downstream analysis remain **NOT STARTED**. The accepted v2 manifest is the source of truth for staging; the earlier 96-entry manifest is retained solely as a failed-gate audit record.

## Phase 4 model validation on 2026-12-09

**Authority:** D-0010. **Input:** accepted `data/manifests/staging_2026-12-09_v2.json`. **Accepted output:** `data/manifests/model_phase4_2026-12-09_v3.json` and ignored Parquet under `data/processed/phase4_2026-12-09_v2/`. The first v1 build passed validation but embedded SQL in Python. The v2 build used versioned SQL with recorded hashes; v3 is a metadata-only revision making the SQL paths relative. All three manifests remain for audit. Earlier sections above are historical records; their statements that Phase 4 had not started were true at the time of those handovers.

| Check | Result and evidence |
|---|---|
| Model build | `python -u -B -m src.model_phase4 --stage-manifest data/manifests/staging_2026-12-09_v2.json --root data/processed/phase4_2026-12-09_v2 --output data/manifests/model_phase4_2026-12-09_v2.json` completed: 8,338,286 service-detail lines, 3,484,166 quarter/tab dispute parents, 8,338,286 separate QPA/offers rows, 108 publisher measure/scope rows. The manifest was written after all four Parquet files. The accepted v3 manifest changes only SQL path metadata. |
| Read-only model validator | `python -u -B -m src.validate_model --manifest data/manifests/model_phase4_2026-12-09_v3.json` **PASS**. It checked manifest/Parquet counts, line and parent key uniqueness, complete parent/line relationships and counts, two-way source-row-ID set equality with staging, unique lineage, reuse flags, duration labels, independent QPA business-key absence, period scope/total arithmetic, source period rows, 1,641,118 candidate-screen rows, and the retained -41 published-total gap. |
| Independent count cross-check | A separate read-only Python calculation summed Phase 2 profile tab row counts and distinct dispute counts: 8,338,286 detail rows and 3,484,166 parent keys, both matching the model manifest. This is independent aggregate evidence, not a second full source-row scan. |
| Portable manifest reproducibility | `src.normalize_model_manifest` reproduced the accepted v3 manifest byte-for-byte from v2 in a temporary directory (`MATCH`). It changed only SQL path metadata; SQL hashes and model Parquet remained unchanged. |
| Unit and syntax checks | `python -B -m unittest discover -s tests -v`: **19/19 PASS**, including three new model safety tests. `python -B -m py_compile src/model_phase4.py src/validate_model.py`: **PASS**. An initial syntax run caught a closing-bracket error in the new builder; it was corrected before the model build and all final checks passed. |

**Gate verdict:** Phase 4 structural modeling **PASS** for the selected portal snapshot. The QPA/offers population remains unlinked to service detail. The 41-count difference is retained, cross-quarter reuse is flagged but not classified, and monetary candidate coverage is not proof of comparability or additivity. No final KPI, dollar total, analytical finding, Power BI report, or publication was produced. This Phase 4 run did not rehash all raw sources or rerun the full Phase 3 source-row scan; it used the previously validated staging manifest and compared modeled lineage against staged Parquet. Owner review is required before Phase 5.

## Phase 4 next-session handover recheck on 2026-12-09

| Check | Result and limit |
|---|---|
| Accepted model validation | Reran `python -u -B -m src.validate_model --manifest data/manifests/model_phase4_2026-12-09_v3.json`: **PASS** for 8,338,286 DLI lines, 3,484,166 quarter/tab parents, 8,338,286 separate QPA/offers rows, 108 period measure/scope rows, 960,213 multi-DLI parents, 0 cross-tab DLI IDs, 1,641,118 monetary-screen candidates, and the retained -41 published determination gap. The validator now asserts the multi-DLI and cross-tab DLI counts against the Phase 2 profile directly. |
| Tests and syntax | `python -B -m unittest discover -s tests -v`: **19/19 PASS**. `python -B -m py_compile src/model_phase4.py src/validate_model.py src/normalize_model_manifest.py`: **PASS**. |
| Local data presence | Read-only file-stat check: **39** raw files totaling **4,496,271,597** bytes; **0** incomplete `.part` files in the accepted model output directory. This handover did not recompute raw SHA-256 or rescan every source row. |
| Documentation links | A read-only check of 54 Markdown links across nine current handover/supporting files found **0** broken relative file links. |
| Git scope and destination | `git rev-list --all --count`: **0**; `git ls-files --others --exclude-standard`: **62** nonignored untracked files. `git diff --stat` and `git diff --cached --stat` are empty because no baseline commit exists. `git status --short --ignored` shows raw, interim, and processed data ignored. `git remote -v` is empty. `gh auth status` showed an authenticated `DhruvShah-Dev` account, but `gh repo view DhruvShah-Dev/healthcare-payment-dispute-analytics` could not resolve a repository. No commit, remote creation, push, or Phase 5 work was performed. |

**Handover verdict:** Phase 4 remains complete and validated for the selected snapshot. D-0011 authorized documentation and review only. Git publication requires a selected destination and visibility plus separate owner approval of the reviewed commit/push scope. The proposed Phase 5 criteria in `PROJECT_PLAN.md` are not an implementation authorization.

## Git publication verification on 2026-12-09

After D-0012 authorization, `python -B -m unittest discover -s tests -v` passed **19/19** tests; Python syntax checks passed. `.gitattributes` pins `*.sql` to LF. A read-only byte comparison confirmed each staged SQL blob and working SQL file matched the SHA-256 in the accepted v3 model manifest. The initial commit included 63 nonignored project files and excluded raw, interim, and processed data. `git -c core.whitespace=-blank-at-eol diff --cached --check` passed; the default whitespace check reported only intentional two-space Markdown line breaks, including in unchanged canonical `codex.md`.

`gh repo create DhruvShah-Dev/healthcare-payment-dispute-analytics --private --source . --remote origin --push` succeeded. `gh repo view` confirmed the repository is private with default branch `main`; local `HEAD` and `origin/main` both resolved to `b4238c9d2a9b52700f2280065baa869c23104a14` immediately after the first push. This documentation update is a follow-up record, so verify the final branch tip separately. No Phase 5 work or public release occurred.

## Phase 5 descriptive validation on 2026-12-10

**Authority:** D-0013. **Input:** accepted Phase 4 `data/manifests/model_phase4_2026-12-09_v3.json`. **Accepted output:** `data/manifests/eda_phase5_2026-12-10_v2.json` with ignored CSVs in `reports/phase5_2026-12-10_v2/`. The preliminary v1 export is retained locally; v2 records output hashes and distinguishes source values from other/missing buckets.

| Check | Result and evidence |
|---|---|
| Aggregate build | `python -u -B -m src.eda_phase5 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase5_2026-12-10_v2 --manifest data/manifests/eda_phase5_2026-12-10_v2.json` completed. It exported 108 publisher rows, 24 quarter/category population rows, 44,786 dimension rows, and 628 mix-summary rows. |
| Independent aggregate validator | `python -B -m src.validate_eda --manifest data/manifests/eda_phase5_2026-12-10_v2.json` **PASS**. It matched all 24 PUF line/parent counts to the Phase 2 profile, matched publisher rows to Phase 4 Parquet, verified overlapping category-total arithmetic, reconciled every dimension and displayed bucket to the line denominator, checked hashes, and retained the -41 determination gap. |
| Phase 4 prerequisite | `python -u -B -m src.validate_model --manifest data/manifests/model_phase4_2026-12-09_v3.json` **PASS** for 8,338,286 lines, 3,484,166 parents, 8,338,286 separate QPA/offers rows, and 108 publisher rows; it retained the -41 gap. |
| Tests and syntax | `python -B -m unittest discover -s tests -v`: **21/21 PASS**. `python -B -m py_compile src/eda_phase5.py src/validate_eda.py`: **PASS**. |

**Gate verdict:** Phase 5 descriptive volume and mix exploration **PASS** for the selected source snapshot. Observations and limitations are in [`EDA_FINDINGS.md`](EDA_FINDINGS.md). No raw-file hash audit or source-row reprofiling was repeated. The 41-record difference, cross-quarter correction classification, historical revision completeness, monetary comparability, and final KPI definitions remain unresolved. Owner review is required before Phase 6 financial analysis or any further downstream work. No commit, push, or public release was performed in Phase 5.

## Phase 5 next-session handover recheck on 2026-12-10

| Check | Result and limit |
|---|---|
| Accepted aggregate evidence | Reran `python -B -m src.validate_eda --manifest data/manifests/eda_phase5_2026-12-10_v2.json`: **PASS** for 24 quarter/category populations, 8,338,286 lines, 108 publisher rows, 44,786 detailed dimension rows, 628 displayed mix rows, and the retained -41 gap. The validator checks model, SQL, and CSV hashes against the accepted manifest. |
| Tests and syntax | Reran `python -B -m unittest discover -s tests -v`: **21/21 PASS**. `python -B -m py_compile src/eda_phase5.py src/validate_eda.py`: **PASS**. |
| Documentation links | A read-only check of 69 relative Markdown links across `README.md` and `docs/*.md` found **0** broken local targets. |
| Git scope | `git diff --check` **PASS**. `git status --short --branch` shows the Phase 5 files and handover edits local on `main`; generated `reports/` outputs remain ignored. `HEAD` and `origin/main` matched `e011c24727b134b6ee4b72c4b542a6ec08d3dbd6` at the prior local comparison. No commit or push was run. |

**Handover verdict:** The accepted Phase 5 result remains validated. This handover adds documentation only; it does not rerun source acquisition, raw SHA-256 auditing, full source-row profiling, or the Phase 4 validator. The Phase 4 validator had passed during Phase 5 implementation. Proposed Phase 6 checks in `PROJECT_PLAN.md` are not an implementation approval.
