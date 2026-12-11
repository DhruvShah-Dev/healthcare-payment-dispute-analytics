CREATE TEMP VIEW duration_parent_audit AS
WITH grouped AS (
  SELECT period, tab, source_id, category, dispute_number,
    count(*) AS line_count,
    count(duration_business_days) AS numeric_lines,
    count(*) FILTER (WHERE duration_business_days IS NULL AND
      nullif(trim(json_extract_string(raw_values_json, '$."Length of Time to Make Determination"')), '') IS NULL) AS blank_lines,
    count(*) FILTER (WHERE duration_business_days IS NULL AND
      nullif(trim(json_extract_string(raw_values_json, '$."Length of Time to Make Determination"')), '') IS NOT NULL) AS marked_lines,
    count(DISTINCT duration_business_days) AS distinct_numeric_values,
    count(DISTINCT duration_definition) AS distinct_definitions,
    count(*) FILTER (WHERE duration_definition IS NULL OR duration_definition <>
      CASE WHEN period LIKE '2025%' THEN '2025_definition' ELSE '2023_2024_definition' END) AS wrong_definition_lines,
    count(*) FILTER (WHERE duration_business_days < 0) AS negative_lines,
    count(*) FILTER (WHERE duration_business_days <> trunc(duration_business_days)) AS fractional_lines
  FROM detail
  GROUP BY period, tab, source_id, category, dispute_number
)
SELECT g.*, p.dispute_number IS NOT NULL AS parent_found,
  CASE WHEN g.distinct_definitions <> 1 OR g.wrong_definition_lines > 0 THEN 'definition_conflict_or_missing'
       WHEN g.distinct_numeric_values > 1 THEN 'conflicting_numeric'
       WHEN g.numeric_lines = g.line_count AND g.distinct_numeric_values = 1 THEN 'consistent_numeric'
       WHEN g.numeric_lines = 0 AND g.marked_lines = 0 THEN 'all_blank'
       WHEN g.numeric_lines = 0 AND g.blank_lines = 0 THEN 'all_marked'
       ELSE 'mixed_missing_or_marked' END AS duration_status
FROM grouped g
LEFT JOIN parents p USING (period, tab, source_id, dispute_number)
