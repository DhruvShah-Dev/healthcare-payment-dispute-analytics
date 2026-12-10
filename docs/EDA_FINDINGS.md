# Phase 5 descriptive findings: volume and mix

**Status:** Owner-approved Phase 5 exploration under D-0013; descriptive observations for the selected CMS portal-linked 2023 Q1–2025 Q4 snapshot. These are not final KPIs or causal findings.
**Input:** accepted `data/manifests/model_phase4_2026-12-09_v3.json`.
**Accepted output:** `data/manifests/eda_phase5_2026-12-10_v2.json`; aggregate CSVs in ignored `reports/phase5_2026-12-10_v2/`. The earlier v1 export is retained locally as a preliminary artifact; v2 adds output hashes and unambiguous bucket kinds.

## Questions and populations

1. How do publisher-reported initiations, closures, and payment determinations vary by reporting quarter? The source is `period_summary`, one publisher measure/scope per quarter. The `total` scope overlaps the two service-category scopes and is never added to them.
2. How many PUF service-detail lines and quarter/category dispute parents are observed, and how do parent counts compare with published determinations? The parent key is `(period, tab, dispute_number)`; repeated IDs across quarters remain separate observations.
3. Which recorded service codes, service locations, and line-item types account for observed PUF lines? The denominator is **all lines in the same quarter and service category**, including lines with missing or marked values. The ten most frequent recorded codes and locations are selected separately within each category over the full 12-quarter window. Other recorded values and missing/marked values are separate buckets. Line-item type displays every recorded category.

The queries are `sql/phase5/publisher_period.sql`, `population.sql`, and `dimension_counts.sql`. The builder `src/eda_phase5.py` maps changing release tab names to category using the accepted staging manifest; `src/validate_eda.py` checks the exports against the Phase 2 profile and Phase 4 model. The manifest records SQL, model-manifest, and output hashes. Reproduce from the repository root:

```powershell
python -u -B -m src.eda_phase5 --model-manifest data/manifests/model_phase4_2026-12-09_v3.json --output-root reports/phase5_NEW_VERSION --manifest data/manifests/eda_phase5_NEW_VERSION.json
python -B -m src.validate_eda --manifest data/manifests/eda_phase5_NEW_VERSION.json
```

Use fresh versioned paths; the builder refuses to overwrite an existing output root or manifest.

## Observed results

| Publisher-defined measure, 12 quarters | Total | 2023 Q1 | 2025 Q4 |
|---|---:|---:|---:|
| Federal IDR disputes initiated | 4,702,403 | 136,111 | 719,118 |
| Total closed disputes | 4,482,968 | 52,297 | 692,048 |
| Payment determinations reached | 3,484,207 | 26,741 | 542,138 |

The published quarterly payment-determination count is highest in 2025 Q2 at 616,020, followed by 602,901 in Q3 and 542,138 in Q4. These are reporting-period counts, not an initiation-cohort resolution series. Source: `publisher_period.csv`, `scope=total`; each measure is summed across its 12 nonoverlapping reporting quarters. The sums have not been certified as unique lifetime dispute counts.

The PUF contains **8,338,286 service-detail lines**: 8,233,903 emergency/non-emergency and 104,383 air-ambulance lines. It contains **3,484,166 quarter/category dispute parents**, 41 fewer than published payment determinations. The category/quarter differences are retained in `population.csv`. These parent observations cannot be treated as unique lifetime disputes because CMS may republish corrections in later quarters.

| Observed PUF line mix, full window | Emergency/non-emergency | Air ambulance |
|---|---:|---:|
| Most frequent service code | `99284`: 1,467,187 (17.82% of lines) | `A0431`: 44,574 (42.70% of lines) |
| Most frequent service location | `TX`: 3,464,747 (42.08%) | `TX`: 17,568 (16.83%) |
| Most frequent line-item type | Batched: 5,425,234 (65.89%) | Single: 73,213 (70.14%) |
| Missing or marked service location | 85,974 (1.04%) | 51 (0.05%) |

These values are sums of quarter-level rows in `dimension_counts.csv`, with denominators from `population.csv`. They describe **line-item composition**, not dispute composition, state-level rates, claim exposure, or market share. Service codes are reported as published; no cross-code-system grouping was imposed. The leading code and line-item type differ by category, while Texas has a different observed line share in each category. A pooled ranking would conceal those mix differences.

## Interpretation and limits

- **Supported descriptive observations:** published period volumes change substantially across the window; the two service categories have different recorded line-item mixes. The export includes every recorded type and the top ten codes/locations plus other and missing buckets for each category and quarter.
- **Null or contrary findings:** no directional statistical hypothesis was tested in this phase, so none is asserted. A pattern in these published observations is not evidence of its cause.
- **Coverage and comparability:** service location is missing or marked on 85,974 emergency/non-emergency lines and 51 air-ambulance lines. The PUF quarter reflects closed payment determinations, while publisher initiation and closure measures have their own period definitions. Repeated cross-quarter identifiers, the unexplained 41-record gap, and historical revision completeness remain unresolved.
- **Excluded work:** QPA/offers exploration, outcome rates, duration, financial totals, final KPI denominators, statistical modeling, prioritization, and Power BI remain for separately authorized phases. No QPA-to-detail join was made.

The Phase 5 validation commands, results, and gate verdict are in `VALIDATION_REPORT.md`.
