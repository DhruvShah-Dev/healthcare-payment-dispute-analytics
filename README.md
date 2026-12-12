# Healthcare Payment Disputes & Reimbursement Analytics

**Federal Independent Dispute Resolution (IDR) analysis using official CMS public data.** This independent project studies reported dispute activity, observed service mix, payment determinations, and comparable reimbursement offers under the No Surprises Act. It is designed for payer reimbursement, claims operations, and healthcare business intelligence audiences.

**Focus:** Federal IDR · No Surprises Act · healthcare payment disputes · reimbursement analytics · CMS public use files · DuckDB · Python · SQL · Power BI · interactive dashboards

> **Project status:** Descriptive analysis and local dashboards are available for owner review. Final KPI definitions, independent release validation, and public publication are separate pending decisions. The dashboards are not live CMS feeds.

## What the project answers

- How have CMS-reported Federal IDR starts, closures, and payment determinations changed by quarter?
- Which published service codes and categories account for observed PUF service lines?
- How often do recorded determinations favor the provider or payer among decisions with a recognized side?
- What are the distributions and coverage of comparable Single-item offer gaps and selected-offer-to-QPA ratios?
- Which operational or financial questions cannot yet be answered defensibly from the published fields?

The analysis covers the selected **2023 Q1–2025 Q4** CMS portal snapshot. Publisher summary counts, PUF service-detail records, and the independent QPA/offers file are kept as separate populations. The [CMS Federal IDR reports portal](https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports) provides the public use files, supplemental tables, dictionary, and disclaimer; the exact selected files and retrieval evidence are in the [source register](docs/SOURCE_REGISTER.md).

## Verified scope at a glance

| Population | Selected-snapshot accounting | Interpretation |
|---|---:|---|
| Publisher-reported starts, 12 quarters | 4,702,403 | Sum of quarterly reported flows, not unique lifetime disputes |
| Publisher-reported closures, 12 quarters | 4,482,968 | Closures can come from earlier initiation periods |
| Publisher-reported payment determinations | 3,484,207 | Publisher-defined total |
| PUF dispute-parent period observations | 3,484,166 | 41 fewer than the publisher total; the difference remains unresolved |
| PUF service-detail lines | 8,338,286 | Item/service lines, not dispute counts |

These counts come from the accepted [Phase 5](docs/EDA_FINDINGS.md), [Phase 7](docs/OUTCOME_FINDINGS.md), and [Phase 8](docs/OPERATIONS_FINDINGS.md) analyses. They describe the selected reporting snapshot, not all healthcare claims or all out-of-network disputes. The [validation record](docs/VALIDATION_REPORT.md) documents the executed reconciliations.

## Explore the dashboards

| Interface | What it contains | Local entry point |
|---|---|---|
| Interactive web dashboard | Four views for activity, service mix, outcomes, and reimbursement distributions; quarter, category, scope, and measure controls | [Web dashboard guide](web-dashboard/README.md) |
| Power BI Desktop report | Five pages with publisher trends, service mix, reimbursement distributions, determination outcomes, and operational activity | [Power BI guide](powerbi/README.md) · [PBIP project](powerbi/HealthcareIDR/HealthcareIDR.pbip) |

Both use accepted Phase 5–8 aggregate exports. They present **descriptive measures**, not approved final KPIs. Generated data and compiled web assets stay local, so a fresh clone needs the documented CMS acquisition and build steps before either dashboard can refresh. Neither interface is publicly hosted by this repository.

## Analytical design

1. **Acquire and verify:** archive official CMS bytes immutably; record source URLs, retrieval times, sizes, and SHA-256 hashes.
2. **Profile and standardize:** document field availability, suppression markers, release changes, grain, and parsing rules.
3. **Model without fan-out:** retain publisher period summaries, service-detail parent/line observations, and identifier-free QPA/offers records in separate structures.
4. **Analyze with explicit denominators:** report observed counts, distributions, eligible-row coverage, and recognized-side outcome shares.
5. **Validate and present:** reconcile accepted outputs to source manifests and test dashboard labels, filters, and population boundaries.

