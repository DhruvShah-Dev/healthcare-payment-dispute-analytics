# Phase 4 model contract (v2)

**Authority:** D-0010 in `DECISION_LOG.md`. **Input:** accepted `data/manifests/staging_2026-12-09_v2.json`. **Engine:** local DuckDB. **Outputs:** versioned Parquet under ignored `data/processed/`, indexed by the Phase 4 model manifest. These are structural models, not final KPI marts.

| Model | Grain and key | Population and allowed use |
|---|---|---|
| `determination_line` | One staged service-detail DLI; `(period, tab, dispute_number, dli_number)` | Exact staged service-detail columns, including original source values, missingness states, source-row lineage, and duration-definition label. Distinct DLIs are not distinct disputes. |
| `determination_parent` | One `(period, tab, dispute_number)` | Structural parent with DLI counts and cross-quarter ID-reuse flag. The quarter and tab remain in the key because identifiers can recur and the two service categories are separate populations. It contains no chosen line-level outcome, amount, service, or party attribute. |
| `qpa_offers` | One staged QPA/offers source row; `source_row_id` for lineage only | Exact staged QPA/offers columns. No public dispute/DLI business key exists; neither row order nor equal counts authorize a link to service detail. The monetary candidate flag is a syntax screen, not comparable or additive dollars. |
| `period_summary` | One `(period, measure, scope)` | The three publisher-defined measures from each quarter, expanded to emergency/non-emergency, air-ambulance, and total scopes. `total` overlaps the two category scopes; sum either the categories or the total, never both. Source ID, tab, and row number retain provenance. |

The period is the publisher's reporting quarter, not an initiation cohort. All published cross-quarter records remain present. Reuse flags do not classify corrections or authorize deduplication. The business-day duration field keeps separate pre-2025 and 2025 definitions. No final outcome-rate denominator, monetary eligibility cohort, additive financial total, calendar-day duration, or business recommendation is defined here.

**Known reconciliation limit:** The service-detail dispute-parent count summed within quarters is 41 below Supplemental Table 5 payment determinations across the 2023 Q1–2025 Q4 window. The difference remains visible and unexplained at the individual-record level; no source record is added or altered to force equality. See `DATA_GRAIN.md` and `DATA_QUALITY_REPORT.md`.
