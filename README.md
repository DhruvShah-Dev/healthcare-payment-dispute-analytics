# Healthcare Cost Analytics

This repository holds a main project on No Surprises Act payment disputes and a set of independent lenses on U.S. healthcare cost, quality and access, each built from official public data. Every lens has its own README, hashed source manifest, SQL models, generated findings and tests. The first lens, [readmissions](lenses/readmissions/README.md), is linked to the main project by a [state-level comparison](docs/STATE_LINK_READMISSIONS_DISPUTES.md).

| View | Question | Start here |
|---|---|---|
| **Payment disputes** (main project, this page) | Who files, which side wins, how far apart are the offers? | [Dashboard](#dashboard) |
| **Hospital readmissions** | Which hospitals, conditions and markets offer the most room to cut 30-day readmissions? | [lenses/readmissions](lenses/readmissions/README.md) |
| **Part D drug spending** | Where does Medicare drug spending concentrate, and how big is the brand-vs-generic price gap? | [lenses/part_d_spending](lenses/part_d_spending/README.md) |
| **Nursing home quality** | Do staffing, ownership and chain affiliation line up with inspection results and fines? | [lenses/nursing_home_quality](lenses/nursing_home_quality/README.md) |
| **Hospital charge variation** | How far do hospital list prices vary for the same care, versus what Medicare pays? | [lenses/hospital_charge_variation](lenses/hospital_charge_variation/README.md) |
| **Industry payments and prescribing** | Do clinicians who receive industry payments prescribe more brand drugs? | [lenses/open_payments_prescribing](lenses/open_payments_prescribing/README.md) |
| **Access gaps** | Where do high disease burden and primary-care shortage designations overlap? | [lenses/access_gaps](lenses/access_gaps/README.md) |
| **Colorectal screening map** (new) | Which counties have the most unscreened adults, and are there enough primary care physicians to reach them? | [Section below](#colorectal-screening-opportunity-map) |
| **FDA adverse event signals** | Which adverse events are disproportionately reported for the top Part D drugs? | [lenses/faers_safety_signals](lenses/faers_safety_signals/README.md) |
| **Medicare Advantage stars** | How are plans rated, who holds the enrollment, and do higher-rated contracts grow faster? | [lenses/medicare_advantage_stars](lenses/medicare_advantage_stars/README.md) |
| **Cross-view link** | Do states with more disputes also have worse readmission performance? | [State link](docs/STATE_LINK_READMISSIONS_DISPUTES.md) |

Lens dependencies, shared download helper and pinned packages: [lenses/requirements.txt](lenses/requirements.txt), [lenses/_common/download.py](lenses/_common/download.py). Raw and processed data are git-ignored; each lens regenerates them from its manifest.

## Payment Disputes & Reimbursement Analytics

> **An independent analysis of 4.7 million reported U.S. out-of-network payment dispute initiations under the No Surprises Act — who files, which side wins, and how far apart the offers are.** Python · DuckDB · SQL · Power BI · interactive HTML dashboard

*Real CMS Federal Independent Dispute Resolution (IDR) data, 2023 Q1 – 2025 Q4. Descriptive evidence for investigation — not savings, causality, or legal advice.*

**Who it's for:** payer reimbursement, claims-operations and financial-analytics teams; providers and revenue-cycle teams; regulatory analysts; anyone evaluating healthcare analytics work.

**Start here:** see the [dashboard](#dashboard) screenshots · read the [findings](docs/EDA_FINDINGS.md) · browse the [Power BI report](powerbi/README.md) · check the [validation record](docs/VALIDATION_REPORT.md)

**Data:** [CMS Federal IDR public use files and supplemental reports](https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports)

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

## Companion view: hospital readmissions

The CMS Hospital Readmissions Reduction Program analysis lives in [lenses/readmissions](lenses/readmissions/README.md) (Streamlit app, Excel workbook, SQL layer, statistical report). The two datasets cannot be joined by hospital, because disputes carry NPIs and readmissions carry CMS Certification Numbers with no crosswalk. They can be compared by state: across 51 states, dispute volume per hospital and mean excess readmission ratio have a Spearman rho of about 0.53. That is an ecological screen, not a causal finding; see [the note](docs/STATE_LINK_READMISSIONS_DISPUTES.md).

![State-level scatter of readmission performance and dispute volume](docs/images/state_link_readmissions_disputes.png)

## Colorectal screening opportunity map

About **43.1 million** adults aged 45-75 are estimated not to be up to date with colorectal screening, or **225 for every office-based adult primary care physician (PCP)**. The top quarter of counties holds 84% of them. This extension of the [access gaps lens](lenses/access_gaps/README.md) ranks all 3,143 U.S. counties by both, with a [Power BI view for a field team](powerbi/ScreeningOpportunity/README.md).

![Power BI map of U.S. counties sized by unscreened adults and colored by need and physician supply](docs/images/screening-map.png)

- **The screening rates are from 2022.** CDC's 2025 PLACES release still uses 2022 survey responses for this measure, and the rates are modelled.
- **Claims do not show who orders tests.** CMS lists each service under whoever performed it: labs billed 100% of stool DNA tests in the 2024 file. CMS data are used here only to locate practices.
- **Large counties lead because they are large.** The per-physician ratio and the screening rate say more about where help is short.

Full results and limits: [screening findings](lenses/access_gaps/reports/screening_opportunity_findings.md).

## Tableau dashboard

**[Open it on Tableau Public](https://public.tableau.com/app/profile/dhruv.shah8688/viz/HealthcareCost_17989161668830/Disputes)**

Three pages: payment disputes, hospital readmissions and colorectal screening. Filter by dispute type, condition or state.

[![Tableau dashboard of No Surprises Act payment disputes: 2.56M started in 2025 and 86.7% of decisions won by providers](docs/images/tableau.png)](https://public.tableau.com/app/profile/dhruv.shah8688/viz/HealthcareCost_17989161668830/Disputes)

## Explore the project

| Deliverable | What it is | Where |
|---|---|---|
| **Interactive dashboard** | Six views with category filter, light/dark themes and a table view for every chart. One self-contained HTML file, built locally from the accepted aggregates (not committed). | [dashboard/](dashboard/README.md) |
| **Power BI report** | Six-page PBIP over the same accepted aggregates (open in Power BI Desktop). | [powerbi/](powerbi/README.md) |
| **Whole-project Power BI report** | 12-page PBIP across payment disputes, readmissions and the lenses. | [powerbi/HealthcareCostQuality](powerbi/HealthcareCostQuality/README.md) |
| **Screening map for a field team** | Three-page PBIP: county map, ranked visit list with ZIP detail, and a read-before-use page. | [powerbi/ScreeningOpportunity](powerbi/ScreeningOpportunity/README.md) |
| **Findings** | Volume and mix, financial distributions, outcomes, operations. | [EDA](docs/EDA_FINDINGS.md) · [Financial](docs/FINANCIAL_FINDINGS.md) · [Outcomes](docs/OUTCOME_FINDINGS.md) · [Operations](docs/OPERATIONS_FINDINGS.md) |
| **Definitions & grain** | KPI contracts, data grain, dictionary, transformation rules. | [KPIs](docs/KPI_DEFINITIONS.md) · [Grain](docs/DATA_GRAIN.md) · [Dictionary](docs/DATA_DICTIONARY.md) |
| **Provenance & QA** | Source register with file hashes, data-quality and validation reports, decision log. | [Sources](docs/SOURCE_REGISTER.md) · [Quality](docs/DATA_QUALITY_REPORT.md) · [Validation](docs/VALIDATION_REPORT.md) · [Decisions](docs/DECISION_LOG.md) |

## How it was built

```text
CMS releases ──► acquire + hash ──► profile ──► stage (Parquet) ──► model (DuckDB/SQL)
                                                                        │
         dashboard · Power BI ◄── accepted aggregates ◄── Phase 5–8 analyses (SQL + validators)
```

| Folder | Contents |
|---|---|
| `src/` | Acquisition, profiling, staging, modelling, phase analyses, validators, dashboard builder |
| `sql/` | Versioned queries for each phase (hashed in the manifests) |
| `data/manifests/` | Source inventory, acquisition log and per-phase manifests with SHA-256 hashes |
| `docs/` | Findings, definitions, quality and validation reports, decision log |
| `dashboard/`, `powerbi/` | The two presentation layers |
| `tests/` | `unittest` safety checks for acquisition, staging, modelling and phases 5–8 |

**Reproduce.** Raw CMS downloads and generated datasets are not in Git. With Python 3.11 and `pip install -r requirements-profile.txt`, follow the runbooks in order — [profiling](docs/PROFILE_RUNBOOK.md), [staging](docs/STAGING_RUNBOOK.md), [modelling](docs/MODEL_RUNBOOK.md) — then the phase commands at the end of each findings document. Run the checks with `python -m unittest discover tests`; build the dashboard with `python -B -m src.build_dashboard`. Each builder refuses to overwrite earlier versioned outputs.

## Limits worth knowing

- Federal IDR data do not cover all healthcare claims or all payment disputes, and counts are sums of quarterly flows, not unique lifetime disputes.
- QPA/offers records have no validated identifier linking them to service-detail outcomes or geography, so **no service-level financial exposure is estimated** and no volume × dollar priority matrix is shown.
- A selected offer is not an amount paid; the QPA is a benchmark, not a fair price. The reported gaps are investigation prompts, not payer loss or overpayment.
- The Federal IDR "length of time" field changed definition in 2025, so durations are not pooled.
- Open items (41-record count gap, cross-quarter corrections, QPA reliability) are tracked in [PROJECT_STATUS](docs/PROJECT_STATUS.md).
- **Procedure codes.** The service codes come from the CMS file. Four are HCPCS Level II (A0430, A0431, A0435, A0436; public domain) and thirteen are CPT codes. The dashboard's code labels are plain-language descriptions written for this project, not official CPT descriptors. CPT® is a registered trademark of the American Medical Association.

This is an independent portfolio study, not work commissioned by CMS or any insurer. Review CMS's [data disclaimer and user agreement](docs/SOURCE_REGISTER.md) before reusing the source data. No software license has been added yet; all rights reserved by the author until one is.

**Keywords:** healthcare analytics · No Surprises Act · Independent Dispute Resolution (IDR) · out-of-network billing · qualifying payment amount (QPA) · reimbursement · payment disputes · CMS public use files · DuckDB · SQL · Power BI · data visualization · KPI definition · data validation · colorectal cancer screening · CDC PLACES · HRSA Area Health Resources Files · primary care access · county health data
