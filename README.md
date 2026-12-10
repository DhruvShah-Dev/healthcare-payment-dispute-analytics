# Healthcare Payment Disputes & Reimbursement Analytics

An independent portfolio study planned to examine published U.S. Federal Independent Dispute Resolution (IDR) data for payer reimbursement, claims operations, financial analytics, and business intelligence teams. The central question is how historical Federal IDR data can inform reimbursement analysis, potential financial exposure, and payment-dispute investigation priorities.

The [canonical project contract](codex.md) defines the business scope, analytical methodology, safeguards, phase gates, and intended deliverables. This README is an orientation only; use `codex.md` for project decisions.

## Current state

Phases 0–4 are complete for the selected CMS portal snapshot. Official source files remain under ignored `data/raw/`; validated Phase 3 staging remains under ignored `data/interim/`, and Phase 4 structural models remain under ignored `data/processed/`. Source schemas, grain, quality, KPI feasibility, transformation rules, and gate evidence are documented. No final KPIs, dashboard, or business findings have been produced. See [project status](docs/PROJECT_STATUS.md), [model contract](docs/MODEL_CONTRACT.md), [validation report](docs/VALIDATION_REPORT.md), and the [decision log](docs/DECISION_LOG.md).

For the next session, start with the [project plan and handover](docs/PROJECT_PLAN.md), [grain audit](docs/DATA_GRAIN.md), [KPI feasibility gate](docs/KPI_DEFINITIONS.md), [model runbook](docs/MODEL_RUNBOOK.md), and [validation report](docs/VALIDATION_REPORT.md). Phase 5 requires owner review and a separate request.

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
