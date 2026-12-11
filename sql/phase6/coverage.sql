WITH per_period AS (
  SELECT period,
    count(*) FILTER (WHERE line_item_type='Single' AND period NOT IN ('2023 Q1','2023 Q2')) AS primary_rows,
    count(*) FILTER (WHERE line_item_type='Single' AND period NOT IN ('2023 Q1','2023 Q2')
      AND provider_offer>=0 AND payer_offer>=0) AS gap_rows,
    count(*) FILTER (WHERE line_item_type='Single' AND period NOT IN ('2023 Q1','2023 Q2')
      AND prevailing_offer>=0 AND qpa>0) AS ratio_rows
  FROM qpa GROUP BY period
), scopes AS (
  SELECT period,primary_rows,gap_rows,ratio_rows FROM per_period
  UNION ALL
  SELECT 'ALL',sum(primary_rows),sum(gap_rows),sum(ratio_rows) FROM per_period
)
SELECT period, 'offer_gap_abs_usd' AS metric, primary_rows AS denominator_rows,
  gap_rows AS eligible_rows,
  CASE WHEN primary_rows=0 THEN NULL ELSE round(gap_rows::DOUBLE/primary_rows,8) END AS coverage
FROM scopes WHERE primary_rows>0
UNION ALL
SELECT period, 'prevailing_to_qpa_ratio', primary_rows, ratio_rows,
  CASE WHEN primary_rows=0 THEN NULL ELSE round(ratio_rows::DOUBLE/primary_rows,8) END
FROM scopes WHERE primary_rows>0 ORDER BY metric,period
