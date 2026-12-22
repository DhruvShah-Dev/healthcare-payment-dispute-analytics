# Industry Payments and Prescribing (Open Payments x Medicare Part D)

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/open_payments_prescribing/`. Needs the sibling [part_d_spending](../part_d_spending/README.md) raw files (fetched automatically by `acquire.py`).

**Question:** Do clinicians who receive industry payments prescribe more brand-name drugs than comparable colleagues who do not?

**Data (official CMS):** [Open Payments 2024 General Payment Data](https://openpaymentsdata.cms.gov/dataset/e6b17c6a-2534-4207-a4a1-6746a14911ff) (physician and non-physician-practitioner recipients, 18 selected columns, pulled through the official datastore API; the exact query is stored in the manifest) and the Part D prescriber file from the sibling lens. Hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json).

## Run

```powershell
python -B scripts/acquire.py          # ~4.7 GB of Open Payments CSV (+ Part D files if missing)
python -B scripts/build_analysis.py   # about 2 minutes -> data/processed/*.csv + reports/open_payments_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/open_payments_findings.md](reports/open_payments_findings.md)**: payments by type and concentration, brand prescribing by payment tier (unadjusted, within-specialty, and adjusted), and reconciliation.

## Method notes that matter

- **Both recipient files are needed.** Open Payments reports nurse practitioners and PAs separately from physicians. A first pass loaded physicians only and made NPs look unpaid; the lens now loads both and a test guards against the regression.
- **Excluded from the model:** pharmacists and naturopaths (not covered recipients, so "no payment" would be a coverage artifact), disputed and NPI-less payment records, prescribers under 100 claims or with suppressed brand/generic cells.
- **Brand share uses CMS's official prescriber split**, not a name heuristic.
- **Association, not influence.** The adjusted model controls specialty, state and volume; companies likely target physicians who already prescribe more brand drugs. Findings are not allegations about any clinician and no individual is named.
- **Not included:** research and ownership payments, and a drug-level link between payments for a product and prescribing of that product. Open Payments lists up to five products per record and only the first was captured here, so brand-level payment totals would be understated and were removed rather than published.


## Figures

![payments vs brand share](reports/figures/payments_vs_brand_share.png)

Regenerate: `python -B _common/charts.py open_payments_prescribing` (run from `lenses/`).
