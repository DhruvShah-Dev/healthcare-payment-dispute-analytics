-- Nursing home lens. Source: CMS Provider Data Catalog, November 2026 refresh (see data/manifests).
-- Grain: stg_facility = one row per CCN; stg_penalty = one row per penalty record; stg_citation = one row per citation.

CREATE OR REPLACE VIEW stg_facility AS
SELECT
  "CMS Certification Number (CCN)" AS ccn, "Provider Name" AS name, "State" AS state,
  "Ownership Type" AS ownership_type,
  CASE WHEN "Ownership Type" LIKE 'For profit%' THEN 'For profit' WHEN "Ownership Type" LIKE 'Non profit%' THEN 'Non profit'
       WHEN "Ownership Type" LIKE 'Government%' THEN 'Government' END AS ownership,
  TRY_CAST("Number of Certified Beds" AS DOUBLE) AS beds,
  TRY_CAST("Average Number of Residents per Day" AS DOUBLE) AS avg_residents,
  "Urban" = 'Y' AS urban,
  NULLIF(trim("Chain Name"), '') AS chain_name, TRY_CAST("Number of Facilities in Chain" AS INTEGER) AS chain_size,
  "Special Focus Status" AS sff_status, "Abuse Icon" = 'Y' AS abuse_icon,
  TRY_CAST("Overall Rating" AS INTEGER) AS overall_rating, TRY_CAST("Health Inspection Rating" AS INTEGER) AS health_rating,
  TRY_CAST("Staffing Rating" AS INTEGER) AS staffing_rating,
  TRY_CAST("Adjusted Total Nurse Staffing Hours per Resident per Day" AS DOUBLE) AS hprd_total_adj,
  TRY_CAST("Adjusted RN Staffing Hours per Resident per Day" AS DOUBLE) AS hprd_rn_adj,
  TRY_CAST("Reported Total Nurse Staffing Hours per Resident per Day" AS DOUBLE) AS hprd_total_reported,
  TRY_CAST("Total nursing staff turnover" AS DOUBLE) AS turnover_total, TRY_CAST("Registered Nurse turnover" AS DOUBLE) AS turnover_rn,
  TRY_CAST("Total Weighted Health Survey Score" AS DOUBLE) AS weighted_health_score,   -- higher = more/worse deficiencies
  TRY_CAST("Number of Citations from Infection Control Inspections" AS INTEGER) AS infection_citations,
  COALESCE(TRY_CAST("Number of Fines" AS INTEGER), 0) AS n_fines,
  COALESCE(TRY_CAST("Total Amount of Fines in Dollars" AS DOUBLE), 0) AS fines_usd,
  COALESCE(TRY_CAST("Number of Payment Denials" AS INTEGER), 0) AS n_payment_denials,
  "Provider Changed Ownership in Last 12 Months" = 'Y' AS changed_ownership
FROM read_csv('data/raw/NH_ProviderInfo_Nov2026.csv', all_varchar = true);

CREATE OR REPLACE VIEW stg_penalty AS
SELECT "CMS Certification Number (CCN)" AS ccn, TRY_CAST("Penalty Date" AS DATE) AS penalty_date, "Penalty Type" AS penalty_type,
       TRY_CAST("Fine Amount" AS DOUBLE) AS fine_amount, TRY_CAST("Payment Denial Length in Days" AS INTEGER) AS denial_days
FROM read_csv('data/raw/NH_Penalties_Nov2026.csv', all_varchar = true);

CREATE OR REPLACE VIEW stg_citation AS
SELECT "CMS Certification Number (CCN)" AS ccn, TRY_CAST("Survey Date" AS DATE) AS survey_date, "Survey Type" AS survey_type,
       "Deficiency Category" AS category, "Scope Severity Code" AS scope_severity,
       "Scope Severity Code" IN ('G','H','I','J','K','L') AS actual_harm_or_worse,
       "Scope Severity Code" IN ('J','K','L') AS immediate_jeopardy,
       "Inspection Cycle" = '1' AS latest_cycle, "Complaint Deficiency" = 'Y' AS from_complaint
FROM read_csv('data/raw/NH_HealthCitations_Nov2026.csv', all_varchar = true);

-- 1. Ownership comparison (medians; n shown; facilities with missing measure excluded per measure)
CREATE OR REPLACE VIEW a1_ownership AS
SELECT ownership, count(*) AS facilities,
  median(hprd_total_adj) AS median_total_nurse_hprd, median(hprd_rn_adj) AS median_rn_hprd,
  median(turnover_total) AS median_nurse_turnover_pct, median(weighted_health_score) AS median_health_score,
  avg(overall_rating) AS mean_overall_rating, avg((n_fines > 0)::INT) AS share_with_fine,
  sum(fines_usd) / count(*) AS mean_fines_usd_per_facility, avg((sff_status IS NOT NULL)::INT) AS share_sff_or_candidate,
  avg(abuse_icon::INT) AS share_abuse_icon
FROM stg_facility WHERE ownership IS NOT NULL GROUP BY ownership ORDER BY ownership;

