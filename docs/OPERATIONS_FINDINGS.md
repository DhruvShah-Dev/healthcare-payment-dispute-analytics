# Phase 8 operations and prioritization feasibility

**Status:** Validated descriptive operations for the selected 2023 Q1–2025 Q4 CMS portal snapshot under D-0022. This is not a final KPI or public release. **Accepted evidence:** `data/manifests/operations_phase8_2026-12-10_v3.json`, three versioned SQL files under `sql/phase8/`, and two ignored CSVs under `reports/phase8_2026-12-10_v3/`. The v1 and v2 manifests and ignored exports remain as preliminary evidence; v2 added a period-era label check, and v3 keeps the duration export to audit counts only.

## Publisher period counts and throughput

`operations_period.csv` has one row for each of 12 quarters and three publisher scopes: emergency/non-emergency, air ambulance, and total. It uses only the three accepted Phase 4 `period_summary` measures: `Total Federal IDR disputes initiated`, `Total Closed Disputes`, and `Payment Determination Reached`. The source ID and row number for each measure remain in the export. `total` overlaps its two category scopes and must never be added to them.

The closure-to-initiation value is **same-quarter closures divided by same-quarter initiations in the same scope**. All 36 denominators in this snapshot are positive. This is a period throughput ratio: closures may originate from earlier initiation cohorts, so the ratio can exceed one and is not a probability that newly initiated disputes resolved. Across the 12 publisher `total` rows, the recorded counts sum to 4,702,403 initiations, 4,482,968 closures, and 3,484,207 payment determinations. These are sums of period flows, not unique lifetime disputes or a pooled cohort rate. Quarter/scope values and exact ratios are in the CSV.

## Duration feasibility audit

`duration_audit.csv` accounts for 8,338,286 service-detail lines and 3,484,166 `(period, tab, dispute_number)` parents across 24 quarter/category populations. All lines in this selected snapshot have a numeric `Length of Time to Make Determination`; every parent has one consistent numeric value. The audit found zero blank or marked lines, conflicting numeric parents, definition-conflict parents, wrong-era labels, negative values, fractional values, or unmatched parents. The 2023–24 definition covers 1,256,900 parents and 2,555,252 lines; the 2025 definition covers 2,227,266 parents and 5,783,034 lines. These are coverage counts, not a duration distribution or an approved KPI.

The archived CMS PUF General Information (source `cms-b07d51fdb6d98c50`, section "Updated field methodology: Length of Time") says the earlier measure ran from **certified IDR entity assignment to closure**, while 2025 Q1 onward runs from **dispute initiation to closure**. The dictionary's generic current field description does not override that historical change. The values are technically usable for **separately defined** later analysis, subject to owner approval of population, denominator, summary statistics, interpretation, and source wording. They must not be pooled as one comparable time series. The PUF quarter describes closed payment determinations, so duration observations are a selected closed population, not all initiated disputes. No duration distribution, calendar-day duration, or backlog was derived.

## Prioritization feasibility verdict

A service- or geography-level financial priority matrix is **deferred**. The independent QPA/offers rows have no public dispute or DLI identifier and no validated service/geography join to the detail records. The Phase 6 offer-gap values therefore cannot be attached to Phase 5/7 service or geography categories, and the current models cannot support the planned volume-versus-financial-gap axes on a common category and grain. No ranking, additive dollars, savings estimate, or alternative nonfinancial matrix was made. A later matrix requires a validated common population or a separately approved alternative question and axes.

Additional Table 5 closure reasons, including ineligibility, were not extracted. The accepted Phase 4 period model contains only the three measures above. The PUF parent count remains 41 below the published determination count; no source row was inserted to force equality. Historical source revisions, cross-quarter correction identities, QPA reliability, and full 2025 CSV/XLSX cell equivalence remain unresolved.

## Reproduction

From the repository root, use fresh versioned paths:

```powershell
python -u -B -m src.operations_phase8 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase8_NEW_VERSION --manifest data/manifests/operations_phase8_NEW_VERSION.json
python -B -m src.validate_operations_phase8 --manifest data/manifests/operations_phase8_NEW_VERSION.json
```

The builder refuses existing versioned output paths. The independent validator checks input, SQL and CSV hashes, published source values and lineage, throughput arithmetic, parent/line accounting, duration status partitions, Phase 2 profile counts, and the retained -41 gap. Executed commands and the gate verdict are in [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md).
