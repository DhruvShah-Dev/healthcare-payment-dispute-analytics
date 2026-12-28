# Project status

## Power BI visual refresh and readmissions workbook (2026-12-28)

At the owner's request for a clearer, consistent look, the three reports (`HealthcareIDR`, `HealthcareCostQuality`, `ScreeningOpportunity`) were rebuilt with one theme, card style and set of colours, applied by `src/pbip_polish.py`. Measures, tables, sources and populations did not change: the semantic models have no differences apart from line endings. Two card labels now read "Clear decisions" and "Clear share of all decisions". The current manifests are `data/manifests/powerbi_phase9_2026-12-28_v23.json` and `data/manifests/powerbi_cost_quality_2026-12-28_v3.json`; earlier ones are kept.

The CMS readmissions workbook was rebuilt with a dashboard, priority list, hospital lookup, PivotTables and editable cutoffs. The scoring thresholds did not change. Twenty hospitals with no region now take it from their state.

**Verification:** see [VALIDATION_REPORT.md](VALIDATION_REPORT.md). All 21 report pages were viewed in Power BI Desktop. After a last small slicer change, only four pages were viewed again. **NOT VERIFIED:** filter combinations and accessibility. Desktop still shows "Apply changes" after the first refresh of `HealthcareIDR`.

`codex.md`, raw files and core methodology did not change. The owner then asked for these changes to be committed and pushed (decision D-0038). README text and report images were then updated to match (decision D-0039).

## Power BI full visual rebuild, v20 (2026-12-13)

At the owner's request ("complete rebuild with colors and professionalism"), the PBIP was rebuilt visually within the D-0025/D-0026 descriptive scope. New design system: navy header band per page, colour-accented KPI cards, white bordered chart panels on a soft canvas, styled tables, one colour per concept (started blue, closed navy, decisions/provider teal, ratio amber, caveat coral), a note strip per page, zero-based line axes, native chart titles, and a sixth "About the data" page (sources, three populations, reading guide, limits). The overview adds a Closed / started card and a separate payment-decisions column chart; the outcomes page adds three cards using existing measures. No source table, measure, population separation, KPI or methodology changed. The accepted build is `data/manifests/powerbi_phase9_2026-12-12_v20.json` (now 6 pages, 60 visual files); v18/v19 are retained as earlier iterations.

**Verification:** `python -B -m src.validate_phase9_pbip` passed for v20 with unchanged reconciled totals; all 60 visual files and the new page passed a structural JSON-schema check; a layout check found no out-of-bounds or unintended overlapping visuals; 25 tests passed. **NOT VERIFIED:** Power BI Desktop rendering (no desktop-control tool was available); styling properties such as card callout sizes, table header colours, slicer dropdown mode and line widths have not been seen rendered. Open the PBIP, Refresh now, Apply changes, and inspect all six pages. Nothing was committed or pushed.

## STAR README and dashboard figures (2026-12-12)

The owner requested a concise, paper-style root README using Situation, Task, Action, and Result without implementation-phase narration. `README.md` now centers the business question, method, three population-qualified observations, and limitations. Three screenshots captured from the existing local web dashboard were added under `docs/images/` for published activity, recognized-side outcomes, and Single-item offer gaps. No analytical calculation, source, raw file, dashboard code, or core methodology was changed. This was initially a local presentation edit; the owner subsequently authorized a scoped push to private `main` under D-0031. No deployment or public release was authorized.

## GitHub README and ignore audit (2026-12-12)

The owner requested a complete professional README and a lean Git scope. The root `README.md` now documents the verified analytical scope, separate source populations, observed accounting, dashboard entry points, reproduction path, limitations, source links, and suggested GitHub topics. `.gitignore` now excludes the web dashboard's aggregate data snapshot, unused starter content helpers, local offline exports, Node dependencies, caches, coverage, and logs in addition to already ignored raw/processed/report data. The web dashboard snapshot builder records a stable app ID, so `web-dashboard/src/data.json` can be regenerated from the accepted CSVs after its hash checks. No tracked raw or generated report artifact was found in the Git audit; no tracked file was removed. Existing Power BI and Phase 10 work was left untouched. No commit, push, or public release was performed.

## Local interactive web dashboard (2026-12-12)

The owner requested an interactive dashboard outside Power BI with restrained text. A local four-view web dashboard now lives under [`web-dashboard/`](../web-dashboard/README.md), using only the accepted Phase 5–8 aggregate exports. It covers publisher activity, observed service codes, dispute-parent outcomes, and independent Single-item reimbursement distributions. It does not introduce final KPIs, a cross-population join, financial ranking, or publication. The snapshot builder verifies all five input CSV hashes against their accepted manifests. Existing Power BI and Phase 10 working-tree changes were left in place.

**Verification:** The Data app split build passed. A local Chromium preview rendered all four views without page errors. Selecting Air ambulance changed 2025 Q4 starts to 11,617 and the outcome view to 94.3% provider share; selecting 2023 Q1 service mix showed 65,271 emergency/non-emergency lines. The reimbursement measure selector showed a 4.65× 2025 Q4 median selected-offer/QPA ratio. A 390px mobile preview had no horizontal page overflow. These are interaction checks of the local artifact, not Phase 10 independent release certification.

**Limits:** The app is local and descriptive. The accepted source caveats and 41-record gap remain. Core methodology, `codex.md`, and raw files were not changed. No commit, push, or public release was made for this dashboard.

## Phase 9 local Power BI implementation (2026-12-12)

**Current phase:** Phase 9 local report complete for owner review under D-0025 and D-0026. The accepted build is `data/manifests/powerbi_phase9_2026-12-12_v18.json`; v1-v17 are preliminary build/rendering iterations. The [PBIP](../powerbi/HealthcareIDR/HealthcareIDR.pbip) has five pages, 46 visuals, and nine disconnected import tables sourced from accepted Phase 5-8 aggregate CSVs. Page headings and table labels use plain language; compact cards, ranked bars, trend lines, and a restrained navy/teal/blue/amber palette support quick reading. These are descriptive measures, not final KPIs.

