WITH scoped AS (
    SELECT period, category, outcome_status, default_status, count(*)::BIGINT AS parent_rows
    FROM parent_audit GROUP BY 1, 2, 3, 4
    UNION ALL
    SELECT 'ALL_PERIODS', category, outcome_status, default_status, count(*)::BIGINT
    FROM parent_audit GROUP BY 2, 3, 4
    UNION ALL
    SELECT 'ALL_PERIODS', 'all_categories', outcome_status, default_status, count(*)::BIGINT
    FROM parent_audit GROUP BY 3, 4
)
SELECT * FROM scoped ORDER BY period, category, outcome_status, default_status
