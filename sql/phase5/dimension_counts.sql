WITH dimension_values AS (
    SELECT period, category, 'service_code' AS dimension, service_code AS value FROM detail
    UNION ALL
    SELECT period, category, 'location_of_service', location_of_service FROM detail
    UNION ALL
    SELECT period, category, 'line_item_type', line_item_type FROM detail
)
SELECT period, category, dimension, value, count(*)::BIGINT AS line_rows
FROM dimension_values
GROUP BY 1, 2, 3, 4
ORDER BY period, category, dimension, value NULLS FIRST