`python -B -m src.validate_phase9_pbip` passed accepted source and artifact hashes, separate-population visual bindings, complete service-mix accounting, financial eligibility/coverage, outcome-rate arithmetic, and the retained 41-record gap. It reconciled 4,702,403 published starts, 4,482,968 closures, 3,484,207 payment decisions, 3,484,166 PUF parent observations, and 8,338,286 service lines. The PBIP structural validator found 0 errors and 0 warnings; 25 repository tests and the accepted Phase 8 validator also passed. A fresh cache-free Desktop copy refreshed and rendered all five pages. Selecting Air ambulance on the outcomes page changed 2023 Q1 provider share from 73.7% to 89.3%, while the fixed full-period default table stayed unchanged. Exact commands and evidence are in [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

**Limits and next gate:** The first Desktop open needs Refresh now and Apply changes. Large tables scroll, and arbitrary empty filter combinations and accessibility were not independently exercised; those belong in Phase 10 release checks. The report has no final KPI, additive financial total, duration KPI, service/geography financial ranking, or cross-population join. At the D-0027 handover, no commit, push, public release, or Phase 10 work had occurred. `codex.md` and raw source files were not edited. Owner review of this local report is the next gate.

### D-0027 next-session handover

**Completed local scope:** The accepted v18 PBIP, `powerbi/README.md`, Phase 9 builder and independent validator under `src/`, and 18 Phase 9 manifests are present. Manifests v1-v17 document preliminary iterations; only v18 is the accepted build. The tracked documentation edits are `README.md`, `docs/DECISION_LOG.md`, `docs/KPI_DEFINITIONS.md`, `docs/PROJECT_PLAN.md`, `docs/PROJECT_STATUS.md`, and `docs/VALIDATION_REPORT.md`; this handover also updates `docs/DATA_QUALITY_REPORT.md`. Git reports 94 untracked nonignored files: 18 manifests, 74 files under `powerbi/` (including its README), and two Python files. Ordinary `git diff` excludes those untracked files. At this review, local `main` and `origin/main` both point to `5f7ee0e4a0adfc9c2b1369141fc1fb0f7a900b96`; Phase 9 remains uncommitted.

**Verified boundary:** Accepted Phase 5-8 aggregate hashes, v18 PBIP hashes, displayed population alignment, the five-page Desktop render, and regression checks are recorded in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). No raw-source rehash or new source-quality certification was performed in Phase 9. The 41-record determination difference, QPA reliability, historical revision completeness, cross-quarter correction identity, and full 2025 CSV/XLSX cell equality remain unresolved. `DataRoot` is a local path that must be changed if the repository moves; ignored aggregate CSVs must be available for refresh.

**Proposed next task, not started:** Obtain owner review of the local report and evidence. If approved separately, define a Phase 10 independent release-validation scope using the acceptance criteria in [PROJECT_PLAN.md](PROJECT_PLAN.md). Final KPI definitions, a duration measure, financial prioritization, and public publication remain separate owner decisions.

**Later Git authorization:** D-0028 separately authorizes the reviewed Phase 9 project files to be committed and pushed directly to the existing private `main`. The uncommitted Git inventory above describes the D-0027 handover before that authorization; check Git for the resulting commit and remote tip. D-0028 does not authorize Phase 10, public release, or final KPI definitions.

## Historical Phase 8 handover

**As of:** 2026-12-10
**At that handover:** Phase 8 operations and prioritization feasibility was complete for the selected portal snapshot; owner review preceded Phase 9.
**Canonical contract:** [`codex.md`](../codex.md)  
**At that handover:** Prior approvals through Phase 8 were recorded in `DECISION_LOG.md`; Phase 9 authorization came later under D-0025.

## Historical Phase 8 handover

D-0022 authorized publisher counts and same-quarter throughput, a business-day duration feasibility audit, and a priority-matrix feasibility verdict. The accepted local evidence is `data/manifests/operations_phase8_2026-12-10_v3.json`, three SQL files under `sql/phase8/`, and two ignored CSVs under `reports/phase8_2026-12-10_v3/`. The v1 and v2 manifests and outputs remain preliminary audit evidence. [`OPERATIONS_FINDINGS.md`](OPERATIONS_FINDINGS.md) states the definitions, observations, and limits. The independent validator passed 36 publisher period/scope rows and 24 duration quarter/category rows. It reconciled 3,484,166 parents and 8,338,286 lines, found 0 duration conflicts or wrong-era labels, and retained the -41 PUF/publisher determination gap. The full suite passed 25 tests; see [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Git state at this Phase 8 handover:** `main` and `origin/main` matched at `052b4db44edee68da7c26ec7cc94c21984578ac9` before Phase 8 edits. Phase 8 code, SQL, test, manifest, findings, and documentation are local uncommitted work; generated CSVs remain ignored. D-0021's Phase 7 private push is complete. No commit, push, public release, final KPI, additive financial total, duration KPI, ranking, or dashboard was made under D-0022. The older Phase 7 sections below retain their historical pre-push wording.

**Next gate:** owner review of Phase 8 evidence and a separate Phase 9 plan. The dashboard proposal needs explicit decisions about which descriptive measures may be shown, final KPI labels and denominators, and how to represent unavailable duration and priority views. Historical source revisions, cross-quarter correction identity, QPA reliability, full 2025 CSV/XLSX cell equality, and the 41-record difference remain unresolved.

### D-0023 next-session documentation and Git handover

**Completed in this session:** D-0022 implemented a 36-row publisher period/scope ledger with same-quarter closure-to-initiation throughput, a 24-row dispute-parent duration coverage/consistency audit, and a documented feasibility verdict deferring a financial service/geography priority matrix. The source-aligned duration interpretation was clarified from the archived CMS general information: before 2025 the measure starts at certified IDR entity assignment; from 2025 Q1 it starts at dispute initiation. The accepted v3 export contains audit counts only. D-0023 authorizes this handover and Git review, not Phase 9 work.

**Created:** `src/operations_phase8.py`, `src/validate_operations_phase8.py`, `tests/test_operations_phase8.py`, three `sql/phase8/*.sql` files, `docs/OPERATIONS_FINDINGS.md`, and `data/manifests/operations_phase8_2026-12-10_v1.json`, `_v2.json`, and `_v3.json`. The v1/v2 manifests and ignored exports are preliminary audit artifacts; v3 is accepted. Two aggregate CSVs per version remain local under ignored `reports/phase8_2026-12-10_v*/`. **Modified:** `README.md`; `docs/PROJECT_STATUS.md`, `DECISION_LOG.md`, `PROJECT_PLAN.md`, `DATA_DICTIONARY.md`, `DATA_QUALITY_REPORT.md`, `KPI_DEFINITIONS.md`, and `VALIDATION_REPORT.md`. `AGENTS.md`, `codex.md`, raw files, prior accepted manifests/SQL, and the accepted Phase 4 model inputs were not edited.

**Verified evidence and assumptions:** The accepted v3 manifest hashes the three Phase 4 Parquet inputs, three SQL files, and two CSV outputs. Its independent validator passed all 36 publisher scopes and 24 duration scopes, 3,484,166 parents, 8,338,286 lines, 0 duration conflicts or wrong-era labels, and the retained -41 determination gap. All 25 tests and Phase 8 syntax checks passed. The selected portal-linked snapshot remains the input; published `total` overlaps category scopes; throughput is a period-flow ratio, not an initiated-cohort probability. The duration audit covers closed PUF determinations and establishes field/parent consistency, not cross-era comparability or a final metric. The financial priority matrix remains deferred because QPA/offers has no validated join to service/geography detail.

**Git review:** Current `HEAD` and `origin/main` both resolve to `052b4db44edee68da7c26ec7cc94c21984578ac9`. `git diff --stat` covers eight modified tracked files; `git ls-files --others --exclude-standard` identifies ten new nonignored Phase 8 files that ordinary `git diff` omits. Raw, interim, processed, and report data remain ignored. `git diff --check` and `git diff --exit-code -- codex.md` passed. No commit or push was run. Check Git status again before any later publication action.

**Unresolved and next step:** The source-specific reason for each of the 41 PUF/publisher differences, unlinked historical revisions, reused cross-quarter IDs, QPA reliability and monetary additivity, full 2025 CSV/XLSX cell equivalence, additional closure reasons, and final KPI/duration definitions remain open. Phase 8 did not rehash all raw files or reprofile source rows. Review [`OPERATIONS_FINDINGS.md`](OPERATIONS_FINDINGS.md) and the proposed Phase 9 criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md); choose the dashboard scope and measure labels before authorizing implementation. The older Phase 7 handover below is historical.

