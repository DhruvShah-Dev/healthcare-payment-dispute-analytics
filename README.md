# Healthcare Payment Disputes & Reimbursement Analytics

An independent portfolio study planned to examine published U.S. Federal Independent Dispute Resolution (IDR) data for payer reimbursement, claims operations, financial analytics, and business intelligence teams. The central question is how historical Federal IDR data can inform reimbursement analysis, potential financial exposure, and payment-dispute investigation priorities.

The [canonical project contract](codex.md) defines the business scope, analytical methodology, safeguards, phase gates, and intended deliverables. This README is an orientation only; use `codex.md` for project decisions.

## Current state

Phase 9 now has a five-page [Power BI project](powerbi/HealthcareIDR/HealthcareIDR.pbip) built from accepted, hashed aggregate exports. The [report guide](powerbi/README.md) explains each page and how to refresh it. The [Phase 9 validation record](docs/VALIDATION_REPORT.md) documents Desktop rendering and source reconciliation. Final KPIs, a duration KPI, a financial priority matrix, Phase 10 release validation, and public publication are pending separate owner decisions.

Phases 0–8 are complete for the selected CMS portal snapshot. Official source files remain under ignored `data/raw/`; validated Phase 3 staging remains under ignored `data/interim/`, Phase 4 structural models under ignored `data/processed/`, and Phase 5–8 aggregate exports under ignored `reports/`. Phase 5 documents descriptive volume and line-item mix; Phase 6 documents per-row offer-gap and QPA-relative distributions; Phase 7 documents dispute-parent outcome rates; Phase 8 documents publisher throughput and duration/prioritization feasibility. No final KPIs, additive financial total, or public release have been produced. See [project status](docs/PROJECT_STATUS.md), [Phase 8 findings](docs/OPERATIONS_FINDINGS.md), [validation report](docs/VALIDATION_REPORT.md), and the [decision log](docs/DECISION_LOG.md).

For the next session, start with the [project plan and handover](docs/PROJECT_PLAN.md), [Phase 9 validation record](docs/VALIDATION_REPORT.md), and [KPI feasibility gate](docs/KPI_DEFINITIONS.md). Owner review of the local Phase 9 report is the next gate.

## Planned scope

- Core: 2023 Q1–2025 Q4 CMS Federal IDR quarterly public use files (PUFs) and supplemental tables, subject to source verification.
- Context: separately labeled 2022 launch-period reports and available 2026 aggregate updates.
- Analyses after data and grain validation: observed determination volume, comparable reimbursement measures, offer-selection outcomes, operations, and investigation priorities.

Federal IDR records do not represent all healthcare claims or all payment disputes. Selected offers are not insurer losses, and QPA-relative amounts are not proof of overpayment. No claims, dollar exposure, or causal conclusions will be made without supporting evidence.

## Phase sequence

0. Charter and repository initialization.
1. Official source discovery and acquisition, after explicit download authorization.
2. Feasibility profiling and owner review of supported metrics.
3. Cleaning and standardization.
4. Relational and semantic modeling.
5–8. Exploration, financial and outcome analysis, operations, and prioritization.
9–11. Power BI, independent validation, and approved portfolio publication.

The [source acquisition plan](docs/SOURCE_ACQUISITION_PLAN.md) and [source register](docs/SOURCE_REGISTER.md) document the official inputs and verification. Raw data are local and excluded from Git.
