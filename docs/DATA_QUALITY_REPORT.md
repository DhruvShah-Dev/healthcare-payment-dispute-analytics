# Phase 2 data-quality and feasibility audit

## Phase 9 report data-quality boundary

The accepted `data/manifests/powerbi_phase9_2026-12-12_v18.json` verifies four accepted Phase 5-8 source-manifest hashes, the aggregate CSV hashes, nine import-table row counts, and 73 PBIP artifact hashes. The nine report tables are disconnected so publisher periods, PUF service-detail parents/lines, and independent QPA/offers rows cannot be joined inside the report. The Phase 9 validator checks visual population bindings, service-line bucket accounting, financial eligibility/coverage, outcome arithmetic, publisher throughput, duration-era labels, and the retained -41 PUF/publisher determination difference. See [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

These are report-lineage and calculation checks, not a fresh raw-source quality audit. Phase 9 did not rehash the 39 raw files, rescan source rows, prove full 2025 CSV/XLSX cell equality, resolve historical revision or cross-quarter correction identity, certify QPA reliability, or explain individual records in the 41-count difference. Ignored aggregate CSVs must remain available for a local Desktop refresh. The report's `DataRoot` parameter points to this checkout and needs updating if it moves.

## Phase 8 operations and duration audit

The accepted `data/manifests/operations_phase8_2026-12-10_v3.json` reconciles 36 publisher period/scope rows to the Phase 4 108-row period summary. The 24-row duration audit accounts for all 8,338,286 detail lines and 3,484,166 dispute parents. All duration lines are numeric in the selected snapshot, with zero blank, marked, negative, or fractional values; all parents have one consistent numeric value and the expected period-era definition label. This establishes source-field coverage and parent consistency, **not** comparability across the 2025 definition break or an approved duration KPI. Preliminary v1 and v2 manifests are retained. The validator retained the 41-record PUF/publisher determination difference. See [`OPERATIONS_FINDINGS.md`](OPERATIONS_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

The QPA/offers population still has no validated link to service/geography detail, so a financial priority matrix on those categories remains unsupported. Additional Table 5 closure reasons were not extracted. The Phase 7 sections below are historical; the Phase 8 verdict is above.

The archived CMS PUF General Information (`cms-b07d51fdb6d98c50`) explicitly says the pre-2025 duration began at certified IDR entity assignment, whereas 2025 Q1 onward begins at dispute initiation. The generic current-data-dictionary wording describes initiation-to-closure; it must not be applied retroactively to earlier quarters.

## Phase 7 outcome audit

The accepted Phase 7 parent audit covers all 8,338,286 service-detail lines and 3,484,166 quarter/category parents. It found 0 parents with conflicting `Payment Determination Outcome` labels across their lines and 5 with conflicting `Default Decision` labels. The latter remain in the primary directional outcome rate but appear in the unknown/inconsistent default stratum. The source-label export records outcome, line-level selected side, and default labels by quarter/category; its counts reconcile to all lines. The complete parent outcome ledger and quarter/category rates are in the accepted `data/manifests/outcomes_phase7_2026-12-10_v2.json` output. The PUF remains 41 determinations below the published Table 5 total. Cross-quarter reuse, historical revisions, and individual reasons for the gap remain unresolved; this descriptive audit does not certify a final KPI or causal interpretation.

**Next-phase feasibility limit:** The accepted `period_summary` contains only published initiations, total closures, and payment determinations by period/scope. Ineligibility and other closure reasons require a new, source-validated supplemental extraction if approved. The QPA/offers population still has no validated dispute, service, or geography join, so a service- or geography-level volume/financial priority matrix cannot be built from the current models. The published business-day duration changes definition in 2025; Phase 7 did not audit it as a measure. These are constraints for the proposed Phase 8 gate, not new findings or approved calculations.

**As of:** 2026-12-09  
**Scope:** Archived CMS 2023 Q1–2025 Q4 core PUFs and supplemental tables. This is source profiling, not a cleaned dataset or analytical finding.  
**Reproducible method:** [`PROFILE_RUNBOOK.md`](PROFILE_RUNBOOK.md). Machine evidence is under `data/manifests/` in `profile_2026-12-09.json`, `supplemental_profile_2026-12-09.json`, `reconciliation_2026-12-09.json`, `count_reconciliation_2026-12-09.json`, and `amount_feasibility_2026-12-09.json`.

This document retains the Phase 2 source audit. The Phase 3 staging quality addendum below records the later, separately validated state.

## Source coverage and shape

All 24 core source files were read: 12 quarterly PUFs and 12 supplemental workbooks. The PUF profile covers 36 canonical data groups and 16,676,572 physical data rows across those groups. Half are service-detail rows (8,338,286); the other half are the separate QPA and Offers group (8,338,286). **Do not add these as distinct disputes.** All 60 supplemental tabs were read; each workbook contains 14 numbered published table headings. Supplemental physical rows are layout rows, not fact records.

The PUF scan found 0 wholly blank data rows, 0 short rows, 0 long rows, and 0 syntactically invalid values in fields explicitly parsed as numeric after CMS marker tokens were separated. The two service-detail groups have 0 repeated normalized full-row hashes and 0 blank DLI identifiers. The QPA and Offers group has 3,895,486 repeated normalized full-row hashes; it has no public DLI/dispute identifier, so repetition alone is **not** evidence of erroneous duplication. No source row was removed or imputed.

All 12 CSV-to-XLSX checks for 2025 matched workbook-reported row counts, headers after trimming formatting-only trailing blanks, and 100 corresponding rows per group after date-value normalization. The initial full profile recorded four date-format differences in 2025 Q3/Q4 service-detail samples; the separate `reconciliation_2026-12-09.json` check supersedes those representation-only flags. This is a deterministic sample comparison, not a full cell-by-cell equivalence proof.

## Grain and reconciliation risks

The service-detail tabs expose CMS-defined Dispute Number and DLI Number identifiers. The audit found 960,213 quarter/dispute groups with multiple distinct DLIs, consistent with the need to keep dispute and line-item grains separate. No quarter/DLI identifier appeared in both service-detail groups. Across quarters, 8,649 DLI identifiers and 3,310 dispute identifiers appeared more than once; CMS documents that corrected disputes can appear in a later release quarter. These counts do not identify which repeats are corrections.

Supplemental Table 5 reports 3,484,207 payment determinations across the 12 quarters. Summed within-quarter distinct PUF Dispute Number counts are 41 lower, spread over 10 of the 24 service-category/quarter comparisons; the largest single difference is 16 in 2023 Q1 emergency/non-emergency. The other 14 comparisons match. The QPA group row count equals the combined service-detail row count in every quarter, but equal counts do not create a join key. Use publisher-defined supplemental counts for system-wide determination volume; investigate the 41-record difference before claiming full PUF reconciliation. CMS notes that some payment-determination disputes with no included eligible line items are absent from the PUF, but the specific cause of each difference has not been verified here.

## Monetary and missing-value risks

CMS documents `N/R` or `NR` as not reported, `N/A` as not applicable, `+` as unavailable QPA-related percentage, `^` as privacy suppression, `*` as a division-by-zero percentage marker, and `REDACTED` as free-text redaction. The profile preserves literal marker counts separately from blank cells and numeric values. Other marker-like strings require field-level interpretation before transformation.

| QPA and Offers field | Numeric rows | Nonnumeric/marker rows | Notable source values |
|---|---:|---:|---|
| QPA | 6,368,693 | 1,969,593 | 86 negative; 10,651 positive but below $1; 54 above $1 million |
| Provider/Facility Offer | 7,163,200 | 1,175,086 | 7,919 zero; 60 above $1 million |
| Health Plan/Issuer Offer | 5,842,337 | 2,495,949 | 460,332 zero; 25 above $1 million |
| Prevailing Offer | 7,322,156 | 1,016,130 | 78,368 zero; 49 above $1 million |

These are source values and screening thresholds, not error verdicts. CMS warns that captured QPAs can be unverified, nominal placeholders, or unit prices. Of 8,338,286 QPA/offers rows, 5,661,154 have both offer fields syntactically numeric, and 4,963,704 also have numeric prevailing offer and positive QPA (59.5% of rows). This is **syntactic coverage only**; it does not establish benchmark validity, comparable units, or additive dollars. The QPA tab has 345,738 `Component Item or Service` rows where that field is published; CMS says bundled components do not receive their own determination. The line-item-type field is absent from that tab in 2023 Q1–Q2, so an all-window dollar sum cannot be approved from these rows.

Initial Payment Amount and Cost-Sharing Amount occur only in the 2025 Q3–Q4 QPA group. The amount audit found 111 negative initial-payment values and 42 negative cost-sharing values; their meaning requires source-level review before any derived financial KPI. Zero offers or payments are retained, not treated as missing by default.

## Date and schema limits

Date of Initiation appears in the two service-detail groups only in 2025 Q3–Q4. The recorded ranges are 2022-05-04 to 2025-09-19 for 2025 Q3 emergency/non-emergency, 2022-07-20 to 2025-09-17 for Q3 air ambulance, 2022-04-21 to 2025-12-18 for Q4 emergency/non-emergency, and 2022-06-06 to 2025-12-15 for Q4 air ambulance. The parser found 0 invalid date strings in those fields. A pre-quarter initiation date is plausible because the PUF quarter is defined by closure, not initiation. The published duration field measures business days and changes its starting event in 2025; do not pool earlier and later values as one definition.

Field availability and raw label changes are in [`SCHEMA_COMPATIBILITY.md`](SCHEMA_COMPATIBILITY.md). Historical fields absent from a file are unavailable, not zero. No historical revisions absent from the current CMS portal were audited.

## Phase 2 gate assessment (historical)

Phase 2 source profiling is complete for the selected portal snapshot. Phase 3 must retain the QPA identifier gap, cross-quarter correction risk, monetary marker rules, and 2025 duration break as explicit design constraints. Owner review is required before choosing transformation rules or final KPI definitions.

## Phase 3 staging quality addendum

**Completed and validated:** D-0008 approved lineage-preserving standardization for the selected snapshot. The accepted `data/manifests/staging_2026-12-09_v2.json` accounts for 104 profiled tabs: 16,679,215 source rows = 16,679,215 staged rows + 0 quarantined rows. Of these, 16,676,572 are PUF data rows and 2,643 are PUF/supplemental layout rows. The independent `src.validate_stage` check matched source IDs, raw SHA-256, quarter/tab, Parquet metadata, detail business-key counts, and row lineage. It reproduced 960,213 period/dispute groups with multiple DLIs and 0 period/DLI IDs shared across detail tabs. The 3,310 reused dispute IDs and 8,649 reused DLI IDs remain flagged, not removed or classified as corrections.

The staging screen partitions the 8,338,286 QPA/offers rows by the ordered rules in [`TRANSFORMATION_RULES.md`](TRANSFORMATION_RULES.md):

| Screen result | Rows | Interpretation |
|---|---:|---|
| Candidate single-item rows | 1,641,118 | Syntactically numeric provider, payer, and prevailing offers with positive QPA; **not** validated additive dollars. |
| Line-item type unavailable | 184,526 | 2023 Q1–Q2 cannot enter this restricted screen. |
| Not a single item | 5,841,274 | Includes batched, bundled, component, and other types under the ordered screen. |
| Required amount missing or marked | 671,346 | Applies after the single-item and period checks. |
| Nonpositive QPA | 22 | Applies after the preceding screen checks. |

These categories are mutually exclusive screen outcomes, not error verdicts. The wider Phase 2 screen of 4,963,704 rows had no single-item restriction and must not be labeled as the Phase 3 cohort. The QPA/offers group still has no public dispute/DLI join key. A record passing the screen has not been certified for monetary comparability or summation.

**Unresolved:** The PUF distinct-dispute count remains 41 below the published Table 5 total; the source-population reason for each difference is not proven. Historical revisions outside the current portal inventory, QPA placeholders/unit prices, bundled/batched additivity, cross-quarter correction identity, and full 2025 CSV/XLSX cell equality remain unverified. The published business-day duration field changes definition in 2025; a final duration KPI is not defined. No source value was capped, corrected, or imputed.

**Proposed Phase 4 check, not completed:** Validate any dispute parent/line relationship at documented keys, retain the QPA group as an independent population, and require explicit owner decisions before final monetary or multi-quarter KPI logic. The Phase 3 gate verdict is in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

## Phase 4 structural quality addendum

**Completed and validated under D-0010:** The accepted `data/manifests/model_phase4_2026-12-09_v3.json` references 8,338,286 service-detail DLI lines, 3,484,166 quarter/tab dispute parents, 8,338,286 independent QPA/offers rows, and 108 publisher measure/scope rows. `src.validate_model` checked stage-to-model lineage in both directions, unique line and parent keys, parent/line counts and references, 960,213 parents with multiple DLIs, and 0 period/DLI IDs shared across detail tabs. It retained the 1,641,118-row monetary *candidate screen* and the PUF-minus-published determination difference of -41. The modeled period `total` scope is marked as overlapping its two category scopes; no combined subtotal is reported as a new observation. See [`MODEL_CONTRACT.md`](MODEL_CONTRACT.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Still unresolved:** The source-population reason for each of the 41 missing PUF determinations, historical revisions outside the selected portal snapshot, cross-quarter correction identities, QPA reliability, monetary comparability and additivity, full 2025 CSV/XLSX cell equivalence, and a final duration KPI. Modeling did not resolve these source limitations or certify the candidate monetary rows for financial aggregation. The preceding Phase 3 proposal is retained as historical text; the Phase 4 relationship checks are now complete.

## Phase 5 descriptive quality addendum

**Completed under D-0013:** The accepted `data/manifests/eda_phase5_2026-12-10_v2.json` indexes 24 quarter/category population rows, 108 publisher measure/scope rows, 44,786 detailed dimension rows, and 628 displayed line-mix rows. `src.validate_eda` matched the 8,338,286 service-detail lines and 3,484,166 quarter/category dispute parents to the independent Phase 2 profile. It verified that service-code, service-location, and line-item-type counts each sum to all lines in the corresponding quarter/category, including missing or marked values. The published-determination comparison retains the -41 gap. See [`EDA_FINDINGS.md`](EDA_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Observed field coverage:** Service code is missing or marked on 114 emergency/non-emergency lines and 0 air-ambulance lines. Service location is missing or marked on 85,974 and 51 lines, respectively. Line-item type has 0 missing or marked lines in both categories. These are observations from the accepted Phase 5 dimension export, not exclusions or corrected source values. Shares in the Phase 5 report use all line rows as denominators and label missing values separately.

**Carried limits:** The Phase 5 export does not resolve the cause of the 41-record gap, classify repeated cross-quarter identifiers, verify unlinked historical source revisions, certify monetary comparability, or prove full 2025 CSV/XLSX cell equality. No QPA/offers records were included in the descriptive mix, and no source data were rewritten. The accepted v2 export supersedes the local preliminary v1 for findings; both remain locally retained for audit.

## Phase 6 QPA/offers quality addendum

**Completed under D-0016:** The accepted `data/manifests/financial_phase6_2026-12-10_v2.json` indexes six hashed aggregate exports from the 8,338,286-row independent QPA/offers model. Its validator reconciled every row to exactly one eligibility status **for each measure**, checked marker-state counts for the four required fields, matched the 1,641,118 Phase 3 candidate flags, and verified the 22 quarter/overall coverage and distribution rows. The v1 manifest and local exports are preliminary audit artifacts; v2 adds explicit coverage. See [`FINANCIAL_FINDINGS.md`](FINANCIAL_FINDINGS.md) and [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).

**Comparable-record coverage:** The published `Single` type is available in the QPA/offers group from 2023 Q3 onward; 2,312,486 such rows form the primary population. Of these, 1,707,963 have both numeric nonnegative submitted offers for the absolute gap and 1,979,423 have numeric nonnegative prevailing offer and positive QPA for the ratio. The exclusions and denominators differ by measure, and `coverage.csv` records each quarter's eligible fraction. The earlier Phase 3 flag is only a narrower four-field syntax screen, not a certified financial cohort.

**Observed quality signals:** Across all QPA rows, 86 QPAs are nonpositive, 10,651 are positive below $1, and 54 exceed $1 million; provider, plan, and prevailing offers have no negative recorded numeric values. Within the eligible ratio cohort, 303 QPAs are below $1 and 32 exceed $1 million. The largest eligible absolute offer gap is $750,006,148; its source row is identified in `FINANCIAL_FINDINGS.md`. These values were retained and placed in sensitivity or diagnostic outputs, not declared errors or corrected. For rows with three numeric offer amounts, the prevailing offer matched at least one submitted offer within one cent.

**Unresolved:** CMS warns that captured QPAs may be unverified, nominal placeholders, or unit prices. The source does not certify benchmark comparability for each row or non-overlap for an additive dollar total. The QPA/offers group still has no public join key to service detail; 2023 Q1–Q2 lack its line-item type. Historical revisions outside the selected portal listing, complete 2025 CSV/XLSX cell equivalence, cross-quarter correction identity, and the unrelated 41-record PUF/publisher gap remain unresolved. Phase 6 produced descriptive distributions only; no final monetary KPI or additive exposure was validated.
