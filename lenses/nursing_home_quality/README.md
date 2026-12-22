# Nursing Home Quality and Staffing

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/nursing_home_quality/`.

**Question:** Do nursing home staffing levels line up with inspection results and penalties, and how do ownership types and chains compare?

**Data (official CMS Provider Data Catalog, November 2026 refresh):** [Provider Information](https://data.cms.gov/provider-data/dataset/4pq5-n9py), [Penalties](https://data.cms.gov/provider-data/dataset/g6vv-u9sr), [Health Deficiencies](https://data.cms.gov/provider-data/dataset/r5ix-sfxw). URLs, times and SHA-256 hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py
python -B scripts/build_analysis.py   # DuckDB models + statistics -> data/processed/*.csv + reports/nursing_home_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/nursing_home_findings.md](reports/nursing_home_findings.md)**: ownership comparison, staffing quintiles, adjusted regression (OLS on survey score, logistic on any fine), chain view, citation severity, fine concentration and a reconciliation of the facility and penalty files.

## Method notes that matter

- **Associations, not causes.** Staffing is payroll-reported and outcomes span about three inspection years; direction cannot be established. The adjusted model controls ownership, size, urban/rural, chain membership and recent ownership change, not resident acuity or state rules.
- **Survey score direction:** *Total Weighted Health Survey Score* is higher for worse results.
- **Chains are a screening view.** Facility averages, not case-mix adjusted. The report names only the eight largest chains and gives the overall spread; it does not publish a worst-operator list, because many small chains are named after private individuals.
- **Partial years.** Penalty records run 2023-11-18 to 2026-10-21; first and last calendar years are partial.
- Missing staffing values are excluded, never zero-filled.


## Figures

![staffing vs inspection](reports/figures/staffing_vs_inspection.png)

Regenerate: `python -B _common/charts.py nursing_home_quality` (run from `lenses/`).
