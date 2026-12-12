# Healthcare Payment Disputes & Reimbursement Analytics

*An independent study of U.S. Federal Independent Dispute Resolution (IDR) data, 2023 Q1–2025 Q4.*

**Data:** [CMS Federal IDR public use files and supplemental reports](https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports) · **Tools:** Python, DuckDB, SQL, Power BI, React

## Situation

Out-of-network payment disputes create uncertainty for healthcare plans and providers. The No Surprises Act's Federal IDR process publishes records of payment determinations and separate reports of dispute activity, but those sources measure different populations. Treating every row as a dispute—or every selected offer as a payment—would produce misleading conclusions.

## Task

Build an evidence-based view of **where disputes occur, how recorded offers compare, and which side's offer is selected**. The analysis needed to be useful to reimbursement and claims teams while keeping counts, denominators, and monetary units defensible.

## Action

- Archived and verified the selected official CMS releases with source manifests and file hashes.
- Modeled publisher period counts, PUF service-detail observations, and identifier-free QPA/offers records separately to prevent invalid joins and double counting.
- Used SQL and DuckDB to calculate descriptive trends, recognized-side determination shares, Single-item offer distributions, and eligible-record coverage. Reconciled outputs before building a [Power BI report](powerbi/README.md) and an [interactive web dashboard](web-dashboard/README.md).

## Result

| Observed result | Defined population |
|---|---|
| **4,702,403** disputes started; **4,482,968** closed; **3,484,207** payment determinations | Sums of CMS-reported quarterly flows across 2023 Q1–2025 Q4; not unique lifetime disputes |
| **85.76%** provider-favoring decisions | PUF dispute-parent period observations with a recognized provider or payer outcome; excludes split and missing/other outcomes |
| **$763.59** pooled row-level median absolute submitted-offer gap | 1,707,963 eligible Single-item QPA/offers rows, 2023 Q3–2025 Q4; not an amount paid or insurer loss |

The PUF contains **3,484,166** dispute-parent period observations, **41 fewer** than the published payment-determination total. That difference remains visible rather than being forced to match. The dashboards show descriptive evidence for investigation; they do not claim savings, causality, or final KPIs. See the [validation record](docs/VALIDATION_REPORT.md) and [findings](docs/EDA_FINDINGS.md) for the underlying queries and limits.

### Figures

![Quarterly Federal IDR starts, closures, and payment determinations in the interactive dashboard](docs/images/idr-activity.png)

*Figure 1. Publisher-reported quarterly activity. Closures may arise from disputes started in earlier periods.*

![Provider share of recognized directional payment determinations by quarter](docs/images/idr-outcomes.png)

*Figure 2. Observed provider share among recognized payer/provider outcomes. The screenshot shows emergency/non-emergency disputes and a 2025 Q4 headline.*

![Single-item absolute submitted-offer gap and eligible-record coverage](docs/images/idr-reimbursement.png)

*Figure 3. Single-item submitted-offer gaps. The headline is 2025 Q4; quarter medians use separate eligible rows and are not additive.*

**Scope:** Federal IDR data do not cover all healthcare claims or all payment disputes. QPA/offers records have no validated identifier linking them to service-detail outcomes or geography, so no service-level financial exposure is estimated. Raw CMS downloads and generated datasets remain outside Git; the [source register](docs/SOURCE_REGISTER.md) and [project documentation](docs/PROJECT_STATUS.md) preserve provenance and open limitations.