**Later Git authorization:** D-0024 separately authorizes committing and pushing the reviewed Phase 8 project scope directly to the existing private `main`. The uncommitted-state paragraphs above describe the D-0023 handover before that authorization. Check Git for the resulting commit and remote tip. D-0024 does not authorize Phase 9 or public release.

## Historical Phase 7 handover

D-0019 authorized descriptive dispute-parent outcomes. The accepted manifest is `data/manifests/outcomes_phase7_2026-12-10_v2.json`; its hashed SQL is under `sql/phase7/`, with five ignored aggregate CSVs under `reports/phase7_2026-12-10_v2/`. The v1 export is retained as a preliminary audit artifact; v2 adds explicit builder parent-key and line-accounting checks and has identical SQL/CSV hashes. [`OUTCOME_FINDINGS.md`](OUTCOME_FINDINGS.md) documents the grain, denominator, observed counts, default strata, and limitations. The independent validator passed all 24 quarter/category populations, 3,484,166 parents, 8,338,286 source lines, 27 rate scopes, 0 outcome conflicts, 5 default-label conflicts, and the retained -41 published gap. The fixture and full test suite passed 23 tests. See [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

The current local Phase 7 code, SQL, manifest, findings, and documentation are uncommitted. `main` and `origin/main` matched at `ae8c5e4e96f266ba0ed0cd41d1ed0050b4df164e` before these edits; D-0018 had already pushed Phase 6 to the private repository. The older Phase 6 sections below describe their earlier handover state. No raw source, accepted staging/model, or prior aggregate was overwritten. No final KPI, statistical model, Phase 8 operations/prioritization, Power BI report, or public release was produced. **Next gate:** owner review of Phase 7 before a separately authorized Phase 8 plan.

### D-0020 next-session documentation and Git handover

**Completed in this session:** D-0019 implemented Phase 7 from the accepted Phase 4 model. The build audits source outcome, selected-side, and default labels; resolves consistent dispute-level outcomes at `(period, tab, dispute_number)`; preserves split/missing/unknown groups; computes provider/payer directional rates and default strata; and retains reused cross-quarter IDs as period observations. Versioned v1 and v2 exports were generated; v2 is accepted because its builder also checks unique parent keys and full line accounting. v1 is retained as a preliminary audit artifact. D-0020 authorized this documentation and Git review only.

**Created:** `src/outcomes_phase7.py`, `src/validate_outcomes_phase7.py`, `tests/test_outcomes_phase7.py`, six `sql/phase7/*.sql` files, `docs/OUTCOME_FINDINGS.md`, and `data/manifests/outcomes_phase7_2026-12-10_v1.json` and `_v2.json`. Five aggregate CSVs in each ignored `reports/phase7_2026-12-10_v1/` and `_v2/` directory remain local. **Modified:** `README.md`; `docs/PROJECT_STATUS.md`, `DECISION_LOG.md`, `PROJECT_PLAN.md`, `DATA_QUALITY_REPORT.md`, `KPI_DEFINITIONS.md`, and `VALIDATION_REPORT.md`. `AGENTS.md`, `codex.md`, prior accepted manifests/SQL, raw files, staging, and Phase 4 model inputs were not changed.

**Verified evidence:** The accepted v2 manifest hashes all three Phase 4 input Parquet files, six SQL files, and five exports. The independent validator passed for 24 quarter/category populations, 8,338,286 lines, 3,484,166 parents, 27 rate scopes, 0 conflicting parent outcome labels, 5 conflicting parent default labels, and the retained -41 difference from published determinations. The v1 and v2 SQL/CSV hashes match. All 23 tests and Phase 7 Python syntax checks passed. Exact commands and limits are in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md); observations are in [`OUTCOME_FINDINGS.md`](OUTCOME_FINDINGS.md).

**Git review:** `git diff --stat` covers seven tracked files, while `git ls-files --others --exclude-standard` lists the 12 new nonignored Phase 7 files that ordinary `git diff` omits. Local `HEAD` and `origin/main` both resolve to `ae8c5e4e96f266ba0ed0cd41d1ed0050b4df164e` at this review. Raw, interim, processed, and report data are ignored. No commit or push was run. `git diff --check` and `git diff --exit-code -- codex.md` passed. The accepted Phase 7 source and generated output remain local; do not assume a later Git state without checking it again.

**Assumptions and limits:** The portal-linked snapshot selected in D-0008 remains the input. Source period observations are not lifetime-unique disputes. Directional outcomes use recognized payer/provider parents as the denominator; split and missing/other remain in the full parent ledger. Default yes/no strata exclude unknown or inconsistent default labels only from the stratified comparison. The 41-record gap, cross-quarter correction identities, historical revision completeness, full 2025 CSV/XLSX cell equality, QPA reliability, monetary additivity, and final duration/KPI definitions remain unresolved. This session did not rerun raw SHA-256 auditing or full source-row profiling.

**Recommended next step:** Review the Phase 7 evidence and the **proposed, unapproved** Phase 8 criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md). Decide the operations population and whether prioritization can be supported without a cross-population join. Phase 8 implementation, final KPIs, statistical modeling, Power BI, public release, and Git publication remain separate decisions.

**Later Git authorization:** D-0021 separately authorizes committing and pushing the reviewed Phase 7 project scope directly to the existing private `main`. The uncommitted-state paragraphs above describe the D-0020 handover before that authorization. Check Git for the final commit and remote tip. D-0021 does not authorize Phase 8 or public release.

