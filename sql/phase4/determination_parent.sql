SELECT d.period, d.tab, d.source_id, d.dispute_number,
       count(*)::BIGINT AS line_count,
       count(DISTINCT d.dli_number)::BIGINT AS distinct_dli_count,
       coalesce(max(r.quarter_count), 1)::BIGINT AS published_quarter_count,
       coalesce(max(r.quarter_count), 1) > 1 AS cross_quarter_id_reused
FROM stage_detail d
LEFT JOIN stage_reuse r
  ON r.identifier_type = 'dispute' AND r.identifier = d.dispute_number
GROUP BY d.period, d.tab, d.source_id, d.dispute_number
