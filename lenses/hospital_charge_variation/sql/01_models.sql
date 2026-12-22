-- Hospital charge variation lens. Grain: one row per hospital (CCN) x MS-DRG x year (CMS Medicare Inpatient by Provider and Service).
-- Charges are hospital list ("covered") charges; payments are what was paid for Medicare fee-for-service stays. Neither is what a commercial payer or patient pays.

CREATE OR REPLACE VIEW stg_inp AS
SELECT 2024 AS yr, Rndrng_Prvdr_CCN AS ccn, Rndrng_Prvdr_Org_Name AS name, Rndrng_Prvdr_State_Abrvtn AS state, TRY_CAST(Rndrng_Prvdr_RUCA AS INTEGER) AS ruca,
  DRG_Cd AS drg, DRG_Desc AS drg_desc, TRY_CAST(Tot_Dschrgs AS DOUBLE) AS discharges,
  TRY_CAST(Avg_Submtd_Cvrd_Chrg AS DOUBLE) AS avg_charge, TRY_CAST(Avg_Tot_Pymt_Amt AS DOUBLE) AS avg_total_payment, TRY_CAST(Avg_Mdcr_Pymt_Amt AS DOUBLE) AS avg_medicare_payment
FROM read_csv('data/raw/MUP_INP_RY26_P03_V10_DY24_PrvSvc.CSV', all_varchar = true)
UNION ALL
SELECT 2023, Rndrng_Prvdr_CCN, Rndrng_Prvdr_Org_Name, Rndrng_Prvdr_State_Abrvtn, TRY_CAST(Rndrng_Prvdr_RUCA AS INTEGER),
  DRG_Cd, DRG_Desc, TRY_CAST(Tot_Dschrgs AS DOUBLE), TRY_CAST(Avg_Submtd_Cvrd_Chrg AS DOUBLE), TRY_CAST(Avg_Tot_Pymt_Amt AS DOUBLE), TRY_CAST(Avg_Mdcr_Pymt_Amt AS DOUBLE)
FROM read_csv('data/raw/MUP_INP_RY25_P03_V10_DY23_PrvSvc.CSV', all_varchar = true);

CREATE OR REPLACE VIEW stg_hospital AS
SELECT "Facility ID" AS ccn, "Hospital Type" AS hospital_type, "Hospital Ownership" AS ownership_raw,
  CASE WHEN "Hospital Ownership" LIKE 'Voluntary non-profit%' THEN 'Non-profit' WHEN "Hospital Ownership" = 'Proprietary' THEN 'For-profit'
       WHEN "Hospital Ownership" LIKE 'Government%' THEN 'Government' ELSE 'Other' END AS ownership,
  TRY_CAST("Hospital overall rating" AS INTEGER) AS star_rating
FROM read_csv('data/raw/Hospital_General_Information_2.csv', all_varchar = true);

-- National DRG reference (discharge-weighted means) used to case-mix adjust each hospital.
CREATE OR REPLACE VIEW drg_ref AS
SELECT yr, drg, any_value(drg_desc) AS drg_desc, count(*) AS hospitals, sum(discharges) AS discharges,
  sum(discharges * avg_charge) / sum(discharges) AS nat_charge, sum(discharges * avg_total_payment) / sum(discharges) AS nat_payment
FROM stg_inp WHERE discharges > 0 AND avg_charge > 0 AND avg_total_payment > 0 GROUP BY yr, drg;

-- Hospital index: observed spending for the DRGs it treated / what the national average would imply for the same DRGs.
CREATE OR REPLACE VIEW hosp_index AS
SELECT i.yr, i.ccn, any_value(i.name) AS name, any_value(i.state) AS state, any_value(i.ruca) AS ruca,
  count(*) AS drgs, sum(i.discharges) AS discharges,
  sum(i.discharges * i.avg_charge) / sum(i.discharges * r.nat_charge) AS charge_index,
  sum(i.discharges * i.avg_total_payment) / sum(i.discharges * r.nat_payment) AS payment_index,
  sum(i.discharges * i.avg_charge) / sum(i.discharges * i.avg_total_payment) AS raw_charge_to_payment
FROM stg_inp i JOIN drg_ref r USING (yr, drg)
WHERE i.discharges > 0 AND i.avg_charge > 0 AND i.avg_total_payment > 0
GROUP BY i.yr, i.ccn HAVING count(*) >= 5 AND sum(i.discharges) >= 100;

CREATE OR REPLACE VIEW hosp_index_2024 AS
SELECT h.*, charge_index / payment_index AS relative_markup, g.hospital_type, g.ownership, g.star_rating,
  CASE WHEN ruca BETWEEN 1 AND 3 THEN 'Metropolitan' WHEN ruca BETWEEN 4 AND 6 THEN 'Micropolitan' WHEN ruca >= 7 THEN 'Small town / rural' END AS area_class
FROM hosp_index h LEFT JOIN stg_hospital g USING (ccn) WHERE h.yr = 2024;

-- 1. National summary
CREATE OR REPLACE VIEW a1_national AS
SELECT yr, count(*) AS hospitals, sum(discharges) AS discharges,
  median(raw_charge_to_payment) AS median_hospital_charge_to_payment,
  quantile_cont(raw_charge_to_payment, 0.1) AS p10_charge_to_payment, quantile_cont(raw_charge_to_payment, 0.9) AS p90_charge_to_payment,
  quantile_cont(charge_index, 0.9) / quantile_cont(charge_index, 0.1) AS charge_index_p90_p10,
  quantile_cont(payment_index, 0.9) / quantile_cont(payment_index, 0.1) AS payment_index_p90_p10
