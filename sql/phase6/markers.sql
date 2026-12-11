WITH states AS (
  SELECT period, coalesce(line_item_type, 'UNAVAILABLE') AS line_item_type,
    unnest(['QPA','Provider/Facility Offer','Health Plan/Issuer Offer','Prevailing Offer']) AS field,
    unnest([json_extract_string(field_states_json, '$.QPA'),
            json_extract_string(field_states_json, '$."Provider/Facility Offer"'),
            json_extract_string(field_states_json, '$."Health Plan/Issuer Offer"'),
            json_extract_string(field_states_json, '$."Prevailing Offer"')]) AS state
  FROM qpa
)
SELECT period, line_item_type, field, coalesce(state, 'numeric_or_present') AS state,
  count(*) AS rows FROM states GROUP BY ALL ORDER BY period,line_item_type,field,state
