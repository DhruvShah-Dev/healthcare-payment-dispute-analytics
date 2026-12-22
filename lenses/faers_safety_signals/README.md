# FDA Adverse Event Signals for the Top Part D Drugs

> Part of [Healthcare Cost Analytics](../../README.md). Run commands from `lenses/faers_safety_signals/`. Needs the sibling [part_d_spending](../part_d_spending/README.md) drug file (fetched automatically).

**Question:** For the drugs Medicare Part D spends the most on, which adverse-event reports are disproportionately reported, and do the results recover known effects?

**Data (official FDA):** [FAERS quarterly ASCII files, 2024 Q1-Q4](https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html). URLs, times and SHA-256 hashes: [data/manifests/source_manifest.json](data/manifests/source_manifest.json). Study drugs come from the Part D lens ([data/manifests/drug_list.json](data/manifests/drug_list.json)).

## Run

```powershell
python -B scripts/acquire.py        # four zips, ~270 MB
python -B scripts/extract.py        # DEMO, DRUG, REAC, OUTC and the withdrawn-case lists -> data/interim/
python -B scripts/build_analysis.py # about 15 seconds -> data/processed/*.csv + reports/faers_findings.md
python -B -m pytest tests -q
```

## Results

Generated into **[reports/faers_findings.md](reports/faers_findings.md)**: per-drug case counts and outcomes, signal counts, strongest clinical signals, and a reconciliation of the case de-duplication.

## Method notes that matter

- **Case de-duplication.** FAERS stores every version of a case. Only the latest version per case ID is kept (ties broken by FDA receipt date, then primary ID) and FDA's withdrawn case IDs are removed.
- **Primary-suspect only.** A case counts for a drug only if that drug has role `PS`. An earlier version of this lens used the openFDA API, which cannot filter by role, and produced clearly spurious signals (the same unrelated terms for several different drugs); it was replaced.
- **Screening rule.** Evans criteria: at least 3 cases, PRR of 2 or more and chi-square of 4 or more, over all other 2024 cases; ROR with 95% interval shown. All reaction terms are tested.
- **Not counted as clinical signals:** product-use, administration-error and device-problem terms; terms flagged for 6 or more of the 20 unrelated drugs (reporting clusters).
- **Confounding by indication** remains: some top terms are the disease being treated. Others reflect reporting stimulated by news or litigation.
- **Not incidence.** FAERS is voluntary, unverified and includes foreign cases (US share is reported); counts cannot be turned into risk or compared to Part D volume.


## Figures

![top signals by drug](reports/figures/top_signals_by_drug.png)

Regenerate: `python -B _common/charts.py faers_safety_signals` (run from `lenses/`).
