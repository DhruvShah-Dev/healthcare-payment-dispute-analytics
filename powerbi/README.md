# Local Power BI report

Open [HealthcareIDR.pbip](HealthcareIDR/HealthcareIDR.pbip) in Power BI Desktop. On the first open, select **Refresh now** and **Apply changes**. The report reads accepted aggregate CSVs from this repository; it does not contain the raw CMS files. If the repository moves, edit the `DataRoot` parameter in `HealthcareIDR.SemanticModel/definition/expressions.tmdl` to the new local root, then refresh.

![Publisher overview page: disputes started and closed, and payment decisions, by quarter](../docs/images/power-bi-disputes.png)

| Page | What it shows |
|---|---|
| Publisher overview | Published quarterly starts, closures, and payment decisions. |
| Observed service mix | Counts of service lines, with other and missing code buckets retained. |
| Reimbursement distributions | Quarter medians for eligible Single-item offer records and their coverage. |
| Determination outcomes | Provider share among clear payer/provider decisions; defaults remain included. |
| Operational performance | Same-quarter closed/start ratio and timing-field quality checks. |
| About the data | Sources, the three separate populations, how to read the numbers, and what the report does not show. |

The cards are descriptive headline measures, not approved final KPIs. Publisher, service-detail, and independent QPA/offer populations remain separate. The published timing field changed basis in 2025, so the report does not calculate a pooled duration metric. There is no service/geography financial ranking.

To verify the local project, run `python -B -m src.validate_phase9_pbip` and `python -B -m src.validate_phase10_report` from the repository root. The second is a separate audit of source totals, page contents, alt text and reading order. The accepted build manifest is `data/manifests/powerbi_phase9_2026-12-24_v22.json`; the build command is `python src/build_phase9_pbip.py --manifest <new-manifest-path>`. The builder requires the PBIP shell and the accepted aggregate exports and refuses to overwrite an existing manifest.

`HealthcareCostQuality/` is a 12-page report covering the whole project: payment disputes, readmissions and the lenses. See its [README](HealthcareCostQuality/README.md). Verify it with `python -B -m src.validate_cost_quality`.

`ScreeningOpportunity/` is a separate three-page report for the colorectal screening opportunity map. See its [README](ScreeningOpportunity/README.md).

![Screening opportunity map](../docs/images/screening-map.png)
