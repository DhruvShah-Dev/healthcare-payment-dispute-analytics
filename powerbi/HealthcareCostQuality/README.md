# HealthcareCostQuality Power BI report

Open `HealthcareCostQuality.pbip` in Power BI Desktop and select **Refresh now**. If the repository is elsewhere, edit the `DataRoot` parameter (Transform data > Manage parameters) to the repository folder.

![Overview page: headline measures and what each page answers](../../docs/images/power-bi-cost-quality.png)

12 pages: Overview, Dispute activity, Outcomes and offers, Readmissions, Part D spending, Nursing homes, Hospital charges, Industry payments, Access gaps, Safety signals, Medicare Advantage, About the data. Each analysis page has four KPI cards, two chart panels and a source-and-caveat strip on a shared grid.

Data are local CSVs (IDR exports under `reports/`, lens outputs under `lenses/*/data/processed`, which are gitignored). Rebuild a lens with its `scripts/build_analysis.py` before refreshing.

Regenerate this project with `python -B src/build_cost_quality_pbip.py`. It is separate from `HealthcareIDR` and never modifies it.
