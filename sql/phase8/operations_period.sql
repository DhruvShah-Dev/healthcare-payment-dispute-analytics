WITH pivoted AS (
  SELECT period, scope,
    max(value) FILTER (WHERE measure = 'Total Federal IDR disputes initiated') AS initiations,
    max(value) FILTER (WHERE measure = 'Total Closed Disputes') AS closures,
    max(value) FILTER (WHERE measure = 'Payment Determination Reached') AS payment_determinations,
    max(source_id) FILTER (WHERE measure = 'Total Federal IDR disputes initiated') AS initiation_source_id,
    max(source_id) FILTER (WHERE measure = 'Total Closed Disputes') AS closure_source_id,
    max(source_id) FILTER (WHERE measure = 'Payment Determination Reached') AS determination_source_id,
    max(source_row_number) FILTER (WHERE measure = 'Total Federal IDR disputes initiated') AS initiation_source_row,
    max(source_row_number) FILTER (WHERE measure = 'Total Closed Disputes') AS closure_source_row,
    max(source_row_number) FILTER (WHERE measure = 'Payment Determination Reached') AS determination_source_row
  FROM period_summary
  GROUP BY period, scope
)
SELECT *,
  CASE WHEN initiations > 0 AND closures IS NOT NULL
       THEN closures::DOUBLE / initiations ELSE NULL END AS closure_to_initiation_throughput
FROM pivoted
ORDER BY period, scope
