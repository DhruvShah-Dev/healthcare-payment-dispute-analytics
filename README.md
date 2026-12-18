# Healthcare Payment Disputes & Reimbursement Analytics

*An independent study of U.S. Federal Independent Dispute Resolution (IDR) data, 2023 Q1–2025 Q4.*

**Data:** [CMS Federal IDR public use files and supplemental reports](https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports) · **Tools:** Python, DuckDB, SQL, Power BI, HTML/SVG

## Situation

Out-of-network payment disputes create uncertainty for healthcare plans and providers. The No Surprises Act's Federal IDR process publishes records of payment determinations and separate reports of dispute activity, but those sources measure different populations. Treating every row as a dispute—or every selected offer as a payment—would produce misleading conclusions.

## Task

Build an evidence-based view of **where disputes occur, how recorded offers compare, and which side's offer is selected**. The analysis needed to be useful to reimbursement and claims teams while keeping counts, denominators, and monetary units defensible.

## Action

- Archived and verified the selected official CMS releases with source manifests and file hashes.
- Modeled publisher period counts, PUF service-detail observations, and identifier-free QPA/offers records separately to prevent invalid joins and double counting.
- Used SQL and DuckDB to calculate descriptive trends, recognized-side determination shares, Single-item offer distributions, and eligible-record coverage. Reconciled outputs before building a [Power BI report](powerbi/README.md) and a [standalone interactive dashboard](dashboard/README.md) that opens as a single HTML file.

## Result

| Observed result | Defined population |
|---|---|
| **4,702,403** disputes started; **4,482,968** closed; **3,484,207** payment determinations | Sums of CMS-reported quarterly flows across 2023 Q1–2025 Q4; not unique lifetime disputes |
| **85.76%** provider-favoring decisions | PUF dispute-parent period observations with a recognized provider or payer outcome; excludes split and missing/other outcomes |
| **$763.59** pooled row-level median absolute submitted-offer gap | 1,707,963 eligible Single-item QPA/offers rows, 2023 Q3–2025 Q4; not an amount paid or insurer loss |

The PUF contains **3,484,166** dispute-parent period observations, **41 fewer** than the published payment-determination total. That difference remains visible rather than being forced to match. The dashboards show descriptive evidence for investigation; they do not claim savings, causality, or final KPIs. See the [validation record](docs/VALIDATION_REPORT.md) and [findings](docs/EDA_FINDINGS.md) for the underlying queries and limits.

### Dashboard

Six views — Overview, Who wins, Offer gaps, Service mix, Operations, Scope & limits — with a service-category filter, light/dark themes and a table view for every chart. Colour carries meaning only: provider is blue and payer is orange throughout; started/closed/determined use violet/grey/teal; caveats are amber; distribution and composition charts stay neutral. Build it with `python -B -m src.build_dashboard` (see [dashboard/README.md](dashboard/README.md)).

![Overview: quarterly starts, closures and payment determinations, with the determination share of closures](docs/images/dashboard-overview.png)

*Figure 1. Publisher-reported quarterly activity. Closures may arise from disputes started in earlier periods; totals are sums of quarterly flows, not unique disputes.*

![Who wins: provider vs payer share of recognized directional payment determinations by quarter](docs/images/dashboard-outcomes.png)

*Figure 2. Observed provider share among recognized payer/provider outcomes (85.8% pooled). Split and missing outcomes are excluded from the denominator and counted separately.*

![Offer gaps: quarterly distribution of the absolute submitted-offer gap and the selected offer relative to QPA](docs/images/dashboard-offer-gaps.png)

*Figure 3. Single-item submitted-offer gaps and offer-to-QPA ratios, with coverage. Quarterly medians come from separate eligible rows and are not additive; this population cannot be split by service or state.*

**Scope:** Federal IDR data do not cover all healthcare claims or all payment disputes. QPA/offers records have no validated identifier linking them to service-detail outcomes or geography, so no service-level financial exposure is estimated. Raw CMS downloads and generated datasets remain outside Git; the [source register](docs/SOURCE_REGISTER.md) and [project documentation](docs/PROJECT_STATUS.md) preserve provenance and open limitations.
