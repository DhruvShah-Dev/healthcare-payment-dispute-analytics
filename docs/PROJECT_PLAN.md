# Project plan and phase handover

**Updated:** 2026-12-10
**Canonical contract:** [`codex.md`](../codex.md). This plan records implementation state; it does not revise the approved research question or KPI methodology.  
**Current gate:** Phase 8 operations and prioritization feasibility are complete for the selected CMS portal snapshot. Phase 9 Power BI awaits owner review and a separate request.

## Completed work

- **Phase 0:** Local Git initialization without a commit; charter orientation, ignore rules, status, decision log, and source plan.
- **Phase 1:** Official CMS source inventory, acquisition tooling, 39 archived raw artifacts, versioned manifest, and independent file-integrity audit. The core window has one PUF and one supplemental workbook for each quarter from 2023 Q1 through 2025 Q4.
- **Phase 2:** Full source profiling of 24 core files; 36 canonical PUF data groups and 60 supplemental tabs. The evidence includes raw field availability, source-row accounting, key and repeated-value checks, marker and amount screening, 2025 CSV/XLSX sample reconciliation, and comparison with published Table 5 determination totals. See [`DATA_GRAIN.md`](DATA_GRAIN.md), [`SCHEMA_COMPATIBILITY.md`](SCHEMA_COMPATIBILITY.md), [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md), [`DATA_QUALITY_REPORT.md`](DATA_QUALITY_REPORT.md), [`KPI_DEFINITIONS.md`](KPI_DEFINITIONS.md), and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 3:** Owner-approved, lineage-preserving Parquet staging of all 104 profiled PUF groups and layout tabs, with typed fields, source values, marker states, candidate monetary flags, cross-quarter ID reuse, and published period-count extraction. The independent stage validator passed; see [`TRANSFORMATION_RULES.md`](TRANSFORMATION_RULES.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 4:** Owner-approved DuckDB modeling of separate DLI lines, quarter/tab dispute parents, QPA/offers rows, and publisher period/scope measures. The model validator passed; see [`MODEL_CONTRACT.md`](MODEL_CONTRACT.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 5:** Owner-approved descriptive exploration of publisher period counts and observed PUF line-item mix by service code, service location, and line-item type. The aggregate validator passed; see [`EDA_FINDINGS.md`](EDA_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 6:** Owner-approved descriptive distributions of absolute provider–plan offer gaps and prevailing-to-QPA ratios for published Single QPA/offers rows, with measure-specific row ledgers, field/marker diagnostics, and QPA sensitivity bands. The independent validator passed; see [`FINANCIAL_FINDINGS.md`](FINANCIAL_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 7:** Owner-approved dispute-parent outcomes as quarter/category period observations, with directional provider/payer rates, split/missing coverage, default strata, and a complete parent ledger. The independent validator passed; see [`OUTCOME_FINDINGS.md`](OUTCOME_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
- **Phase 8:** Owner-approved publisher period counts and same-quarter throughput, a dispute-parent business-day duration feasibility audit, and a priority-matrix feasibility verdict. The independent validator passed; see [`OPERATIONS_FINDINGS.md`](OPERATIONS_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

No raw files were changed. Staging Parquet is under ignored `data/interim/`, structural model Parquet is under ignored `data/processed/`, and Phase 5–8 aggregate exports are under ignored `reports/`. There are no final KPI marts, inferential results, additive dollar exposure, dashboard, or public release. D-0012, D-0015, D-0018, and D-0021 authorized private pushes through Phase 7. Phase 8 remains local.

## Approved decisions and current boundaries

The owner approved Phases 0–8 and the six Phase 2 review choices; see [`DECISION_LOG.md`](DECISION_LOG.md). Phases 3–8 use Python 3.11 and local DuckDB; Phase 3–4 staging/modeling also use PyArrow. The four 2025 PUF ZIPs use CSV as the canonical staged representation, with XLSX checked as a duplicate format in Phase 2. Raw source bytes remain immutable and ignored by Git.

The analytical core remains 2023 Q1–2025 Q4. The 2022 reports and 2026 portal material are context only. Historical revisions not linked on the current CMS portal were not ruled out. Phase 6–8 descriptive and feasibility work does not approve a final KPI, additive financial cohort, statistical method, new source, or public-release strategy.

## Phase 2 acceptance evidence

| Criterion | Evidence and outcome |
|---|---|
| Core file/tab inventory | All 24 core files, 36 canonical PUF groups, 60 supplemental tabs, and 14 table headings per supplemental workbook profiled. |
| Grain and keys | `Dispute Number` and `DLI Number` audited in service-detail tabs; 8,338,286 detail rows, 0 blank DLIs and 0 repeated normalized detail rows. QPA/offers has no public identifier or validated row join. |
| Schema and duplication | Exact raw-header matrix by quarter; all 12 2025 CSV groups matched XLSX sheet-total metadata, normalized headers, and a 100-row sample. No formats were concatenated. |
| Missingness, suppression, dates, amounts | Marker and numeric counts by field/quarter; QPA sign and screening counts; initiation-date ranges where available. No row was removed or zero-filled. |
| Published-total comparison | Supplemental Table 5 counts versus PUF distinct dispute counts logged by category and quarter. The PUF sum is 41 below 3,484,207 published payment determinations; differences remain unresolved. |
| KPI feasibility | Each proposed KPI classified supported, restricted, or unsupported as proposed, with source, grain, denominator or population, time basis, and required guardrails. No final KPI was implemented. |
| Reproducibility and tests | [`PROFILE_RUNBOOK.md`](PROFILE_RUNBOOK.md) lists commands. The evidence validator passed, 11 fixture tests passed, and Phase 2 modules passed syntax checks. |

## Historical Phase 2 proposal: owner review, then Phase 3 plan

Review the Phase 2 evidence and decide the transformation grain and approved cohorts before authorizing cleaning. **The four items below are recommendations for owner decision, not approved Phase 3 rules:**

1. Use the current portal-linked snapshots as the selected analytical versions unless a historical revision is discovered; retain any newly found revision as a separate raw source.
2. Use publisher-defined supplemental counts for system-wide initiation, closure, and determination KPIs. Treat PUF detail as the observed line-item/dispute population, with the 41-count discrepancy documented.
3. Keep QPA/offers as its own line-item fact until a defensible public join key exists. Exclude or separately label component rows and periods lacking line-item type before considering additive dollar metrics.
4. Approve or decline a business-day duration alternative; the proposed calendar-day duration is unsupported because the PUF lacks a closure date, and the published duration definition changes in 2025.

After owner review and a Phase 3 request, implement versioned parsing and transformation rules, staging outputs, exclusion/quarantine ledgers, relationship tests, and source-to-stage row accounting. Do not move to marts, analysis, or Power BI until those Phase 3 gates pass.

## Historical Phase 3 acceptance criteria

1. Record the owner's selected source snapshot, grain, correction policy, monetary cohort, and duration decision in `DECISION_LOG.md` before implementing any consequential rule. Retain source IDs and original values for lineage.
2. Version every field rename, type parse, marker mapping, and inclusion or quarantine rule. Keep raw files immutable; distinguish unavailable historical fields, not applicable values, suppression, and true zero.
3. Reconcile every source/tab from the Phase 2 profile to staging: input rows = staged rows + explicitly quarantined rows, with reason counts and no unexplained loss or duplicate-format concatenation.
4. Test dispute/DLI uniqueness and parent-child cardinalities at the approved grain. Detect cross-quarter repeats and many-to-many fan-out before any join. Keep QPA/offers separate without a validated key and prevent repeated dispute-level amounts from being summed across DLIs.
5. Apply approved monetary units and arrangement rules. Test QPA positivity and marker handling, report excluded and eligible counts by quarter, and keep component/bundled values separate. Do not publish an additive dollar KPI until its non-overlap is demonstrated.
6. Independently reconcile approved period measures to the publisher-defined supplemental tables, preserving and explaining the Phase 2 41-count gap rather than forcing equality. Record reproducible commands, automated checks, failures, and a Phase 3 gate verdict for owner review.

These were the criteria applied to Phase 3. The owner approved that phase in D-0008; the implementation and gate outcome are recorded below.

## Historical Phase 3 gate and Phase 4 proposal

The complete staging manifest is `data/manifests/staging_2026-12-09_v2.json`. Its independent validator passed for all 104 profiled tabs, 16,676,572 PUF data rows, 2,643 layout rows, 0 quarantined rows, and the retained -41 determination gap. The first 96-entry manifest failed the tab-coverage gate and remains as audit evidence. See [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Next recommended task:** Owner review of staged populations, key/correction flags, candidate monetary screening, and unresolved reconciliation limits, followed by a separately authorized Phase 4 modeling plan. Phase 4 must validate any dispute parent/line relationship without linking QPA/offers by row order. Final KPI denominators, additive monetary cohorts, and multi-quarter correction treatment remain for owner review.

## Historical proposed Phase 4 acceptance criteria — approved under D-0010

1. Record the owner's selected relational engine and approved dispute, line-item, and publisher-period grains before building marts. Decide whether local DuckDB is sufficient or PostgreSQL/dbt adds demonstrated value; do not introduce an external service or cost without approval.
2. Build only documented relationships from the validated service-detail identifiers. Show parent/child uniqueness, referential integrity, join cardinality, and no many-to-many row fan-out. Reproduce the 960,213 period/dispute groups with multiple DLIs and 0 period/DLI IDs shared across detail tabs; retain cross-quarter reuse flags without silently deduplicating corrections.
3. Keep QPA/offers as an independent line-item population because no public dispute/DLI join key exists. Do not attach its dollars, QPA, or outcomes to service-detail geography or parties by row order, shared counts, or an unverified surrogate.
4. Model publisher-defined period summaries separately from PUF detail. Reconcile the documented Table 1 and Table 5 source rows by quarter/category, retain the 41-determination PUF gap, and prevent summation of overlapping supplemental subtotals.
5. Reconcile stage-to-model row accounting with explicit exclusion or quarantine reasons and missing/suppression handling. Preserve source IDs, raw values or traceable lineage, amount units, quarter basis, and the 2025 business-day duration definition break. Do not define additive dollar totals or final KPI denominators through an implicit model default.
6. Run reproducible SQL relationship, grain, and published-count tests plus an independent implementation or hand-verified sample for consequential counts. Record commands, results, remaining discrepancies, and a Phase 4 gate verdict in `VALIDATION_REPORT.md` and `PROJECT_STATUS.md`.
7. Stop for owner review before Phase 5 exploration, financial analytics, final KPI publication, or Power BI. Any change to core scope, final monetary cohort, outcome-rate denominator, multi-quarter correction policy, or KPI definition needs a recorded owner decision.

These were the proposed exit checks subsequently approved under D-0010. They did not resolve final KPI or analytical decisions.

## Phase 4 result and next gate

The accepted `data/manifests/model_phase4_2026-12-09_v3.json` records 8,338,286 DLI lines, 3,484,166 quarter/tab dispute parents, 8,338,286 independent QPA/offers rows, and 108 publisher measure/scope rows. The read-only Phase 4 validator passed relationship, lineage, coverage, period-summary, and retained-gap checks; see [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md). `MODEL_CONTRACT.md` records exact grains and the overlapping-total rule.

**Next recommended task:** Owner review of the Phase 4 gate, then a separately authorized Phase 5 exploratory-analysis plan. Final KPI denominators, monetary additivity, cross-quarter correction counting, and duration metric choices remain outside this gate. Do not infer a QPA-to-detail join from the model.

## Historical proposed Phase 5 exploratory-analysis acceptance criteria — approved under D-0013 for volume and mix

1. Record the owner's approved exploratory questions and populations before implementation. Start with descriptive service-detail and publisher-period patterns only; preserve their separate grains and quarter bases. Any QPA/offers exploration must remain within its independent population and must not claim comparable or additive dollars.
2. Produce reproducible, versioned SQL or notebooks with explicit source manifest, grain, filters, missing/suppressed treatment, denominator, and coverage for every table or figure. Do not create an implicit final KPI definition or infer a QPA-to-detail join.
3. Reconcile descriptive counts to the accepted Phase 4 model and, where definitions align, publisher period measures. Retain the -41 determination gap and show sample sizes by quarter/category. Independently verify consequential aggregates or hand-check documented samples.
4. Document supported, null, and contrary findings alongside source and selection limitations. Distinguish observed Federal IDR populations from all claims or all disputes; avoid causal, savings, insurer-loss, and market-share claims.
5. Record commands, test results, unresolved discrepancies, and an explicit Phase 5 gate verdict. Stop for owner review before Phase 6 financial analytics, outcome modeling, final KPI publication, Power BI, or external release.

These were the proposed exit checks later approved for the narrow volume-and-mix scope under D-0013. The completed gate is recorded below.

## Phase 5 result and next gate

The accepted `data/manifests/eda_phase5_2026-12-10_v2.json` indexes versioned SQL and ignored aggregate exports. `src.validate_eda` passed all 24 quarter/category populations, independent Phase 2 profile counts, publisher measure values, line-mix denominator accounting, and the retained -41 published-determination gap. Findings and limits are in [`EDA_FINDINGS.md`](EDA_FINDINGS.md). QPA/offers, final KPI denominators, monetary additivity, outcome rates, duration measures, statistical modeling, prioritization, and Power BI remain outside this phase.

**Next recommended task:** Owner review of the Phase 5 gate, then a separately authorized Phase 6 plan to assess financial comparability and feasible QPA/offer metrics. The candidate monetary screen remains syntactic only; no additive dollar exposure is approved.

## Proposed Phase 6 financial-analytics acceptance criteria — not authorized

1. Obtain owner approval of the precise financial questions, QPA/offers population, proposed per-row measures, and any change to source inclusion or core methodology before implementation. Keep QPA/offers independent of service detail unless an official, validated business key is found and separately approved.
2. Audit the archived CMS field definitions and actual QPA/offers source values by quarter and line-item type. Document dollars versus percentages, QPA reliability warnings, marker and missing-value handling, zero/negative values, and the 2023 Q1–Q2 line-item-type gap. Retain source values and lineage; do not impute or silently cap extremes.
3. Specify and justify a comparable-record cohort before computing a financial measure. Separate single, batched, bundled-primary, and component rows. Demonstrate non-overlap before any additive dollar result; otherwise publish only clearly labeled per-row or normalized distributions with coverage and limitations. The 1,641,118 candidate flag is a starting screen, not certification.
4. Produce versioned, reproducible calculations with explicit grain, units, date basis, numerator/denominator where applicable, exclusions, coverage by quarter/type, and independent validation. Reconcile every output to the accepted QPA/offers row population and test unusual values and sensitivity to justified eligibility choices.
5. Document supported and unsupported financial questions and remaining source limits. Do not call a selected offer insurer loss, savings, cash paid, or overpayment; do not infer source-to-detail geography or parties from matching row counts. Record commands, test results, discrepancies, and a Phase 6 gate verdict, then stop for owner review before Phase 7 or final KPI publication.

These checks were approved in D-0016 for Single-item offer-gap and QPA-ratio distributions only. D-0014 was the earlier documentation handover and did not itself authorize implementation.

## Phase 6 result and next gate

The accepted `data/manifests/financial_phase6_2026-12-10_v2.json` hashes the Phase 4 QPA model, six versioned queries, and six ignored aggregate exports. The preliminary v1 export is retained locally. `src.validate_financial_phase6` passed complete row accounting, marker coverage, quarter-level coverage and distribution denominators, QPA-band partitioning, direct checks against source Parquet, and an independently computed median. The primary population has 2,312,486 published Single rows from 2023 Q3–2025 Q4; the two measures have distinct eligible cohorts. Findings and source cautions are in [`FINANCIAL_FINDINGS.md`](FINANCIAL_FINDINGS.md). No additive total or final KPI was approved or calculated.

**Next recommended task:** Owner review of the Phase 6 gate, then a separately authorized Phase 7 plan for determination outcomes. That plan must choose the outcome grain and denominator, explain split/default/unknown handling, and set a cross-quarter counting convention before final outcome rates. Keep QPA/offers independent of service-detail outcomes.

## Proposed Phase 7 outcome-analysis acceptance criteria — not authorized

1. Obtain owner approval of the outcome question, reporting grain, eligible denominator, recognized payer/provider categories, split/default/unknown handling, and whether multi-quarter values are period observations or corrected lifetime disputes. Record consequential choices in `DECISION_LOG.md` before calculating rates.
2. Audit the actual service-detail outcome and selected-side fields against the archived CMS definitions, schema availability, and observed values by quarter and service category. Keep dispute-parent and line-item outcomes separate; do not infer a parent outcome from inconsistent line outcomes or infer party roles from initiating-party status.
3. Produce versioned, reproducible descriptive counts and rates only for a defensible population, with numerator, denominator, missing/ambiguous coverage, quarter and category labels, and cross-quarter correction caveats. Do not join QPA/offers dollars or QPA ratios to service-detail outcomes without an official validated business key.
4. Reconcile eligible and excluded records to the accepted Phase 4 line and parent populations, check key uniqueness and parent/line cardinalities, and independently verify consequential rates and source-label mappings. Preserve the published-versus-PUF determination difference of 41 rather than forcing equality.
5. Record code, source/output hashes, commands, tests, discrepancies, limitations, and an explicit Phase 7 gate verdict. Stop for owner review before causal/statistical modeling, final KPI publication, Phase 8, Power BI, or external release.

These are proposed acceptance criteria for planning only. D-0017 authorizes this documentation handover, not Phase 7 implementation or a final outcome-rate methodology.

## Phase 7 result and next gate

D-0019 approved the dispute-parent, directional-denominator, include-and-stratify-defaults, and period-observation choices above. The accepted `data/manifests/outcomes_phase7_2026-12-10_v2.json` hashes three Phase 4 inputs, six versioned SQL files, and five ignored exports. `src.validate_outcomes_phase7` passed full aggregate accounting, source-label and publisher checks, rates and default-stratum arithmetic, and the retained -41 gap. Findings and limits are in [`OUTCOME_FINDINGS.md`](OUTCOME_FINDINGS.md). The earlier "not authorized" heading above is historical.

**Next recommended task:** Owner review of the Phase 7 gate, then a separately authorized Phase 8 operations/prioritization plan. Before implementation, choose which publisher period measures and business-day duration cohorts are comparable, define the priority matrix population and thresholds, and keep any financial axis within the independent QPA/offers population unless a validated common key exists. No final KPI, statistical model, dashboard, or external release is approved by D-0019.

## Proposed Phase 8 operations and prioritization acceptance criteria — not authorized

1. Obtain owner approval of the exact operational questions and whether Phase 8 includes a priority matrix or only a feasibility verdict. Record each measure's publisher population, period basis, category scope, denominator, and interpretation before implementation. Use the accepted period-summary `Total Federal IDR disputes initiated`, `Total Closed Disputes`, and `Payment Determination Reached` values only where their published definitions align; do not sum `total` with category scopes or call a period closure-to-initiation ratio a cohort resolution probability.
2. Recheck archived CMS supplemental documentation before using additional Table 5 closure reasons such as ineligibility. These are not among the three measures in the accepted Phase 4 period-summary model; extract and validate a new source-labeled measure only if the owner approves it. Do not infer it from a residual or PUF outcomes.
3. Decide whether to analyze the published business-day duration field. If approved, validate its dispute-parent consistency, numeric/missing coverage, and the 2025 definition break; report periods under separate definitions, not as one pooled series. Do not derive a calendar-day duration or official backlog from unavailable paired dates or an unvalidated stock reconciliation.
4. Before constructing a priority matrix, demonstrate both axes describe the **same validated category and grain**. The Phase 6 QPA/offers rows have no public dispute/DLI key or service/geography linkage to Phase 5/7 detail, so no service- or geography-level financial matrix is currently supported. If no common population exists, document the matrix as deferred or propose a separately approved nonfinancial alternative; do not fabricate a join, additive dollars, predicted savings, or causal root causes.
5. Produce versioned queries and outputs only for approved, feasible measures. Show complete period/category row ledgers, missing and coverage counts, zero-denominator handling, thresholds and unranked groups if prioritization is authorized. Reconcile publisher values to the accepted model and any newly extracted supplemental source rows; independently verify consequential calculations, record hashes/tests/limitations, and issue an explicit Phase 8 gate verdict. Stop before Phase 9 Power BI, final KPI release, or external publication.

These are proposed exit checks for owner review. D-0020 authorizes a handover, not Phase 8 implementation or any new analytical methodology.

## Phase 8 result and next gate

D-0022 subsequently approved a narrow subset of the proposal: the three accepted publisher counts and same-quarter throughput, a dispute-parent business-day duration feasibility audit, and a priority-matrix feasibility verdict. The accepted `data/manifests/operations_phase8_2026-12-10_v3.json` hashes three Phase 4 inputs, three SQL files, and two ignored exports. `src.validate_operations_phase8` passed all 36 publisher period/scope rows, 24 duration quarter/category rows, complete parent/line accounting, period-era labels, and the retained -41 gap. Preliminary v1 and v2 manifests are retained. Observations and limits are in [`OPERATIONS_FINDINGS.md`](OPERATIONS_FINDINGS.md); exact commands and results are in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md). The earlier "not authorized" heading is historical.

**Next recommended task:** Owner review of the Phase 8 gate and a separately authorized Phase 9 Power BI plan. Before a dashboard build, choose which validated descriptive outputs to display, distinguish publisher counts from PUF observations, and decide whether final KPI definitions are needed. The current duration audit is not a duration metric, and the financial priority matrix is deferred. No new closure-reason extraction, final KPI, dashboard, statistical model, or public release is authorized by D-0022.

## Proposed Phase 9 Power BI acceptance criteria — not authorized

1. Obtain owner approval of the dashboard audience, page set, exact displayed measures, labels, filters, and whether descriptive Phase 5–8 outputs may be shown before final KPI definitions. If Power BI Desktop or PBIP export is unavailable, record the limitation and agree on an alternative deliverable before claiming a report exists. Do not silently finalize KPI definitions or change core methodology.
2. Use only accepted, hashed aggregate exports and their source manifests. Keep publisher period measures, PUF service-detail mix/outcomes, and independent QPA/offers distributions as separate populations. Preserve the `total`-scope overlap rule and the 41-record PUF/publisher difference; do not create a cross-population row join or infer financial values by service/geography.
3. Label every visual with period basis, population/grain, units, denominator and eligible coverage where applicable. Show closure-to-initiation as period throughput; keep the duration audit as a feasibility/coverage note rather than a duration KPI. Mark the financial priority matrix unavailable unless a separately approved common-grain method exists. Do not imply insurer loss, savings, causality, or system-wide coverage from PUF detail.
4. Validate all displayed totals, rates, filters, no-data states, and interactions against accepted SQL/CSV outputs with reproducible checks. Record report version, source hashes, commands or manual Power BI test steps, discrepancies, limitations, and an explicit Phase 9 gate verdict. Keep raw records and embedded sensitive extracts out of Git; stop before Phase 10 independent release validation or public publication.

These are proposed exit checks for owner review. D-0023 authorizes a handover only; it does not approve a dashboard, final KPI, new source, or publication.

## Phase 9 implementation and next gate

D-0025 approved the descriptive five-page PBIP plan, using only accepted Phase 5-8 aggregate exports and no final KPI labels. D-0026 approved a plain-language design pass. `powerbi/HealthcareIDR/HealthcareIDR.pbip` now contains five pages, 46 visuals, and nine disconnected source tables. `data/manifests/powerbi_phase9_2026-12-12_v18.json` is the accepted local build; v1-v17 are preliminary iterations. The independent source/artifact validator and PBIP structural validator pass, and a fresh Power BI Desktop copy rendered all five pages. A category slicer was checked against the accepted outcome CSV. See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for precise evidence and limits.

**Next task:** Owner review of the Phase 9 report and evidence. A separate Phase 10 plan should specify independent visual, accessibility, filter/no-data, and source-to-display checks before any release. Final KPI definitions, duration metric, financial priority matrix, commit/push, and public publication remain separate decisions.

### Proposed Phase 10 acceptance criteria — not authorized

1. Freeze the reviewed v18 report, its four accepted source manifests, and its 73 PBIP artifact hashes as the validation baseline. Record any later report change as a new version and rerun the applicable checks.
2. Independently reconcile each displayed number, denominator, period, category, unit, and eligible financial coverage to the accepted aggregate CSVs. Check publisher totals separately from PUF parents/lines and independent QPA/offers rows; retain the -41 determination difference and avoid adding overlapping `total` and category scopes.
3. In a fresh Power BI Desktop copy, verify all five pages at practical display sizes, chart reading order, color contrast, labels/tooltips, keyboard and screen-reader behavior where supported, scrolling tables, filter interactions, and empty/no-data combinations. Record screenshots, tested states, discrepancies, and fixes. Recheck Refresh now and Apply changes after changing `DataRoot` on a moved copy.
4. Rerun source/artifact, PBIP structure, Phase 8 regression, repository test, and Git safeguard checks. Confirm raw and generated aggregate datasets remain ignored and that no row-level data or unsupported cross-population relation entered the PBIP.
5. Issue an explicit independent release-validation verdict with remaining limits and owner sign-off. These checks do not approve final KPIs, a duration KPI, additive financial totals, a priority matrix, private Git publication, or public release; each needs a separate decision.