-- 2. Staffing quintiles (case-mix adjusted total nurse hours per resident day); Q1 = lowest staffing
CREATE OR REPLACE VIEW a2_staffing_quintiles AS
WITH q AS (SELECT *, ntile(5) OVER (ORDER BY hprd_total_adj) AS staffing_quintile FROM stg_facility WHERE hprd_total_adj IS NOT NULL)
SELECT staffing_quintile, count(*) AS facilities, min(hprd_total_adj) AS hprd_min, max(hprd_total_adj) AS hprd_max,
  median(weighted_health_score) AS median_health_score, avg(overall_rating) AS mean_overall_rating,
  avg((n_fines > 0)::INT) AS share_with_fine, avg(abuse_icon::INT) AS share_abuse_icon,
  avg((sff_status IS NOT NULL)::INT) AS share_sff_or_candidate, median(turnover_total) AS median_turnover_pct
FROM q GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE VIEW a2b_staffing_quintiles_by_ownership AS
WITH q AS (SELECT *, ntile(5) OVER (PARTITION BY ownership ORDER BY hprd_total_adj) AS staffing_quintile
           FROM stg_facility WHERE hprd_total_adj IS NOT NULL AND ownership IS NOT NULL)
SELECT ownership, staffing_quintile, count(*) AS facilities, median(hprd_total_adj) AS median_hprd, median(weighted_health_score) AS median_health_score,
       avg((n_fines > 0)::INT) AS share_with_fine
FROM q GROUP BY ALL ORDER BY 1, 2;

-- 3. Chains with >= 20 facilities in the data (facility-level averages; not case-mix adjusted)
CREATE OR REPLACE VIEW a3_chains AS
SELECT chain_name, count(*) AS facilities, avg(overall_rating) AS mean_overall_rating, median(hprd_total_adj) AS median_total_nurse_hprd,
  avg((ownership = 'For profit')::INT) AS share_for_profit, avg((n_fines > 0)::INT) AS share_with_fine,
  sum(fines_usd) / count(*) AS mean_fines_usd_per_facility, avg((overall_rating = 1)::INT) AS share_one_star,
  avg((sff_status IS NOT NULL)::INT) AS share_sff_or_candidate
FROM stg_facility WHERE chain_name IS NOT NULL GROUP BY chain_name HAVING count(*) >= 20 ORDER BY mean_overall_rating DESC;

CREATE OR REPLACE VIEW a3b_chain_vs_independent AS
SELECT CASE WHEN chain_name IS NULL THEN 'Independent / no chain' ELSE 'Chain-affiliated' END AS affiliation, count(*) AS facilities,
  avg(overall_rating) AS mean_overall_rating, median(hprd_total_adj) AS median_total_nurse_hprd,
  median(weighted_health_score) AS median_health_score, avg((n_fines > 0)::INT) AS share_with_fine
FROM stg_facility GROUP BY 1;

-- 4. Citations in the latest inspection cycle: severity mix by category
CREATE OR REPLACE VIEW a4_citation_categories AS
SELECT category, count(*) AS citations, count(DISTINCT ccn) AS facilities_cited,
  avg(actual_harm_or_worse::INT) AS share_harm_or_worse, avg(immediate_jeopardy::INT) AS share_immediate_jeopardy
FROM stg_citation WHERE latest_cycle GROUP BY category ORDER BY citations DESC;

CREATE OR REPLACE VIEW a4b_severity_by_ownership AS
SELECT f.ownership, count(*) AS citations, avg(c.actual_harm_or_worse::INT) AS share_harm_or_worse, avg(c.immediate_jeopardy::INT) AS share_immediate_jeopardy,
       count(*) / count(DISTINCT f.ccn) AS citations_per_cited_facility
FROM stg_citation c JOIN stg_facility f USING (ccn) WHERE c.latest_cycle AND f.ownership IS NOT NULL GROUP BY f.ownership ORDER BY 1;

-- 5. Penalties over time and concentration
CREATE OR REPLACE VIEW a5_penalties_by_year AS
SELECT year(penalty_date) AS year, penalty_type, count(*) AS records, sum(fine_amount) AS fines_usd, median(fine_amount) AS median_fine, max(fine_amount) AS max_fine
FROM stg_penalty GROUP BY ALL ORDER BY 1, 2;

CREATE OR REPLACE VIEW a5b_fine_concentration AS
WITH f AS (SELECT fine_amount, row_number() OVER (ORDER BY fine_amount DESC) AS rk, count(*) OVER () AS n FROM stg_penalty WHERE penalty_type = 'Fine' AND fine_amount IS NOT NULL)
SELECT n AS fines, sum(fine_amount) AS total_fines_usd,
  sum(fine_amount) FILTER (WHERE rk <= n * 0.01) / sum(fine_amount) AS top1pct_share,
  sum(fine_amount) FILTER (WHERE rk <= n * 0.10) / sum(fine_amount) AS top10pct_share,
  median(fine_amount) AS median_fine, max(fine_amount) AS max_fine
FROM f GROUP BY n;

-- Validation inputs
CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'facilities' AS measure, count(*)::DOUBLE AS value FROM stg_facility
UNION ALL SELECT 'facility_fines_usd_sum', sum(fines_usd) FROM stg_facility
UNION ALL SELECT 'penalty_file_fines_usd_sum', sum(fine_amount) FILTER (WHERE penalty_type = 'Fine') FROM stg_penalty
UNION ALL SELECT 'facility_n_fines_sum', sum(n_fines) FROM stg_facility
UNION ALL SELECT 'penalty_file_fine_records', count(*) FILTER (WHERE penalty_type = 'Fine') FROM stg_penalty
UNION ALL SELECT 'penalty_ccns_missing_from_facility_file', count(DISTINCT ccn) FILTER (WHERE ccn NOT IN (SELECT ccn FROM stg_facility)) FROM stg_penalty;
