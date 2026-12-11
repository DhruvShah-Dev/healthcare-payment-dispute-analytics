WITH eligible AS (
  SELECT period, CAST(prevailing_offer AS DOUBLE) / CAST(qpa AS DOUBLE) AS value,
    CASE WHEN qpa < 1 THEN 'qpa_under_one'
         WHEN qpa > 1000000 THEN 'qpa_above_million'
         ELSE 'qpa_1_to_1m' END AS qpa_band
  FROM qpa WHERE period NOT IN ('2023 Q1','2023 Q2') AND line_item_type = 'Single'
    AND prevailing_offer >= 0 AND qpa > 0
)
SELECT CASE WHEN grouping(period) = 1 THEN 'ALL' ELSE period END AS period,
  qpa_band, count(*) AS eligible_rows, median(value) AS median,
  quantile_cont(value, 0.90) AS p90, quantile_cont(value, 0.95) AS p95
FROM eligible GROUP BY GROUPING SETS ((period,qpa_band),(qpa_band))
ORDER BY period,qpa_band