## Historical Phase 6 handover

D-0016 authorized descriptive financial distributions from the independent QPA/offers model, with published `Single` rows from 2023 Q3 onward as the primary population. The accepted manifest is `data/manifests/financial_phase6_2026-12-10_v2.json`; its hashed SQL is under `sql/phase6/`, and six aggregate CSVs are under ignored `reports/phase6_2026-12-10_v2/`. The v1 manifest and ignored exports are retained as preliminary audit artifacts; v2 adds explicit quarter-level coverage. [`FINANCIAL_FINDINGS.md`](FINANCIAL_FINDINGS.md) records the measures, denominators, observations, QPA sensitivity, and limits.

The independent validator passed accounting for all 8,338,286 QPA rows, the retained 1,641,118 Phase 3 candidate flags, 1,707,963 eligible offer-gap rows, 1,979,423 eligible prevailing-to-QPA rows, 22 distribution rows, marker-state partitions, output hashes, and direct source checks. All 22 fixture tests and Python syntax checks passed. See [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md). No additive total, final KPI, outcome rate, duration measure, Power BI report, or public release was made. QPA reliability and extreme recorded values remain material limitations.

The working tree contains local, uncommitted Phase 6 code, SQL, manifest, test, findings, and documentation changes. No commit or push was authorized by D-0016. `data/raw/`, `data/interim/`, `data/processed/`, and `reports/` remain ignored. The accepted Phase 4 model and raw sources were not rewritten. **Next gate:** owner review of Phase 6 before a separately authorized Phase 7 outcome-analysis plan. Prior handover sections below are historical and retain their original gate language.

## Next-session handover and Git review under D-0017

**Created during Phase 6:** `src/financial_phase6.py`, `src/validate_financial_phase6.py`, `tests/test_financial_phase6.py`, six `sql/phase6/*.sql` queries, `docs/FINANCIAL_FINDINGS.md`, and `data/manifests/financial_phase6_2026-12-10_v1.json` and `_v2.json`. Generated aggregate CSVs under ignored `reports/phase6_2026-12-10_v1/` and `_v2/` remain local. The v1 export is preliminary; v2 is the accepted evidence with explicit coverage rows.

**Modified during Phase 6 and this handover:** `README.md`; `docs/PROJECT_STATUS.md`, `DECISION_LOG.md`, `PROJECT_PLAN.md`, `DATA_QUALITY_REPORT.md`, `KPI_DEFINITIONS.md`, and `VALIDATION_REPORT.md`. The added Phase 6 quality section preserves the earlier phase audits. `AGENTS.md`, `codex.md`, accepted Phase 0–5 manifests and SQL, and raw source files were not intentionally modified.

**Evidence and assumptions:** D-0016 approved only the independent QPA/offers Single-item descriptive population and two measure-specific distributions. The accepted v2 manifest hashes the Phase 4 QPA Parquet, six SQL queries, and six CSVs. The 2,312,486-row primary population, eligible counts, observed medians, extreme-value diagnostics, and QPA sensitivity are documented in [`FINANCIAL_FINDINGS.md`](FINANCIAL_FINDINGS.md). The selected portal-linked snapshot remains the input; cross-quarter source corrections are not classified, and QPA values are not individually certified as reliable. No additive total, final KPI, outcome rate, duration measure, statistical model, dashboard, or public result exists.

**Git scope:** At the handover review, `main` and `origin/main` both resolved to `f462cf48551d358c9994788650e658858d026e42`. Tracked edits and all untracked Phase 6 files were reviewed; ordinary `git diff` omits the untracked files listed above. Raw, interim, processed, and report directories are ignored. The Phase 6 work remains local; no commit or push was performed. Check `git status` again before any later Git action.

**Later publication authorization:** D-0018 separately authorizes committing and pushing the reviewed Phase 6 scope directly to the existing private `main`. The handover statement above describes the earlier D-0017 review. Verify the resulting commit, remote tip, and working-tree state in Git; D-0018 does not authorize Phase 7 or public release.

**Handover verification:** The accepted Phase 6 validator passed again; all 22 tests, Phase 6 Python syntax checks, and `git diff --check` passed. `codex.md` has no Git diff. A read-only check found 79 relative Markdown links with 0 broken targets and 39 raw files totaling 4,496,271,597 bytes. This handover did not repeat the raw SHA-256 audit or source-row profiling. Exact commands and limits are in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Unresolved and next gate:** QPA reliability, the very large recorded offer gap, whether monetary records can ever support non-overlapping sums, historical source revision completeness, full 2025 CSV/XLSX cell equality, reused cross-quarter identifiers, and the 41-record PUF/publisher difference remain open. Review the Phase 6 gate, then decide whether to approve a Phase 7 outcome-analysis plan. The proposed criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md) require owner choices about grain, denominator, ambiguous outcomes, and correction counting before implementation. D-0017 authorizes this handover only.

## Historical Phase 5 handover

D-0013 authorized descriptive volume and mix exploration, with QPA/offers deferred. The accepted evidence is `data/manifests/eda_phase5_2026-12-10_v2.json`, versioned SQL under `sql/phase5/`, and ignored aggregate CSVs under `reports/phase5_2026-12-10_v2/`. The preliminary v1 export is retained locally; v2 adds output hashes and distinct recorded/other/missing bucket kinds. [`EDA_FINDINGS.md`](EDA_FINDINGS.md) states the questions, denominators, observations, and limits.

