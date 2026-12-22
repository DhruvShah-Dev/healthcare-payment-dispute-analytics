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

## Method notes that matter

- **PLACES values are model-based estimates**, not direct counts. Burden index = mean z-score of eight age-adjusted prevalences (diabetes, obesity, coronary heart disease, COPD, stroke, depression, smoking, poor physical health).
- **HPSA flags are at county level but designations can be partial.** "Whole-county HPSA" means a designated geographic HPSA whose component is a single county; "any area HPSA" includes tract/subdivision and population-group designations. Facility-only designations (correctional, FQHC/RHC) are excluded.
- **Shortage FTE is HPSA-level and repeats on every component row**, so it is counted once per HPSA. Designation populations overlap and are never summed into a headcount.
- **Unadjusted gaps can mislead.** The report shows both: raw gaps are large, but within the same state and size class the designation adds little. Treat it as targeting evidence, not proof that shortages cause disease.
- **The raw HRSA file** has a header with a trailing empty column; `normalize_hpsa.py` writes a cleaned copy and fails loudly if the shape differs.


## Figures

![shortage vs burden](reports/figures/shortage_vs_burden.png)

Regenerate: `python -B _common/charts.py access_gaps` (run from `lenses/`).
