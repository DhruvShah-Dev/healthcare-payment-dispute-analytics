WITH labels AS (
    SELECT period, category, 'outcome' AS field, coalesce(outcome, '<NULL>') AS raw_value FROM detail
    UNION ALL
    SELECT period, category, 'offer_selected', coalesce(offer_selected, '<NULL>') FROM detail
    UNION ALL
    SELECT period, category, 'default_decision',
           coalesce(json_extract_string(raw_values_json, '$."Default Decision"'), '<NULL>') FROM detail
)
SELECT period, category, field, raw_value, count(*)::BIGINT AS line_rows
FROM labels GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4
