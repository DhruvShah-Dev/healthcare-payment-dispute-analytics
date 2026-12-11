SELECT period, coalesce(line_item_type, 'UNAVAILABLE') AS line_item_type,
  count(*) AS rows, count(*) FILTER (WHERE monetary_candidate) AS phase3_candidates,
  count(*) FILTER (WHERE provider_offer IS NOT NULL) AS provider_numeric,
  count(*) FILTER (WHERE payer_offer IS NOT NULL) AS payer_numeric,
  count(*) FILTER (WHERE prevailing_offer IS NOT NULL) AS prevailing_numeric,
  count(*) FILTER (WHERE qpa IS NOT NULL) AS qpa_numeric,
  count(*) FILTER (WHERE provider_offer = 0) AS provider_zero,
  count(*) FILTER (WHERE payer_offer = 0) AS payer_zero,
  count(*) FILTER (WHERE prevailing_offer = 0) AS prevailing_zero,
  count(*) FILTER (WHERE provider_offer < 0) AS provider_negative,
  count(*) FILTER (WHERE payer_offer < 0) AS payer_negative,
  count(*) FILTER (WHERE prevailing_offer < 0) AS prevailing_negative,
  count(*) FILTER (WHERE qpa <= 0) AS qpa_nonpositive,
  count(*) FILTER (WHERE qpa > 0 AND qpa < 1) AS qpa_positive_under_one,
  count(*) FILTER (WHERE qpa > 1000000) AS qpa_above_million,
  count(*) FILTER (WHERE prevailing_offer IS NOT NULL AND provider_offer IS NOT NULL
    AND payer_offer IS NOT NULL AND abs(prevailing_offer-provider_offer) > 0.01
    AND abs(prevailing_offer-payer_offer) > 0.01) AS prevailing_matches_neither_offer,
  count(*) FILTER (WHERE line_item_type = 'Single' AND period NOT IN ('2023 Q1','2023 Q2')
    AND prevailing_offer >= 0 AND qpa > 0 AND (qpa < 1 OR qpa > 1000000)) AS ratio_qpa_extreme_rows
FROM qpa GROUP BY ALL ORDER BY period, line_item_type