The implemented local stack is **Python 3.11, DuckDB, Parquet, SQL, and Power BI Desktop**; the browser dashboard uses the Data app React runtime. PostgreSQL, dbt, statistical modeling, and a financial priority matrix remain proposals rather than implemented dependencies. The [grain contract](docs/DATA_GRAIN.md), [model contract](docs/MODEL_CONTRACT.md), [data dictionary](docs/DATA_DICTIONARY.md), and [KPI feasibility record](docs/KPI_DEFINITIONS.md) explain the distinctions behind each measure.

## Reproduce the work

1. Use Python 3.11 and install the pinned packages in [`requirements-profile.txt`](requirements-profile.txt).
2. Follow the [source acquisition plan](docs/SOURCE_ACQUISITION_PLAN.md) and [source register](docs/SOURCE_REGISTER.md) to retrieve the selected official files. Raw files belong under ignored `data/raw/` and must retain their original bytes.
3. Run the phase-specific commands in the [profiling](docs/PROFILE_RUNBOOK.md), [staging](docs/STAGING_RUNBOOK.md), and [model](docs/MODEL_RUNBOOK.md) runbooks. Use new versioned output paths; the builders protect accepted outputs from overwrite.
4. Recreate or validate the descriptive exports with the commands in the [Phase 5](docs/EDA_FINDINGS.md), [Phase 6](docs/FINANCIAL_FINDINGS.md), [Phase 7](docs/OUTCOME_FINDINGS.md), and [Phase 8](docs/OPERATIONS_FINDINGS.md) findings files.
5. Open the [Power BI](powerbi/README.md) or [web dashboard](web-dashboard/README.md) guide for local refresh and build details.

Fixture and regression checks can be run from the repository root with:

```powershell
python -B -m unittest discover -s tests -q
```

The repository does not contain the large raw downloads, staged Parquet, processed models, generated report CSVs, or compiled dashboard. Their local paths are excluded by [`.gitignore`](.gitignore); accepted metadata manifests remain versioned under `data/manifests/`.

## Repository map

| Path | Purpose |
|---|---|
| [`src/`](src/) and [`sql/`](sql/) | Reproducible acquisition, profiling, modeling, analysis, and validation logic |
| [`tests/`](tests/) | Focused fixture and regression tests |
| [`data/manifests/`](data/manifests/) | Versioned source, transformation, and accepted-output provenance |
| [`docs/`](docs/) | Source definitions, methods, quality checks, findings, decisions, and status |
| [`powerbi/`](powerbi/) | Local Power BI project and usage guide |
| [`web-dashboard/`](web-dashboard/) | Interactive web dashboard source and local build guide |
| `data/raw/`, `data/interim/`, `data/processed/`, `reports/` | Ignored local source and generated data |

## Interpretation and current limits

Federal IDR is a specific administrative process, not a sample of all insurance claims. A selected offer is not an insurer loss; the qualifying payment amount (QPA) is a regulatory benchmark, not proof of an appropriate payment. Single, batched, and bundled monetary records cannot be pooled without verified comparability. The public QPA/offers rows have no validated identifier linking them to service-detail outcomes or geography, so this project does **not** calculate service-level financial exposure or a priority ranking.

Historical source revisions, cross-quarter correction identity, QPA reliability, full 2025 CSV/XLSX cell equivalence, and the 41-record publisher/PUF difference remain open. The published duration field changes its starting event in 2025; no pooled duration KPI is presented. See [data quality](docs/DATA_QUALITY_REPORT.md), [operations findings](docs/OPERATIONS_FINDINGS.md), and [project status](docs/PROJECT_STATUS.md) for the current evidence and gates.

## Project governance

This is an independent portfolio study, not a CMS or insurer product. The [canonical analytical contract](codex.md) sets scope and guardrails; the [decision log](docs/DECISION_LOG.md) records owner approvals. Revisions to final KPI definitions, source inclusion, statistical methods, and public release require separate review.

**Suggested GitHub topics:** `healthcare-analytics`, `federal-idr`, `no-surprises-act`, `payment-disputes`, `reimbursement-analytics`, `cms-open-data`, `duckdb`, `power-bi`, `data-visualization`.
