-- Open Payments x Part D lens. Grain: stg_op = one general-payment record (program year 2024); prescriber = one individual NPI (Part D 2024).
-- Depends on the sibling lens part_d_spending for the Part D raw files (see scripts/acquire.py).

CREATE OR REPLACE MACRO first_word(x) AS split_part(trim(regexp_replace(lower(x), '[^a-z0-9]+', ' ', 'g')), ' ', 1);

-- Records kept: physician and non-physician-practitioner recipients with an NPI, positive amounts, not under dispute.
CREATE OR REPLACE TABLE stg_op AS
SELECT Covered_Recipient_NPI AS npi, TRY_CAST(Total_Amount_of_Payment_USDollars AS DOUBLE) AS amount,
  TRY_CAST(Number_of_Payments_Included_in_Total_Amount AS INTEGER) AS n_payments,
  CASE WHEN Nature_of_Payment_or_Transfer_of_Value = 'Food and Beverage' THEN 'Food and beverage'
       WHEN Nature_of_Payment_or_Transfer_of_Value = 'Consulting Fee' THEN 'Consulting fee'
       WHEN Nature_of_Payment_or_Transfer_of_Value LIKE 'Compensation for%' THEN 'Speaker / faculty / other services'
       WHEN Nature_of_Payment_or_Transfer_of_Value = 'Travel and Lodging' THEN 'Travel and lodging'
       WHEN Nature_of_Payment_or_Transfer_of_Value = 'Royalty or License' THEN 'Royalty or license'
       WHEN Nature_of_Payment_or_Transfer_of_Value IN ('Education', 'Honoraria', 'Grant', 'Gift') THEN Nature_of_Payment_or_Transfer_of_Value
       ELSE 'Other' END AS nature,
  Indicate_Drug_or_Biological_or_Device_or_Medical_Supply_1 AS product_kind,
  first_word(Name_of_Drug_or_Biological_or_Device_or_Medical_Supply_1) AS product_first_word
FROM read_csv(['data/raw/open_payments_2024_physician_payments.csv', 'data/raw/open_payments_2024_nonphysician_practitioner_payments.csv'], all_varchar = true)
WHERE Covered_Recipient_NPI IS NOT NULL AND Covered_Recipient_NPI <> '' AND Dispute_Status_for_Publication = 'No'
  AND TRY_CAST(Total_Amount_of_Payment_USDollars AS DOUBLE) > 0;

CREATE OR REPLACE TABLE op_npi AS
SELECT npi, sum(amount) AS total_usd, count(*) AS records,
  sum(amount) FILTER (WHERE nature = 'Food and beverage') AS food_usd,
  sum(amount) FILTER (WHERE nature <> 'Food and beverage') AS nonfood_usd
FROM stg_op GROUP BY npi;

-- Prescribers with an observed official brand/generic/other split (no suppressed cell) and >= 100 claims.
CREATE OR REPLACE TABLE prescriber AS
SELECT Prscrbr_NPI AS npi, Prscrbr_Type AS specialty, Prscrbr_State_Abrvtn AS state,
  TRY_CAST(Tot_Clms AS DOUBLE) AS claims, TRY_CAST(Tot_Drug_Cst AS DOUBLE) AS drug_cost,
  TRY_CAST(Brnd_Tot_Clms AS DOUBLE) AS brand_claims, TRY_CAST(Gnrc_Tot_Clms AS DOUBLE) AS generic_claims, TRY_CAST(Othr_Tot_Clms AS DOUBLE) AS other_claims,
  TRY_CAST(Brnd_Tot_Drug_Cst AS DOUBLE) AS brand_cost, TRY_CAST(Gnrc_Tot_Drug_Cst AS DOUBLE) AS generic_cost, TRY_CAST(Othr_Tot_Drug_Cst AS DOUBLE) AS other_cost
FROM read_csv('../part_d_spending/data/raw/mup_dpr_ry26_p04_v20_dy24_npi.csv', all_varchar = true)
WHERE Prscrbr_Ent_Cd = 'I'
  -- Pharmacists and naturopaths are not covered recipients under the Sunshine Act, so 'no payment' would be an artifact of coverage.
  AND Prscrbr_Type NOT IN ('Pharmacist', 'Naturopath');

CREATE OR REPLACE VIEW model_npi AS
SELECT p.npi, p.specialty, p.state, p.claims, p.drug_cost,
  p.brand_claims / (p.brand_claims + p.generic_claims + p.other_claims) AS brand_claim_share,
  p.brand_cost / (p.brand_cost + p.generic_cost + p.other_cost) AS brand_cost_share,
  COALESCE(o.total_usd, 0) AS payments_usd, COALESCE(o.nonfood_usd, 0) AS nonfood_usd, COALESCE(o.records, 0) AS payment_records,
  CASE WHEN o.total_usd IS NULL THEN '0 None' WHEN o.total_usd < 100 THEN '1 Under $100' WHEN o.total_usd < 1000 THEN '2 $100-$999'
       WHEN o.total_usd < 10000 THEN '3 $1,000-$9,999' ELSE '4 $10,000+' END AS payment_tier
