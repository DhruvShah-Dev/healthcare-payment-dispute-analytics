WITH counts AS (
    SELECT period, category, default_status,
           sum(parent_rows)::BIGINT AS all_parents,
           coalesce(sum(parent_rows) FILTER (WHERE outcome_status = 'provider'), 0)::BIGINT AS provider_parents,
           coalesce(sum(parent_rows) FILTER (WHERE outcome_status = 'payer'), 0)::BIGINT AS payer_parents,
           coalesce(sum(parent_rows) FILTER (WHERE outcome_status = 'split'), 0)::BIGINT AS split_parents,
           coalesce(sum(parent_rows) FILTER (WHERE outcome_status IN ('missing_or_other', 'inconsistent')), 0)::BIGINT AS other_parents
    FROM outcome_ledger GROUP BY 1, 2, 3
)
SELECT *, provider_parents + payer_parents AS directional_parents,
       provider_parents::DOUBLE / nullif(provider_parents + payer_parents, 0) AS provider_rate,
       payer_parents::DOUBLE / nullif(provider_parents + payer_parents, 0) AS payer_rate
FROM counts ORDER BY period, category, default_status
