# Phase 7 descriptive dispute outcomes

**Status:** Validated descriptive rates for the approved 2023 Q1–2025 Q4 portal-linked snapshot; not a final KPI or public release. **Authority:** D-0019. **Accepted evidence:** `data/manifests/outcomes_phase7_2026-12-10_v2.json` and ignored exports under `reports/phase7_2026-12-10_v2/`. The v1 manifest and exports remain local as preliminary audit artifacts; v2 adds the builder's explicit parent-key and line-accounting check. Their SQL and CSV hashes match.

## Population and definitions

The input is the accepted Phase 4 service-detail model. A parent observation is one `(period, tab, dispute_number)`; 8,338,286 lines resolve to 3,484,166 period/category parent observations. The reporting period is the PUF determination quarter, not an initiation cohort. Cross-quarter ID reuse remains in the published period observations. A read-only source audit and the Phase 7 build found no parents with conflicting `Payment Determination Outcome` values among their lines. Five parents have conflicting `Default Decision` labels and remain in the primary outcome rate but in the unknown/inconsistent default stratum.

The source labels `In Favor of Provider/Facility/AA Provider` and `In Favor of Plan/Issuer` map to provider and payer. `Split Decision` is separate. Null or any other label is missing/other; conflicting line values would be inconsistent. The directional denominator is **provider + payer parent observations**. Provider and payer rates use that denominator; split and missing/other shares use all parents. Default `Yes` and `No` are separate strata; `NR`, `N/R`, `N/A`, null, and conflicting labels are unknown/inconsistent. Defaults are included in the primary directional rate. The raw-label export records the line-level selected-offer field for audit only; it is not a second outcome rate.

## Observations

| Pooled period observations | Parents | Provider | Payer | Split | Missing/other | Provider share of directional |
|---|---:|---:|---:|---:|---:|---:|
| Emergency/non-emergency | 3,396,127 | 2,907,087 | 486,158 | 2,861 | 21 | 85.67% |
| Air ambulance | 88,039 | 78,479 | 9,404 | 155 | 1 | 89.30% |
| Both categories, no overlapping publisher total added | 3,484,166 | 2,985,566 | 495,562 | 3,016 | 22 | 85.76% |

Across both categories, 3,481,128 parents have a recognized directional outcome, or 99.91% of modeled parents. Of 680,043 default-yes parents, 680,028 have a directional outcome and 86.97% of those favor the provider. Of 2,802,463 default-no parents, 2,799,459 have a directional outcome and 85.48% favor the provider. The 1,660 unknown/inconsistent default parents are displayed separately. Quarter/category results and exact unrounded rates are in `rates.csv` and `default_rates.csv`; counts and denominator coverage are in `outcome_ledger.csv` and `population.csv`.

These are observed administrative outcomes, not payer loss, payment amounts, insurer performance, causal effects, or success probabilities for future disputes. Differences between default strata may reflect case mix and process selection. The PUF parent sum is 41 below the supplemental Table 5 determination total; no record was added to force a match. Cross-quarter corrections are unclassified, so pooled values are period observations rather than unique lifetime disputes. The source window is the selected current-portal snapshot; historical revisions outside it remain unverified. The independent QPA/offers population has no validated join to outcomes.

## Reproduction and gate

From the repository root, choose new versioned paths:

```powershell
python -u -B -m src.outcomes_phase7 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase7_NEW_VERSION --manifest data/manifests/outcomes_phase7_NEW_VERSION.json
python -B -m src.validate_outcomes_phase7 --manifest data/manifests/outcomes_phase7_NEW_VERSION.json
```

The six versioned queries under `sql/phase7/` define the parent audit, source-label audit, population, outcome ledger, primary rates, and default strata. The manifest hashes three model inputs, SQL, and five exports. See [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md) for executed checks. Owner review is the next gate before Phase 8, final KPIs, statistical modeling, a dashboard, or external release.