FROM prescriber p LEFT JOIN op_npi o USING (npi)
WHERE p.brand_claims IS NOT NULL AND p.generic_claims IS NOT NULL AND p.other_claims IS NOT NULL AND p.claims >= 100
  AND p.brand_cost IS NOT NULL AND p.generic_cost IS NOT NULL AND p.other_cost IS NOT NULL;

-- 1. Payments: who receives what (all physician recipients in the file)
CREATE OR REPLACE VIEW a1_by_nature AS
SELECT nature, count(*) AS records, count(DISTINCT npi) AS physicians, sum(amount) AS usd, sum(amount) / count(DISTINCT npi) AS usd_per_physician
FROM stg_op GROUP BY nature ORDER BY usd DESC;

CREATE OR REPLACE VIEW a2_concentration AS
WITH r AS (SELECT total_usd, row_number() OVER (ORDER BY total_usd DESC) AS rk, count(*) OVER () AS n FROM op_npi)
SELECT n AS physicians, sum(total_usd) AS total_usd, median(total_usd) AS median_usd,
  sum(total_usd) FILTER (WHERE rk <= n * 0.01) / sum(total_usd) AS top1pct_share, sum(total_usd) FILTER (WHERE rk <= n * 0.10) / sum(total_usd) AS top10pct_share,
  count(*) FILTER (WHERE total_usd >= 10000) AS physicians_10k_plus, sum(total_usd) FILTER (WHERE total_usd >= 10000) / sum(total_usd) AS share_from_10k_plus,
  count(*) FILTER (WHERE total_usd < 100) AS physicians_under_100
FROM r GROUP BY n;

-- 3. Prescribers (>= 100 claims, observed split) by payment tier: unadjusted
CREATE OR REPLACE VIEW a3_tiers AS
SELECT payment_tier, count(*) AS prescribers, avg(brand_claim_share) AS mean_brand_claim_share, avg(brand_cost_share) AS mean_brand_cost_share,
  median(claims) AS median_claims, sum(drug_cost) AS drug_cost
FROM model_npi GROUP BY 1 ORDER BY 1;

-- 4. Within-specialty comparison: paid (any amount) vs unpaid, specialties with >= 200 paid and >= 200 unpaid prescribers
CREATE OR REPLACE VIEW a4_specialty_paid_vs_unpaid AS
SELECT specialty, count(*) AS prescribers, count(*) FILTER (WHERE payments_usd > 0) AS paid, count(*) FILTER (WHERE payments_usd = 0) AS unpaid,
  avg(brand_claim_share) FILTER (WHERE payments_usd > 0) AS brand_claim_share_paid, avg(brand_claim_share) FILTER (WHERE payments_usd = 0) AS brand_claim_share_unpaid,
  avg(brand_cost_share) FILTER (WHERE payments_usd > 0) AS brand_cost_share_paid, avg(brand_cost_share) FILTER (WHERE payments_usd = 0) AS brand_cost_share_unpaid,
  median(claims) FILTER (WHERE payments_usd > 0) AS median_claims_paid, median(claims) FILTER (WHERE payments_usd = 0) AS median_claims_unpaid
FROM model_npi GROUP BY specialty
HAVING count(*) FILTER (WHERE payments_usd > 0) >= 200 AND count(*) FILTER (WHERE payments_usd = 0) >= 200
ORDER BY prescribers DESC;

CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'op_records_kept' AS measure, count(*)::DOUBLE AS value FROM stg_op
UNION ALL SELECT 'op_physicians', count(*) FROM op_npi
UNION ALL SELECT 'op_total_usd', sum(total_usd) FROM op_npi
UNION ALL SELECT 'op_physicians_matched_to_partd_prescribers', count(*) FROM op_npi WHERE npi IN (SELECT npi FROM prescriber)
UNION ALL SELECT 'partd_individual_prescribers', count(*) FROM prescriber
UNION ALL SELECT 'prescribers_in_model', count(*) FROM model_npi
UNION ALL SELECT 'prescribers_in_model_with_payment', count(*) FILTER (WHERE payments_usd > 0) FROM model_npi
UNION ALL SELECT 'op_usd_to_matched_physicians', sum(total_usd) FILTER (WHERE npi IN (SELECT npi FROM prescriber)) FROM op_npi;
