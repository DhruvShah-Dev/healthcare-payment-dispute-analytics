WITH classified AS (
  SELECT period, coalesce(line_item_type, 'UNAVAILABLE') AS line_item_type,
    monetary_candidate,
    CASE WHEN period IN ('2023 Q1','2023 Q2') THEN 'type_unavailable'
         WHEN line_item_type <> 'Single' OR line_item_type IS NULL THEN 'other_type'
         WHEN provider_offer IS NULL OR payer_offer IS NULL THEN 'missing_or_marked_offer'
         WHEN provider_offer < 0 OR payer_offer < 0 THEN 'negative_offer'
         ELSE 'eligible' END AS gap_status,
    CASE WHEN period IN ('2023 Q1','2023 Q2') THEN 'type_unavailable'
         WHEN line_item_type <> 'Single' OR line_item_type IS NULL THEN 'other_type'
         WHEN prevailing_offer IS NULL OR qpa IS NULL THEN 'missing_or_marked_amount'
         WHEN prevailing_offer < 0 THEN 'negative_prevailing'
         WHEN qpa <= 0 THEN 'nonpositive_qpa'
         ELSE 'eligible' END AS ratio_status
  FROM qpa
), statuses AS (
  SELECT period, line_item_type, 'offer_gap_abs_usd' AS metric, gap_status AS status, monetary_candidate FROM classified
  UNION ALL
  SELECT period, line_item_type, 'prevailing_to_qpa_ratio', ratio_status, monetary_candidate FROM classified
)
SELECT period, line_item_type, metric, status, count(*) AS rows,
       count(*) FILTER (WHERE monetary_candidate) AS phase3_candidates
FROM statuses GROUP BY ALL ORDER BY period, line_item_type, metric, status