The Phase 5 validator passed 24 quarter/category PUF populations, 8,338,286 line rows, 108 publisher measure/scope rows, 44,786 detailed dimension rows, 628 displayed mix rows, and the retained -41 published-determination gap. It independently checked PUF line and parent counts against the Phase 2 profile, publisher values against the accepted Phase 4 model, and every dimension bucket against the line denominator. The Phase 4 model validator passed again; 21 fixture tests and Phase 5 syntax checks passed. See [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

No final KPI, additive dollar amount, outcome or duration measure, statistical model, Power BI report, or public release was made. Cross-quarter corrections and the 41-record difference remain unresolved. **Next gate:** owner review of Phase 5 findings and validation before a separately approved Phase 6 financial-analytics plan. The later private push was separately authorized under D-0015.

## Phase 5 session file and Git handover

**Created:** `src/eda_phase5.py`, `src/validate_eda.py`, `tests/test_eda_phase5.py`, three `sql/phase5/` queries, `docs/EDA_FINDINGS.md`, and `data/manifests/eda_phase5_2026-12-10_v1.json` and `_v2.json`. The v1 manifest and ignored v1 CSVs are preliminary audit artifacts; v2 is the accepted version. Generated v2 CSVs remain under ignored `reports/phase5_2026-12-10_v2/`.

**Modified:** `README.md`; `docs/PROJECT_STATUS.md`, `DECISION_LOG.md`, `PROJECT_PLAN.md`, `DATA_QUALITY_REPORT.md`, `KPI_DEFINITIONS.md`, and `VALIDATION_REPORT.md`. These handover edits document Phase 5 quality and KPI boundaries and propose, but do not authorize, Phase 6 acceptance criteria. `AGENTS.md`, `codex.md`, previously accepted acquisition/profile/stage/model manifests, raw files, staging, and the accepted Phase 4 model were not modified.

**Git review at the D-0014 handover:** Working branch `main` was at `e011c24727b134b6ee4b72c4b542a6ec08d3dbd6`, matching `origin/main` at that comparison. The Phase 5 code, SQL, manifests, tests, findings, and documentation were then local changes outside that commit. `data/raw/`, `data/interim/`, `data/processed/`, and `reports/` are ignored. No commit or push was made under D-0013 or D-0014. The later publication is recorded under D-0015 below. Ordinary `git diff` alone omits new files, so the scope review also inspected untracked files.

**Handover recheck:** The accepted Phase 5 aggregate validator passed again, all 21 unit tests passed, Phase 5 Python syntax checks passed, `git diff --check` passed, and 69 relative Markdown links had 0 broken local targets. The handover did not repeat the raw hash audit or source-row scan. Detailed commands and limits are in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Assumptions:** The approved portal-linked working snapshot and accepted Phase 4 model remain the analytical inputs. Quarter/category PUF parents are observations, not unique lifetime disputes; service-code and location distributions use line rows. The publisher `total` scope overlaps category scopes. No directional statistical hypothesis was tested. Historical source revisions outside the portal listing, cross-quarter corrections, source-specific reasons for the 41-record gap, QPA reliability and additivity, and full 2025 CSV/XLSX cell equivalence remain unresolved.

## Private Git publication after the Phase 5 handover

D-0015 authorized committing and pushing the reviewed Phase 5 code, versioned SQL, tests, manifests, findings, and handover records directly to private `main`. The staged scope was 16 project files; only the two versioned Phase 5 metadata manifests were under `data/`. The staged SQL blobs matched the accepted v2 manifest SHA-256 values. Generated report CSVs and raw/interim/processed data remain ignored. Inspect `git log` and `git status` for the pushed commit and final working-tree state. D-0015 did not authorize Phase 6 or a public release.

## Git publication after handover

D-0012 authorized committing and pushing the reviewed project files. Initial commit `b4238c9d2a9b52700f2280065baa869c23104a14` contains 63 files, including `.gitattributes` to preserve LF endings of SQL files whose bytes are hashed in the accepted model manifest. `data/raw/`, `data/interim/`, and `data/processed/` remain ignored. The private repository is `DhruvShah-Dev/healthcare-payment-dispute-analytics`; `main` tracks `origin/main`. The first push succeeded, and local `HEAD` matched `origin/main` at that check. This documentation update records the publication afterward; inspect `git log` and `git status` for the final tip. The repository is private; no analytical findings or raw datasets were published publicly. Phase 5 remains gated.

## Next-session handover after Phase 4

**Completed during Phase 4 and this handover:** D-0010 authorized and completed local DuckDB structural modeling. Created `src/model_phase4.py`, `src/validate_model.py`, `src/normalize_model_manifest.py`, four versioned queries under `sql/phase4/`, `tests/test_model_phase4.py`, `docs/MODEL_CONTRACT.md`, `docs/MODEL_RUNBOOK.md`, three retained model manifests (`v1`, `v2`, `v3`), and ignored Parquet under `data/processed/phase4_2026-12-09_v1/` and `v2/`. The v1 build passed but embedded SQL; v2 used versioned SQL, and the accepted v3 manifest changed only SQL-path metadata to repository-relative paths. Updated `README.md`, `docs/PROJECT_STATUS.md`, `docs/PROJECT_PLAN.md`, `docs/DECISION_LOG.md`, and `docs/VALIDATION_REPORT.md`. This handover also updates `docs/DATA_QUALITY_REPORT.md`, `docs/KPI_DEFINITIONS.md`, and `src/validate_model.py` to assert the multi-DLI and cross-tab DLI counts directly. `AGENTS.md` and `codex.md` were not modified.

**Verified state:** Accepted `data/manifests/model_phase4_2026-12-09_v3.json` and its validator report 8,338,286 service-detail lines, 3,484,166 quarter/tab dispute parents, 8,338,286 separate QPA/offers rows, 108 publisher measure/scope rows, 960,213 multi-DLI parents, 0 period/DLI IDs shared across detail tabs, 1,641,118 monetary-screen candidates, and the retained -41 PUF-versus-published determination gap. The Phase 2 profile independently agrees with the model line and parent counts. See [`MODEL_CONTRACT.md`](MODEL_CONTRACT.md), [`MODEL_RUNBOOK.md`](MODEL_RUNBOOK.md), and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md) for scope and commands.

**Assumptions and limits:** D-0008's portal-linked snapshot remains the working version; no historical revision search was repeated. The dispute parent is structural and does not select a line-level outcome or amount. `source_row_id` is lineage, never a QPA-to-detail business join. The published period `total` overlaps category values. Monetary comparability/additivity, final outcome denominator, cross-quarter correction counting, duration KPI, the 41-record cause, and full 2025 CSV/XLSX equivalence remain unresolved. No final KPI, finding, dashboard, or Phase 5 implementation exists.

**Git and publication gate at the preceding handover (historical):** `git rev-list --all --count` was 0; all 62 nonignored project files were untracked, so ordinary `git diff` and `git diff --cached` were empty without a baseline. `data/raw/`, `data/interim/`, and `data/processed/` were ignored. `git remote -v` was empty, and the proposed repository did not yet exist. D-0011 authorized documentation and review only. D-0012 subsequently authorized and completed the private push described above.

**Recommended next task:** Review the Phase 4 gate and proposed Phase 5 acceptance criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md). Authorize a narrowly scoped exploratory-analysis task separately; do not silently finalize KPIs or financial totals. A public release remains a separate decision from the completed private push.

## Historical Phase 4 handover