FROM hosp_index GROUP BY yr ORDER BY yr;

-- 2. Spread within the 15 highest-volume DRGs (>= 100 hospitals reporting)
CREATE OR REPLACE VIEW a2_drg_spread AS
WITH top AS (SELECT drg FROM drg_ref WHERE yr = 2024 AND hospitals >= 100 ORDER BY discharges DESC LIMIT 15)
SELECT i.drg, any_value(i.drg_desc) AS drg_desc, count(*) AS hospitals, sum(i.discharges) AS discharges,
  quantile_cont(i.avg_charge, 0.1) AS charge_p10, median(i.avg_charge) AS charge_p50, quantile_cont(i.avg_charge, 0.9) AS charge_p90,
  quantile_cont(i.avg_total_payment, 0.1) AS pay_p10, median(i.avg_total_payment) AS pay_p50, quantile_cont(i.avg_total_payment, 0.9) AS pay_p90,
  quantile_cont(i.avg_charge, 0.9) / quantile_cont(i.avg_charge, 0.1) AS charge_p90_p10,
  quantile_cont(i.avg_total_payment, 0.9) / quantile_cont(i.avg_total_payment, 0.1) AS pay_p90_p10,
  stddev_samp(i.avg_charge) / avg(i.avg_charge) AS charge_cv, stddev_samp(i.avg_total_payment) / avg(i.avg_total_payment) AS pay_cv
FROM stg_inp i JOIN top USING (drg) WHERE i.yr = 2024 AND i.avg_charge > 0 AND i.avg_total_payment > 0 GROUP BY i.drg ORDER BY discharges DESC;

-- 3. States (>= 10 hospitals); discharge-weighted means of hospital indices
CREATE OR REPLACE VIEW a3_state AS
SELECT state, count(*) AS hospitals, sum(discharges) AS discharges,
  sum(discharges * charge_index) / sum(discharges) AS charge_index, sum(discharges * payment_index) / sum(discharges) AS payment_index,
  sum(discharges * charge_index) / sum(discharges * payment_index) AS relative_markup
FROM hosp_index_2024 GROUP BY state HAVING count(*) >= 10 ORDER BY relative_markup DESC;

-- 4. Ownership and star rating (hospitals matched to general information)
CREATE OR REPLACE VIEW a4_ownership AS
SELECT ownership, count(*) AS hospitals, median(charge_index) AS median_charge_index, median(payment_index) AS median_payment_index,
  median(relative_markup) AS median_relative_markup, quantile_cont(relative_markup, 0.25) AS p25_markup, quantile_cont(relative_markup, 0.75) AS p75_markup
FROM hosp_index_2024 WHERE ownership IS NOT NULL GROUP BY ownership ORDER BY ownership;

CREATE OR REPLACE VIEW a5_star_rating AS
SELECT star_rating, count(*) AS hospitals, median(charge_index) AS median_charge_index, median(payment_index) AS median_payment_index, median(relative_markup) AS median_relative_markup
FROM hosp_index_2024 WHERE star_rating IS NOT NULL GROUP BY star_rating ORDER BY star_rating;

CREATE OR REPLACE VIEW a6_area AS
SELECT area_class, count(*) AS hospitals, median(charge_index) AS median_charge_index, median(payment_index) AS median_payment_index, median(relative_markup) AS median_relative_markup
FROM hosp_index_2024 WHERE area_class IS NOT NULL GROUP BY area_class ORDER BY area_class;

-- 7. Year over year on matched hospital x DRG pairs
CREATE OR REPLACE VIEW a7_yoy AS
WITH m AS (SELECT a.ccn, a.drg, b.discharges AS d24, a.avg_charge AS c23, b.avg_charge AS c24, a.avg_total_payment AS p23, b.avg_total_payment AS p24
           FROM stg_inp a JOIN stg_inp b ON a.ccn = b.ccn AND a.drg = b.drg AND a.yr = 2023 AND b.yr = 2024
           WHERE a.avg_charge > 0 AND b.avg_charge > 0 AND a.avg_total_payment > 0 AND b.avg_total_payment > 0)
SELECT count(*) AS matched_pairs, median(c24 / c23 - 1) AS median_charge_change, median(p24 / p23 - 1) AS median_payment_change,
  sum(d24 * c24) / sum(d24 * c23) - 1 AS weighted_charge_change, sum(d24 * p24) / sum(d24 * p23) - 1 AS weighted_payment_change
FROM m;

CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'rows_2024' AS measure, count(*)::DOUBLE AS value FROM stg_inp WHERE yr = 2024
UNION ALL SELECT 'hospitals_2024', count(DISTINCT ccn) FROM stg_inp WHERE yr = 2024
UNION ALL SELECT 'discharges_2024', sum(discharges) FROM stg_inp WHERE yr = 2024
UNION ALL SELECT 'hospitals_with_index_2024', count(*) FROM hosp_index_2024
UNION ALL SELECT 'discharges_in_index_2024', sum(discharges) FROM hosp_index_2024
UNION ALL SELECT 'index_hospitals_matched_to_general_info', count(*) FILTER (WHERE ownership IS NOT NULL) FROM hosp_index_2024
UNION ALL SELECT 'rows_dropped_nonpositive_values_2024', count(*) FILTER (WHERE NOT (discharges > 0 AND avg_charge > 0 AND avg_total_payment > 0)) FROM stg_inp WHERE yr = 2024
UNION ALL SELECT 'duplicate_ccn_drg_keys_2024', (SELECT count(*) FROM (SELECT ccn, drg FROM stg_inp WHERE yr = 2024 GROUP BY 1, 2 HAVING count(*) > 1));
