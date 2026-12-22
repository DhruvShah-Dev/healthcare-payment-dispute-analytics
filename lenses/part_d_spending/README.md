# Medicare Part D Drug Spending

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/part_d_spending/`.

**Question:** Where does Medicare Part D spending concentrate, how much sits in brand-name products, and how large is the gross brand-vs-generic price gap?

**Data (official CMS, 2024 data year):** [Spending by Drug](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-spending-by-drug/medicare-part-d-spending-by-drug), [Prescribers by Geography and Drug](https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-geography-and-drug), [Prescribers by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-provider). URLs, retrieval times and SHA-256 hashes are in [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py          # download + hash (~800 MB)
python -B scripts/build_analysis.py   # DuckDB models -> data/processed/*.csv + reports/part_d_findings.md
python -B -m pytest tests -q          # invariant checks
```

Requires `duckdb` and `pytest` (see the repo's `requirements-profile.txt`).

## Results

All numbers are generated into **[reports/part_d_findings.md](reports/part_d_findings.md)**: brand vs generic mix, concentration, a generic-substitution screen with sensitivity, unit-price movement, state, specialty and rural/urban views, and a reconciliation table.

## Method notes that matter

- **Brand vs generic is inferred.** The drug-level file has no brand flag. A product is "generic-labeled" when the first word of its name matches the generic name (CMS writes generics as `Levothyroxine Sodium*`, `Metformin HCl ER`, truncated `Butalb`). A first, exact-name rule was tested and rejected because it put generic claims at 56%. The accepted rule is checked against CMS's official prescriber-level brand/generic split in the findings report and in `tests/`.
- **The substitution "gap" is not savings.** It is brand volume x (brand spend per unit - generic spend per unit), floored at zero, on two volume bases (claims, dosage units); the headline is the smaller per molecule. Spending is gross, before manufacturer rebates, and ignores formulation, exclusivity and clinical appropriateness.
- **Suppression is not zero.** Suppressed prescriber cells are NULL; official shares use only prescribers with no suppressed cell and at least 100 claims, and coverage is reported.
- **Different CMS products are reconciled, not forced to match** (see the reconciliation table).
- State, specialty and rural/urban differences reflect drug mix and patient population, not prescriber quality.

## Layout

`scripts/` acquisition and build · `sql/01_models.sql` all models · `tests/` invariants · `reports/` generated findings · `data/manifests/` provenance (raw and processed data are git-ignored).


## Figures

![brand generic mix and gap](reports/figures/brand_generic_mix_and_gap.png)

Regenerate: `python -B _common/charts.py part_d_spending` (run from `lenses/`).