D-0010 authorized local DuckDB modeling. The accepted model manifest is `data/manifests/model_phase4_2026-12-09_v3.json`, with generated Parquet under ignored `data/processed/phase4_2026-12-09_v2/`. `python -u -B -m src.validate_model --manifest data/manifests/model_phase4_2026-12-09_v3.json` passed: 8,338,286 DLI lines, 3,484,166 quarter/tab dispute parents, 8,338,286 separate QPA/offers rows, 108 publisher measure/scope rows, 1,641,118 candidate-screen rows, and the retained -41 published-determination gap. An independent read-only calculation from the Phase 2 profile matched the model line and parent counts. `python -B -m unittest discover -s tests -v` passed 19 tests; Phase 4 Python syntax checks passed. See `MODEL_CONTRACT.md`, `MODEL_RUNBOOK.md`, and the Phase 4 section of `VALIDATION_REPORT.md`.

The model contains no final KPI, additive dollar total, statistical finding, dashboard, or published result. Monetary comparability and additivity, final outcome-rate denominator, correction-counting policy, and duration KPI remain owner decisions. **Next gate:** owner review before Phase 5 exploration. Do not rerun acquisition, profiling, or staging merely to re-establish this state.

## Prior Phase 3 handover (historical)

At the prior handover, the next task was Phase 4 modeling. The Phase 3 review documents were [`PROJECT_PLAN.md`](PROJECT_PLAN.md), [`TRANSFORMATION_RULES.md`](TRANSFORMATION_RULES.md), [`DATA_GRAIN.md`](DATA_GRAIN.md), [`DATA_QUALITY_REPORT.md`](DATA_QUALITY_REPORT.md), [`KPI_DEFINITIONS.md`](KPI_DEFINITIONS.md), and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md). This section is retained as historical evidence.

**Start here:** Phase 3 staging is complete and validated for the selected 2026-12-09 portal snapshot. The accepted manifest is `data/manifests/staging_2026-12-09_v2.json`; the earlier 96-entry manifest is retained as a failed-gate artifact because it omitted eight PUF workbook `Contents` tabs. Use [`STAGING_RUNBOOK.md`](STAGING_RUNBOOK.md) and the Phase 3 validation record below to reproduce or challenge a claim. Do not repeat acquisition or profiling merely to re-establish state.

**Files created during the Phase 2 implementation session:** `requirements-profile.txt`; `src/profile_sources.py`, `src/profile_supplemental.py`, `src/profile_amounts.py`, `src/reconcile_2025.py`, `src/reconcile_counts.py`, `src/render_profile_docs.py`, `src/validate_profile.py`; `tests/test_profile_sources.py`; `docs/PROFILE_RUNBOOK.md`, `docs/DATA_GRAIN.md`, `docs/SCHEMA_COMPATIBILITY.md`, `docs/DATA_DICTIONARY.md`; and `data/manifests/profile_2026-12-09.json`, `supplemental_profile_2026-12-09.json`, `amount_feasibility_2026-12-09.json`, `reconciliation_2026-12-09.json`, `count_reconciliation_2026-12-09.json`.

**Files updated during Phase 2 and this handover:** `README.md`; `docs/PROJECT_STATUS.md`, `docs/PROJECT_PLAN.md`, `docs/DECISION_LOG.md`, `docs/DATA_QUALITY_REPORT.md`, `docs/KPI_DEFINITIONS.md`, `docs/VALIDATION_REPORT.md`, and `docs/SOURCE_ACQUISITION_PLAN.md`. The owner-provided `AGENTS.md` and `codex.md` were not modified. The 39 official raw artifacts remain only under ignored `data/raw/`.

Git has no baseline commit: `git rev-list --all --count` returned `0`; `git diff` and `git diff --cached` were empty because there are no tracked files. `git ls-files --others --exclude-standard` and the actual nonignored file contents were reviewed instead. `git status --short --ignored` confirms `data/raw/` remains ignored. No commit or push was made.

## Phase 0 record

| Task | State | Evidence |
|---|---|---|
| Read canonical instructions and inspect repository | Complete | `AGENTS.md`, `codex.md`; initial repository contained only these two files and no Git metadata. |
| Initialize Git locally without commit | Complete | `git init` succeeded; `git status --short --branch` reported “No commits yet on main”; `git rev-list --all --count` returned `0`. |
| Establish charter orientation and ignore rules | Complete | `README.md`, `.gitignore`; `git check-ignore -v --no-index` matched sample raw, interim, processed, report, `.env`, and `.pbix` paths. |
| Create status, decision, and source planning records | Complete | This file, `DECISION_LOG.md`, `SOURCE_ACQUISITION_PLAN.md`, `SOURCE_REGISTER.md`. |
| Verify Phase 0 exit criteria | Complete | The initial source register covered 12 logical quarters for 2023 Q1–2025 Q4; Phase 1 later expanded it to 39 artifact entries. Sample `data/manifests/example.json` was not ignored; the Phase 0 review found no claim of acquired data or analytical results. |

## Data and analysis state

- The 39 inventoried CMS source artifacts were downloaded into ignored `data/raw/` and independently verified against `data/manifests/acquisition_log_2026-12-09.jsonl`.
- Archive integrity and signatures were verified in Phase 1. Phase 2 measured source row counts, raw schemas, key patterns, marker frequencies, amount parseability, date ranges, and preliminary KPI feasibility. See the Phase 2 records below.
- Phase 3 lineage-preserving Parquet staging exists under ignored `data/interim/phase3_2026-12-09/`. Phase 4 structural models exist under ignored `data/processed/phase4_2026-12-09_v2/`. No final KPI, dashboard, or business finding exists.

## Phase 1 record

| Task | State | Evidence |
|---|---|---|
| Inventory official CMS links | Complete for current portal listing | `python -m src.discover --output data/manifests/source_inventory_2026-12-09.json` refreshed the inventory. It contains 39 listed sources, including one PUF and one supplemental table for each of 12 logical core quarters. No source URLs changed from the December 8 inventory. `python -m src.render_register --inventory data/manifests/source_inventory_2026-12-09.json --manifest data/manifests/acquisition_log_2026-12-09.jsonl` updated `SOURCE_REGISTER.md`. |
| Check listed URLs without fetching source bytes | Complete | `python -m src.probe` wrote `data/manifests/head_probe.json`; 39 of 39 HEAD requests returned HTTP 200. This does not verify content integrity. |
| Review official documentation and terms | Archived and integrity checked | `SOURCE_NOTES.md` cites CMS general information, supplemental-table information, disclaimer, and portal. The official files are under `data/raw/` with hashes and paths in the acquisition manifest. Field-level interpretation was subsequently addressed in Phase 2. |
| Prepare acquisition tooling | Complete and exercised | `src/acquire.py` supports `--dry-run` and `--fetch`; the refreshed inventory passed the dry run before acquisition. |
| Test acquisition safety behavior | Complete for local fixtures | `python -m unittest discover -s tests -v`: 7 tests passed, covering HTML/error rejection, corrupt ZIP, HTTP 404, interrupted stream cleanup, duplicate IDs, and immutable repeat/revision behavior. `python -m compileall -q src` passed. |
| Acquire, hash, and archive official sources | Complete | Owner explicitly requested downloads on December 9. `python -u -m src.acquire --inventory data/manifests/source_inventory_2026-12-09.json --manifest data/manifests/acquisition_log_2026-12-09.jsonl --fetch` recorded 39 verified files and 0 failures, totaling 4,496,271,597 bytes. |
| Independently audit acquired files | Complete | `python -u -m src.verify_acquisition --inventory data/manifests/source_inventory_2026-12-09.json --manifest data/manifests/acquisition_log_2026-12-09.jsonl` reconciled all 39 files by size, SHA-256, signature, and archive members. |

