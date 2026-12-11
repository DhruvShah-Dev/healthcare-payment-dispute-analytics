SELECT period, category,
  CASE WHEN period LIKE '2025%' THEN '2025_definition' ELSE '2023_2024_definition' END AS expected_definition,
  count(*) AS parent_rows, sum(line_count) AS line_rows,
  sum(numeric_lines) AS numeric_lines, sum(blank_lines) AS blank_lines,
  sum(marked_lines) AS marked_lines,
  count(*) FILTER (WHERE duration_status = 'consistent_numeric') AS consistent_numeric_parents,
  count(*) FILTER (WHERE duration_status = 'all_blank') AS all_blank_parents,
  count(*) FILTER (WHERE duration_status = 'all_marked') AS all_marked_parents,
  count(*) FILTER (WHERE duration_status = 'mixed_missing_or_marked') AS mixed_parents,
  count(*) FILTER (WHERE duration_status = 'conflicting_numeric') AS conflicting_numeric_parents,
  count(*) FILTER (WHERE duration_status = 'definition_conflict_or_missing') AS definition_conflict_parents,
  count(*) FILTER (WHERE NOT parent_found) AS unmatched_parents,
  sum(wrong_definition_lines) AS wrong_definition_lines,
  sum(negative_lines) AS negative_lines, sum(fractional_lines) AS fractional_lines
FROM duration_parent_audit
GROUP BY period, category
ORDER BY period, category
