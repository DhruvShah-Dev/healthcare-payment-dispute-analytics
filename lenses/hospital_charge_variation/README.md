# Hospital Charge Variation (Medicare Inpatient)

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/hospital_charge_variation/`.

**Question:** How much do hospital list prices vary for the same inpatient care, how does that compare with what Medicare actually pays, and which kinds of hospitals mark up more?

**Why this source and not price-transparency files.** Hospital standard-charge files are published separately by each hospital in inconsistent formats, and CMS has no central download, so a reproducible national analysis from them is not possible. CMS's *Medicare Inpatient Hospitals by Provider and Service* reports what each hospital charged and what was paid for the same MS-DRG, in one official file. Real price-transparency files remain a possible later extension.

**Data (official CMS):** [Medicare Inpatient Hospitals by Provider and Service](https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals/medicare-inpatient-hospitals-by-provider-and-service) (2023 and 2024) and [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u). URLs, times and hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py
python -B scripts/build_analysis.py   # -> data/processed/*.csv + reports/hospital_charge_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/hospital_charge_findings.md](reports/hospital_charge_findings.md)**: charge-to-payment ratios, spread within the same DRG, 2023-24 growth, ownership/area/star-rating comparisons with an adjusted model, and state view.

## Method notes that matter

- **Case-mix adjustment.** Each hospital's charge index = its discharge-weighted charges / what the national average for the same DRGs would imply (same for payments). 1.00 = national average. *Relative markup* = charge index / payment index.
- **Charges are list prices.** They are not what commercial insurers or patients pay; payments cover Medicare fee-for-service stays only. A high markup is not evidence of overcharging patients.
- **Populations.** Hospitals need at least 5 DRGs and 100 Medicare discharges; coverage of discharges is in the reconciliation table. Suppressed DRGs (10 or fewer discharges) are absent from the source.
- **No hospital rankings.** The report shows distributions and groups, not a list of named hospitals; the hospital-level index is in `data/processed/hosp_index_2024.csv` (local, git-ignored).
- **Associations only.** The ownership model controls area, size and state; unobserved factors (teaching status, trauma level, payer mix) are not in these files.


## Figures

![charge vs payment spread](reports/figures/charge_vs_payment_spread.png)

Regenerate: `python -B _common/charts.py hospital_charge_variation` (run from `lenses/`).