The verified total for all 39 raw artifacts is 4,496,271,597 bytes. The four 2025 PUF ZIPs each contain CSV and XLSX members; do not treat both formats as separate records. The current portal listed one PUF and one supplemental table for each core quarter; absence of unlinked historic revisions has not been established.

## Phase 2 record

| Task | State | Evidence |
|---|---|---|
| Profile every core source | Complete | `profile_2026-12-09.json`: 24 core sources, 36 canonical PUF data groups, and 60 supplemental tabs. `supplemental_profile_2026-12-09.json` audits all 14 numbered tables in each supplemental workbook. |
| Audit grain, keys, and cross-quarter reuse | Complete for published identifiers | `DATA_GRAIN.md` and profile JSON: 8,338,286 service-detail DLI rows, 0 blank DLIs, 0 repeated normalized service-detail rows, and 8,649 DLI IDs reused in multiple quarters. QPA/offers has no public row identifier. |
| Compare 2025 CSV and XLSX | Complete for headers, workbook row metadata, and first 100 corresponding rows per group | `reconciliation_2026-12-09.json`: 12/12 group checks matched after trimming formatting-only blanks and normalizing date representation. Not a full cell comparison. |
| Reconcile published totals | Complete with discrepancies retained | `count_reconciliation_2026-12-09.json`: PUF distinct dispute counts are 41 below the 3,484,207 published Table 5 determinations across 12 quarters; category/quarter details in `DATA_GRAIN.md`. |
| Profile monetary feasibility | Complete as source screening | `amount_feasibility_2026-12-09.json`: 4,963,704 of 8,338,286 QPA/offers rows meet the conservative same-row numeric-offer, numeric-prevailing, positive-QPA screen. This does not certify comparability or additivity. |
| Document schema and KPI feasibility | Complete for owner review | `SCHEMA_COMPATIBILITY.md`, `DATA_DICTIONARY.md`, `DATA_QUALITY_REPORT.md`, and `KPI_DEFINITIONS.md`; no KPI definitions finalized. |
| Validate utilities | Complete | `python -B -m unittest discover -s tests -v`: 11 tests passed. `python -B -m py_compile` passed for the Phase 2 modules. Full command and scope in `VALIDATION_REPORT.md`. |

## Phase 2 handover limits (historical)

No core source is missing from the selected portal inventory. Phase 2 completion does not resolve the following Phase 3 design questions:

| Open issue | Verified evidence or limit | Next decision or check |
|---|---|---|
| QPA/offers join | The public tab has no Dispute Number or DLI Number; its row count equals combined service-detail rows in each quarter. | Keep it separate unless an official, validated linkage is established. Never join by row order. |
| Published-total discrepancy | PUF distinct dispute counts are 41 below Supplemental Table 5 across 10 category/quarter comparisons. | Retain the gap and investigate definition/snapshot causes before claiming complete reconciliation. |
| Cross-quarter identifier reuse | 8,649 DLI IDs and 3,310 dispute IDs recur in multiple quarters. | Set an explicit correction and period-counting policy before additive multi-quarter counts. |
| Money and QPA comparability | QPA has suppression/missing markers, 86 negative values, and 10,651 positive values below $1; 4,963,704 rows pass only a syntactic same-row screen. | Decide cohort and component handling; do not infer an aggregate dollar exposure from the screening count. |
| Field and duration changes | Initial Payment Amount and initiation date begin in 2025 Q3; the duration definition changes in 2025 and no closure date supports the proposed calendar-day metric. | Keep absent fields unavailable and decide whether to approve a separate business-day duration KPI. |
| Source revision completeness | Historical revisions absent from the current portal were not ruled out. | Archive any newly found revision separately and seek an authoritative-snapshot decision. |

The current portal-linked files are the **working snapshot**, not proof that no earlier revisions exist. The 2025 CSV files were the approved canonical profiling representation; XLSX checks covered headers, workbook row metadata, and 100 rows per group, not full cell equality. Source-row quality screens are not approved exclusion or transformation rules.

The Phase 2 owner review was completed and the approved Phase 3 work is recorded below. The listed source limitations remain relevant where not resolved by staging.

## Phase 3 record

| Task | State | Evidence |
|---|---|---|
| Record owner choices | Complete | D-0008 in `DECISION_LOG.md` records the six approved choices and Phase 3 authorization. |
| Verify source bytes | Complete for 24 core sources | `python -u -B -m src.stage_sources` recomputed SHA-256 for each core PUF and supplemental workbook against the acquisition/profile manifest before reading rows. All matched. |
| Stage all profiled tabs | Complete | `data/manifests/staging_2026-12-09_v2.json`: 104 groups/tabs, 16,679,215 input rows, 16,679,215 staged rows, 0 quarantined. This includes 16,676,572 PUF data rows and 2,643 PUF/supplemental layout rows. |
| Preserve separate populations and screening | Complete as staging | 36 canonical PUF groups remain separate; QPA/offers has no asserted detail join. The conservative single-item flag marks 1,641,118 syntactically eligible rows, not validated additive dollars. Original values and marker states are retained. |
| Check IDs and published counts | Complete with known gap retained | `python -u -B -m src.validate_stage` passed. It reproduced 8,649 DLI and 3,310 dispute IDs reused across quarters, found 0 within-group detail key collisions, and retained the PUF-minus-published determination difference of -41. |
| Validate code and evidence | Complete | Phase 3 validator passed; `python -B -m unittest discover -s tests -v` passed 16 tests; `python -B -m py_compile src/stage_sources.py src/validate_stage.py` passed. Details in `VALIDATION_REPORT.md`. |

The first staging manifest (`staging_2026-12-09.json`) failed validation because its 96 entries omitted eight PUF `Contents` tabs. The corrected run added those layout tabs and wrote the separate v2 manifest. No raw data were changed; neither manifest was overwritten.

