# Medicare Advantage Star Ratings and Enrollment

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/medicare_advantage_stars/`.

**Question:** How are Medicare Advantage contracts rated, how concentrated is enrollment among parent organizations, and do higher-rated contracts grow faster, especially at the 4-star quality-bonus line?

**Data (official CMS):** [Star Ratings data tables, 2024-2027](https://www.cms.gov/medicare/health-drug-plans/part-c-d-performance-data) and [Monthly Enrollment by Contract](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-advantagepart-d-contract-and-enrollment-data/monthly-enrollment-contract) (October 2024, 2025, 2026). URLs, times and hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py
python -B scripts/extract.py        # normalizes the CSV/XLSX star tables and enrollment zips into data/interim/
python -B scripts/build_analysis.py # -> data/processed/*.csv + reports/medicare_advantage_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/medicare_advantage_findings.md](reports/medicare_advantage_findings.md)**: rating distribution and enrollment mix, year-to-year movement, enrollment growth by rating (unadjusted and adjusted, including a within-parent comparison), parent concentration and reconciliation.

## Method notes that matter

- **Timing.** Star year Y is published in October of Y-1 and applies to plan year Y. Each rating is paired with the contract's enrollment in October Y-1 (baseline) and October Y (follow-up). Only the 2025 and 2026 star years have both enrollment months.
- **Rating used.** Overall for MA-PD contracts, Part C for MA-only contracts; PDP-only contracts have no MA rating. Contracts that are too new, too small or lack data are excluded, not treated as low-rated.
- **Exits are not growth.** Contracts absent in the follow-up October (terminated, merged or renumbered) are counted separately because members may have moved to other contracts.
- **Values can be revised.** Each zip carries the latest CMS-published summary table; some years include post-appeal corrections, so a rating can differ from what members saw during open enrollment.
- **Association only.** The model controls size, SNP status, organization type and cohort, and a second model compares contracts within the same parent. Benefits, premiums, market entry and marketing are not observed.


## Figures

![ratings and growth](reports/figures/ratings_and_growth.png)

Regenerate: `python -B _common/charts.py medicare_advantage_stars` (run from `lenses/`).
