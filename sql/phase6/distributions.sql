WITH metrics AS (
  SELECT period, 'offer_gap_abs_usd' AS metric,
         CAST(abs(provider_offer - payer_offer) AS DOUBLE) AS value
  FROM qpa WHERE period NOT IN ('2023 Q1','2023 Q2') AND line_item_type = 'Single'
    AND provider_offer >= 0 AND payer_offer >= 0
  UNION ALL
  SELECT period, 'prevailing_to_qpa_ratio',
         CAST(prevailing_offer AS DOUBLE) / CAST(qpa AS DOUBLE)
  FROM qpa WHERE period NOT IN ('2023 Q1','2023 Q2') AND line_item_type = 'Single'
    AND prevailing_offer >= 0 AND qpa > 0
)
SELECT CASE WHEN grouping(period) = 1 THEN 'ALL' ELSE period END AS period,
       metric, count(*) AS eligible_rows,
       min(value) AS minimum, quantile_cont(value, 0.25) AS p25,
       median(value) AS median, quantile_cont(value, 0.75) AS p75,
       quantile_cont(value, 0.90) AS p90, quantile_cont(value, 0.95) AS p95,
       max(value) AS maximum
FROM metrics GROUP BY GROUPING SETS ((period, metric), (metric)) ORDER BY metric, period
