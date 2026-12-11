SELECT a.period, a.category, count(*)::BIGINT AS parent_rows,
       sum(a.line_count)::BIGINT AS line_rows,
       s.value AS published_determinations,
       count(*) - s.value AS puf_minus_published,
       sum(a.outcome_conflict::INTEGER)::BIGINT AS outcome_conflicts,
       sum(a.default_conflict::INTEGER)::BIGINT AS default_conflicts,
       sum(a.cross_quarter_id_reused::INTEGER)::BIGINT AS reused_id_parents
FROM parent_audit a
JOIN period_summary s ON s.period = a.period AND s.scope = a.category
    AND s.measure = 'Payment Determination Reached'
GROUP BY a.period, a.category, s.value
ORDER BY 1, 2
