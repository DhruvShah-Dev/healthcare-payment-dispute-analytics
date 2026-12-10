SELECT p.source_id, p.period, p.tab, p.source_row_number,
       p.measure, v.scope, v.value::BIGINT AS value,
       v.scope = 'total' AS overlaps_category_values
FROM stage_period p
CROSS JOIN LATERAL (VALUES
  ('emergency_nonemergency', p.emergency_nonemergency),
  ('air_ambulance', p.air_ambulance),
  ('total', p.total)
) v(scope, value)
