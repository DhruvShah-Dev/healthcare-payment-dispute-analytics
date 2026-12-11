# Phase 6 financial distributions: QPA and offers

**Status:** Descriptive analysis for the approved portal-linked 2023 Q1–2025 Q4 snapshot; not a final KPI, additive dollar exposure, or released finding. **Authority:** D-0016. **Accepted evidence:** `data/manifests/financial_phase6_2026-12-10_v2.json` and ignored exports under `reports/phase6_2026-12-10_v2/`. The preliminary v1 export remains local for audit.

## Population and calculations

The input is the independent 8,338,286-row Phase 4 `qpa_offers` model. The primary analysis uses the 2,312,486 rows labeled `Single` in 2023 Q3–2025 Q4, where line-item type is published. The 184,526 rows from 2023 Q1–Q2 have no published type in this group, and 5,841,274 later rows have another type; both populations remain in the eligibility and diagnostic exports. No QPA row was joined to service-detail outcomes, location, or dispute IDs.

| Measure | Eligible row rule | Eligible rows | Share of primary population |
|---|---|---:|---:|
| Absolute provider–plan offer gap, USD | Both offer fields numeric and nonnegative | 1,707,963 | 73.9% |
| Prevailing offer / QPA, unitless | Prevailing offer numeric and nonnegative; QPA numeric and positive | 1,979,423 | 85.6% |

Literal zero offers remain eligible. The gap is an absolute *submitted-offer difference*, not an amount paid or a payer loss. The ratio compares the recorded selected offer with a recorded benchmark, not with a validated fair price. Measure-specific denominators differ because the gap requires both submitted offers and the ratio requires prevailing offer and QPA. The earlier 1,641,118-row Phase 3 flag requires **all four** numeric fields, positive QPA, and Single type; it is a narrower syntactic intersection, not a certified financial cohort. `eligibility.csv` accounts for every source row per measure and quarter/type; `coverage.csv` gives each quarter's eligible count, primary denominator, and fraction. Missing/marked values are excluded from each measure and counted separately; zero is not treated as missing.

## Observed distributions

| Measure, eligible rows only | Median | IQR (P25–P75) | P90 | P95 |
|---|---:|---:|---:|---:|
| Absolute offer gap, USD | $763.59 | $314.26–$2,962.48 | $8,962.06 | $18,720.13 |
| Prevailing-to-QPA ratio | 3.995 | 2.138–9.603 | 28.941 | 62.973 |

These are pooled *row-level* distributions across ten release quarters, not dispute-level or unique-lifetime-dispute statistics. Quarter-specific values, counts, minima, and maxima are in `distributions.csv`. The largest recorded eligible gap is $750,006,148, from 2024 Q3 source ID `cms-c06c624cbe86a2ed`, row 116910; the recorded plan offer is $750,014,648 and provider offer is $8,500. The value was retained, not corrected or capped. Its plausibility is unverified. The maximum ratio is 5,850,000; extreme ratios require care because small QPAs may be placeholders or unit prices under the CMS disclaimer.

## QPA sensitivity and source diagnostics

Of the 1,979,423 eligible ratio rows, 303 have positive QPA below $1, 32 have QPA above $1 million, and 1,979,088 have QPA from $1 through $1 million. The ratio median is 3.995 overall and 3.995 to three decimals in the middle band. The below-$1 band has median 177,500; these rows strongly affect the upper tail. These bands are *diagnostics*, not evidence that either extreme is erroneous; the primary distribution retains them. `sensitivity.csv` provides each band's median, P90, P95, and count by quarter and overall.

Across all QPA rows, diagnostics found 86 nonpositive QPAs, 10,651 positive QPAs below $1, and 54 above $1 million. No negative provider, plan, or prevailing offers were found. For rows with all three offer amounts numeric, the prevailing offer matched at least one submitted offer within one cent. `diagnostics.csv` and `markers.csv` give quarter/type counts and publisher marker states. The QPA source can contain unverified, nominal, or unit-price values; no independent benchmark reliability certification was possible from these records.

## Reproduction, limits, and next gate

From the repository root, use fresh versioned output paths:

```powershell
python -u -B -m src.financial_phase6 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase6_NEW_VERSION --manifest data/manifests/financial_phase6_NEW_VERSION.json
python -B -m src.validate_financial_phase6 --manifest data/manifests/financial_phase6_NEW_VERSION.json
```

The six queries under `sql/phase6/` define the row ledger, field diagnostics, marker states, coverage, distributions, and QPA bands. The manifest hashes the model input, SQL, and exports. See `VALIDATION_REPORT.md` for executed checks. The official field definitions and disclaimer are archived in `data/raw/` and referenced by `DATA_DICTIONARY.md` and `SOURCE_NOTES.md`.

Phase 6 did not resolve the 41-record service-detail/publisher count gap, repeated cross-quarter IDs, historical revisions, full 2025 format equivalence, or QPA reliability. It did not calculate an additive dollar total, amount above initial payment, outcome rate, final KPI, statistical model, prioritization score, or dashboard. Owner review is required before Phase 7 or use of these values as a final business measure.
