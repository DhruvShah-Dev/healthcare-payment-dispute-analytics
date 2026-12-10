WITH lines AS (
    SELECT period, category, count(*)::BIGINT AS line_rows
    FROM detail GROUP BY 1, 2
), parent_counts AS (
    SELECT period, category, count(*)::BIGINT AS parent_rows
    FROM parents GROUP BY 1, 2
)
SELECT l.period, l.category, l.line_rows, p.parent_rows,
       s.value AS published_determinations,
       p.parent_rows - s.value AS puf_minus_published
FROM lines l
JOIN parent_counts p USING (period, category)
JOIN period_summary s ON s.period = l.period
    AND s.measure = 'Payment Determination Reached'
    AND s.scope = l.category
ORDER BY l.period, l.category