**Current limits:** Historical portal revisions remain unverified; QPA/offers has no public row-level join key; the 41-count difference is unexplained by record; cross-quarter corrections are flagged, not classified; monetary comparability and additivity are unapproved; the business-day duration definition changes in 2025. The 2025 CSV/XLSX check remains a 100-row-per-group sample, not full cell equality.

**Next recommended task:** Owner review of the Phase 3 gate, then a separately authorized Phase 4 plan for relational and semantic modeling. Do not create marts, final KPIs, or a dashboard from this handover alone.

## Phase 3 session file and Git handover

**Created during Phase 3:** `src/stage_sources.py`, `src/validate_stage.py`, `tests/test_stage_sources.py`, `docs/TRANSFORMATION_RULES.md`, `docs/STAGING_RUNBOOK.md`, `data/manifests/staging_2026-12-09.json` (failed 96-tab gate, retained), and `data/manifests/staging_2026-12-09_v2.json` (accepted 104-tab manifest). Generated Parquet is local and ignored under `data/interim/phase3_2026-12-09/`.

**Updated during Phase 3 and this handover:** `requirements-profile.txt`, `README.md`, `docs/PROJECT_STATUS.md`, `docs/DECISION_LOG.md`, `docs/PROJECT_PLAN.md`, `docs/DATA_QUALITY_REPORT.md`, `docs/KPI_DEFINITIONS.md`, and `docs/VALIDATION_REPORT.md`. The owner-provided `AGENTS.md` and canonical `codex.md` were not modified.

**Handover recheck on December 9:** `python -u -B -m src.validate_stage --manifest data/manifests/staging_2026-12-09_v2.json` passed with 104 files, 16,676,572 PUF rows, 2,643 layout rows, 1,641,118 candidate-screen rows, 0 detail key collisions, 960,213 period/dispute groups with multiple DLIs, 0 period/DLI IDs shared across detail tabs, 3,310 dispute and 8,649 DLI IDs reused across quarters, and the retained -41 published-total gap. `python -B -m unittest discover -s tests -v` passed 16/16 tests; `python -B -m py_compile src/stage_sources.py src/validate_stage.py` passed. A read-only manifest sum confirmed 16,679,215 input = 16,679,215 staged + 0 quarantined; 39 raw files remain present at 4,496,271,597 bytes; no `.part` staging files remain. This handover did not repeat all 24 SHA-256 hashes or the full source-row scan.

**Git review:** `git rev-list --all --count` returned 0. `git diff --stat` and `git diff --cached --stat` were empty because this repository has no tracked baseline. `git ls-files --others --exclude-standard` was reviewed for the nonignored inventory; `git status --short --ignored` confirms `data/raw/` and `data/interim/` are ignored. No commit or push was made.

**Next-phase proposal only:** Review the Phase 4 acceptance criteria in [`PROJECT_PLAN.md`](PROJECT_PLAN.md), decide the modeling engine and approved keys/grains, then separately authorize implementation. Existing Phase 3 source and KPI limitations remain open; the staging pass does not settle monetary additivity or final denominators.

## Lens expansion (2026-12-22)

Seven lenses were added under `lenses/` beside readmissions (decision D-0033): `part_d_spending`, `nursing_home_quality`, `hospital_charge_variation`, `open_payments_prescribing`, `access_gaps`, `faers_safety_signals`, `medicare_advantage_stars`. The Federal IDR core, its KPIs and `codex.md` were not changed. Verification run 2026-12-22 on Python 3.11.9 with the versions in `lenses/requirements.txt`: `python -B -m pytest tests -q` in each lens passed (part_d 15, nursing_home 9, hospital_charge 9, access_gaps 10, open_payments 10, faers 14, medicare_advantage 11; 78 total). Generated findings are in each lens's `reports/`. Raw and processed data are git-ignored; hashed manifests are versionable. Nothing was committed or pushed. Known scope notes: hospital price-transparency files were replaced by CMS Medicare Inpatient charge data; the Open Payments lens excludes research/ownership payments and drug-level payment totals; FAERS is a signal screen, not incidence.

## Screening opportunity map (2026-12-24)

The access gaps lens now ranks all 3,143 counties by estimated adults aged 45-75 not up to date with colorectal screening and by adult primary care physicians (decision D-0034). Verified on 2026-12-24: `python -B -m pytest tests -q` in `lenses/access_gaps` passed 21 tests; `powerbi/ScreeningOpportunity` was opened and refreshed in Power BI Desktop, and its totals matched the SQL exports. Known limits: 2022 screening responses, physicians only, approximate ZIP placement, no Connecticut ZIP detail. Slicer clicks were not tested. The owner approved the sources and asked for the push to `main` the same day.

## Power BI reports published (2026-12-24)

The owner asked for the `HealthcareIDR` redesign and the 12-page `HealthcareCostQuality` report to be committed and pushed (decision D-0035). `HealthcareIDR` is recorded as `data/manifests/powerbi_phase9_2026-12-24_v21.json`: the v20 report after a Power BI Desktop save, with no change to measures, sources or layout. `python -B -m src.validate_phase9_pbip` passed for v21 and 25 unit tests passed.

Both reports were opened in Power BI Desktop. Seen rendered: Publisher overview, Determination outcomes and About the data in `HealthcareIDR`, and Overview in `HealthcareCostQuality`. The other pages were not viewed. Known flaw: labels under the headline cards are clipped at the bottom.

### Card labels and opening page fixed (2026-12-24)

The clipped labels noted above are fixed on all 59 headline cards in both reports, and `HealthcareIDR` opens on Publisher overview again. The current manifest is `data/manifests/powerbi_phase9_2026-12-24_v22.json`. Every page of both reports was viewed in Power BI Desktop. No measure, source or model change.

### HealthcareCostQuality layout fixes (2026-12-24)

Three flaws fixed in the report and its builder, and viewed in Power BI Desktop: the Safety signals table shows all four columns, the Hospital charges source note fits its box, and the Dispute activity chart no longer prints overlapping air ambulance labels (those values remain in the tooltip). No measure, source or model change.

The Safety signals ratio is now blank in the table's Total row, because an average of separate reporting ratios is not an overall ratio. The `Reporting ratio (PRR)` measure returns a value only for an individual reaction; those values are unchanged.

### Phase 10 audit script updated (2026-12-24)

`src/validate_phase10_report.py` now matches the six-page `HealthcareIDR` report and passes against v22 (decision D-0036). Details are in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). The wider Phase 10 release checks have not been run.

### HealthcareCostQuality check added (2026-12-24)

`python -B -m src.validate_cost_quality` now checks the 12-page report and passes (decision D-0037). Details and limits are in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). The Overview table now uses the tab name "Medicare Advantage" instead of "Star ratings", and the check requires those names to match. The current record is `data/manifests/powerbi_cost_quality_2026-12-24_v2.json`.
