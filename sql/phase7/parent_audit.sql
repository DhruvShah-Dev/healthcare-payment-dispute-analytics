CREATE TEMP TABLE parent_audit AS
WITH line_groups AS (
    SELECT period, tab, source_id, dispute_number,
           count(*)::BIGINT AS line_count,
           count(DISTINCT coalesce(outcome, '<NULL>')) AS outcome_values,
           min(outcome) AS outcome_value,
           count(DISTINCT coalesce(json_extract_string(raw_values_json, '$."Default Decision"'), '<NULL>')) AS default_values,
           min(json_extract_string(raw_values_json, '$."Default Decision"')) AS default_value
    FROM detail
    GROUP BY 1, 2, 3, 4
)
SELECT g.period, m.category, g.tab, g.source_id, g.dispute_number,
       g.line_count, p.cross_quarter_id_reused,
       CASE WHEN g.outcome_values > 1 THEN 'inconsistent'
            WHEN g.outcome_value = 'In Favor of Provider/Facility/AA Provider' THEN 'provider'
            WHEN g.outcome_value = 'In Favor of Plan/Issuer' THEN 'payer'
            WHEN g.outcome_value = 'Split Decision' THEN 'split'
            ELSE 'missing_or_other' END AS outcome_status,
       CASE WHEN g.default_values > 1 THEN 'unknown_or_inconsistent'
            WHEN g.default_value = 'Yes' THEN 'yes'
            WHEN g.default_value = 'No' THEN 'no'
            ELSE 'unknown_or_inconsistent' END AS default_status,
       g.outcome_values > 1 AS outcome_conflict,
       g.default_values > 1 AS default_conflict
FROM line_groups g
JOIN parents p USING (period, tab, source_id, dispute_number)
JOIN category_map m USING (period, tab, source_id)
