# Healthcare Access Gaps

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/access_gaps/`.

**Question:** Where do high chronic-disease burden and designated primary-care shortages overlap, and are shortage areas actually sicker once state and county size are accounted for?

**Data (official):** [CDC PLACES county estimates, 2025 release](https://data.cdc.gov/d/i46a-9kgh) (modelled, age-adjusted) and [HRSA primary care HPSA detail](https://data.hrsa.gov/data/download). URLs, times and hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py
python -B scripts/normalize_hpsa.py    # drops the HRSA file's empty trailing header column into data/interim/
python -B scripts/build_analysis.py    # -> data/processed/*.csv + reports/access_gaps_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/access_gaps_findings.md](reports/access_gaps_findings.md)**: coverage, burden and preventive-care gaps by designation, an adjusted model, burden quartiles, county size, double-burden counties by state, and reconciliation.

## Colorectal screening opportunity map

**Question:** Which counties have the most adults not up to date with colorectal screening, and are there enough primary care physicians to reach them?

> **The screening rates are from 2022.** PLACES 2025 still uses 2022 survey responses for this measure, and the rates are modelled.

```powershell
python -B scripts/acquire_screening.py   # Census ages, ZIP-county file, HRSA AHRF, CMS 2024 (about 540 MB)
python -B scripts/normalize_ahrf.py      # keeps 6 of AHRF's 8,500 columns
python -B scripts/build_screening.py     # -> data/processed/screening_*.csv + reports/screening_opportunity_findings.md
cd ../..; python -B src/build_screening_pbip.py   # -> powerbi/ScreeningOpportunity
```

Run `acquire.py` and `normalize_hpsa.py` (above) first. Results: **[reports/screening_opportunity_findings.md](reports/screening_opportunity_findings.md)**. Field-team view: [powerbi/ScreeningOpportunity](../../powerbi/ScreeningOpportunity/README.md).

![Counties with the most unscreened adults, and the share of stool tests billed by labs](reports/figures/screening_opportunity.png)

![Power BI opportunity map](../../docs/images/screening-map.png)

**Sources:** [CDC PLACES 2025](https://data.cdc.gov/d/i46a-9kgh), [HRSA Area Health Resources Files CY2024](https://data.hrsa.gov/data/download?data=AHRF), [CMS Physician & Other Practitioners 2024](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners), Census [county ages](https://www.census.gov/data/tables/time-series/demo/popest/2020s-counties-detail.html) and [ZIP-to-county file](https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html). Hashes: [screening_manifest.json](data/manifests/screening_manifest.json).

- **Unscreened adults** = Census residents aged 45-75 x (1 - crude PLACES rate). All 3,143 counties are ranked.
- **Adult PCPs** = office-based MDs and DOs in primary care, without pediatricians or residents. Nurse practitioners and physician assistants are not included.
- **CMS claims never feed the ranking.** CMS lists a service under whoever performed it, so a lab-run stool test points to the lab, not the ordering clinician. CMS data are used only to place practices by ZIP code.

## Method notes that matter

- **PLACES values are model-based estimates**, not direct counts. Burden index = mean z-score of eight age-adjusted prevalences (diabetes, obesity, coronary heart disease, COPD, stroke, depression, smoking, poor physical health).
- **HPSA flags are at county level but designations can be partial.** "Whole-county HPSA" means a designated geographic HPSA whose component is a single county; "any area HPSA" includes tract/subdivision and population-group designations. Facility-only designations (correctional, FQHC/RHC) are excluded.
- **Shortage FTE is HPSA-level and repeats on every component row**, so it is counted once per HPSA. Designation populations overlap and are never summed into a headcount.
- **Unadjusted gaps can mislead.** The report shows both: raw gaps are large, but within the same state and size class the designation adds little. Treat it as targeting evidence, not proof that shortages cause disease.
- **The raw HRSA file** has a header with a trailing empty column; `normalize_hpsa.py` writes a cleaned copy and fails loudly if the shape differs.


## Figures

![shortage vs burden](reports/figures/shortage_vs_burden.png)

Regenerate: `python -B _common/charts.py access_gaps` (run from `lenses/`).
