-- Access gaps lens. Grain: stg_county = one row per county (CDC PLACES 2025 release); stg_hpsa = one row per HPSA component (HRSA primary care).
-- PLACES values are model-based estimates, not direct counts. HPSA designation is not a measure of how many clinicians exist.

CREATE OR REPLACE VIEW stg_county AS
SELECT countyfips AS fips, stateabbr AS state, countyname AS county, TRY_CAST(totalpopulation AS DOUBLE) AS pop, TRY_CAST(totalpop18plus AS DOUBLE) AS pop18,
  TRY_CAST(diabetes_adjprev AS DOUBLE) AS diabetes, TRY_CAST(obesity_adjprev AS DOUBLE) AS obesity, TRY_CAST(chd_adjprev AS DOUBLE) AS chd,
  TRY_CAST(copd_adjprev AS DOUBLE) AS copd, TRY_CAST(stroke_adjprev AS DOUBLE) AS stroke, TRY_CAST(depression_adjprev AS DOUBLE) AS depression,
  TRY_CAST(csmoking_adjprev AS DOUBLE) AS smoking, TRY_CAST(phlth_adjprev AS DOUBLE) AS poor_physical_health,
  TRY_CAST(access2_adjprev AS DOUBLE) AS uninsured_18_64, TRY_CAST(checkup_adjprev AS DOUBLE) AS routine_checkup,
  TRY_CAST(dental_adjprev AS DOUBLE) AS dental_visit, TRY_CAST(mammouse_adjprev AS DOUBLE) AS mammography, TRY_CAST(colon_screen_adjprev AS DOUBLE) AS colorectal_screening
FROM read_csv('data/raw/places_county_2025.csv', all_varchar = true);

CREATE OR REPLACE VIEW stg_hpsa AS
SELECT "HPSA ID" AS hpsa_id, "HPSA Status" AS status, "Designation Type" AS designation_type,
  "State and County Federal Information Processing Standard Code" AS fips,
  "HPSA Component Type Description" AS component_type,
  "Designation Type" IN ('HPSA Geographic', 'HPSA Geographic High Needs', 'Geographic HPSA') AS is_geographic,
  TRY_CAST("HPSA Score" AS INTEGER) AS score, TRY_CAST("HPSA Shortage" AS DOUBLE) AS shortage_fte, "Rural Status" AS rural_status
FROM read_csv('data/interim/hpsa_primary_care.csv', all_varchar = true);

-- County flags from designated HPSAs. Facility-only designations (correctional, FQHC/RHC auto-designations) are not treated as area shortage.
CREATE OR REPLACE VIEW county_hpsa AS
SELECT fips,
  true AS has_area_hpsa,                                                     -- any geographic or population-group designation touching the county
  bool_or(is_geographic AND component_type = 'Single County') AS whole_county_geographic_hpsa,
  bool_or(is_geographic) AS any_geographic_hpsa,
  max(score) AS max_score
FROM stg_hpsa
WHERE status = 'Designated' AND designation_type IN ('HPSA Geographic', 'HPSA Geographic High Needs', 'Geographic HPSA', 'HPSA Population')
GROUP BY fips;

CREATE OR REPLACE VIEW county_model AS
WITH base AS (
  SELECT c.*, COALESCE(h.has_area_hpsa, false) AS has_area_hpsa, COALESCE(h.whole_county_geographic_hpsa, false) AS whole_county_hpsa,
         COALESCE(h.any_geographic_hpsa, false) AS any_geographic_hpsa, h.max_score
  FROM stg_county c LEFT JOIN county_hpsa h USING (fips)),
z AS (
  SELECT *, (
    (diabetes - avg(diabetes) OVER ()) / stddev_samp(diabetes) OVER () + (obesity - avg(obesity) OVER ()) / stddev_samp(obesity) OVER () +
    (chd - avg(chd) OVER ()) / stddev_samp(chd) OVER () + (copd - avg(copd) OVER ()) / stddev_samp(copd) OVER () +
    (stroke - avg(stroke) OVER ()) / stddev_samp(stroke) OVER () + (depression - avg(depression) OVER ()) / stddev_samp(depression) OVER () +
    (smoking - avg(smoking) OVER ()) / stddev_samp(smoking) OVER () + (poor_physical_health - avg(poor_physical_health) OVER ()) / stddev_samp(poor_physical_health) OVER ()
  ) / 8 AS burden_index
  FROM base WHERE diabetes IS NOT NULL AND obesity IS NOT NULL AND chd IS NOT NULL AND copd IS NOT NULL AND stroke IS NOT NULL
        AND depression IS NOT NULL AND smoking IS NOT NULL AND poor_physical_health IS NOT NULL)
SELECT *, ntile(4) OVER (ORDER BY burden_index) AS burden_quartile,
  CASE WHEN pop < 25000 THEN '1 Under 25k' WHEN pop < 100000 THEN '2 25k-100k' WHEN pop < 500000 THEN '3 100k-500k' ELSE '4 500k+' END AS size_class
FROM z;

-- 1. Coverage
CREATE OR REPLACE VIEW a1_coverage AS
SELECT count(*) AS counties, sum(pop) AS population,
  count(*) FILTER (WHERE has_area_hpsa) AS counties_area_hpsa, sum(pop) FILTER (WHERE has_area_hpsa) / sum(pop) AS pop_share_area_hpsa,
  count(*) FILTER (WHERE whole_county_hpsa) AS counties_whole_county_hpsa, sum(pop) FILTER (WHERE whole_county_hpsa) / sum(pop) AS pop_share_whole_county_hpsa
FROM county_model;

-- 2. Population-weighted means by HPSA status (whole-county geographic HPSA vs counties with no area designation)
CREATE OR REPLACE VIEW a2_hpsa_comparison AS
WITH g AS (SELECT CASE WHEN whole_county_hpsa THEN 'Whole-county HPSA' WHEN NOT has_area_hpsa THEN 'No area HPSA' END AS grp, * FROM county_model)
SELECT grp, count(*) AS counties, sum(pop) AS population,
  sum(pop * diabetes) / sum(pop) AS diabetes, sum(pop * obesity) / sum(pop) AS obesity, sum(pop * chd) / sum(pop) AS chd,
  sum(pop * copd) / sum(pop) AS copd, sum(pop * depression) / sum(pop) AS depression, sum(pop * smoking) / sum(pop) AS smoking,
  sum(pop * uninsured_18_64) / sum(pop) AS uninsured_18_64, sum(pop * routine_checkup) / sum(pop) AS routine_checkup,
  sum(pop * dental_visit) / sum(pop) AS dental_visit, sum(pop * mammography) / sum(pop) AS mammography,
  sum(pop * colorectal_screening) / sum(pop) AS colorectal_screening, avg(burden_index) AS mean_burden_index
FROM g WHERE grp IS NOT NULL GROUP BY grp ORDER BY grp;

-- 3. Burden quartile x designation
CREATE OR REPLACE VIEW a3_burden_quartiles AS
SELECT burden_quartile, count(*) AS counties, sum(pop) AS population, avg(burden_index) AS mean_burden,
  avg(whole_county_hpsa::INT) AS share_counties_whole_county_hpsa, sum(pop) FILTER (WHERE whole_county_hpsa) / sum(pop) AS pop_share_whole_county_hpsa,
  avg(has_area_hpsa::INT) AS share_counties_area_hpsa, sum(pop * uninsured_18_64) / sum(pop) AS uninsured_18_64
FROM county_model GROUP BY 1 ORDER BY 1;

-- 4. County size
CREATE OR REPLACE VIEW a4_size_class AS
SELECT size_class, count(*) AS counties, sum(pop) AS population, avg(burden_index) AS mean_burden,
  avg(whole_county_hpsa::INT) AS share_counties_whole_county_hpsa, avg(has_area_hpsa::INT) AS share_counties_area_hpsa
FROM county_model GROUP BY 1 ORDER BY 1;

-- 5. Double-burden counties: top-quartile burden AND whole-county geographic HPSA
CREATE OR REPLACE VIEW a5_double_burden AS
SELECT fips, state, county, pop, burden_index, uninsured_18_64, routine_checkup, max_score
FROM county_model WHERE burden_quartile = 4 AND whole_county_hpsa ORDER BY pop DESC;

CREATE OR REPLACE VIEW a5b_double_burden_by_state AS
SELECT state, count(*) AS counties, sum(pop) AS population,
  sum(pop) FILTER (WHERE burden_quartile = 4 AND whole_county_hpsa) AS double_burden_pop,
  count(*) FILTER (WHERE burden_quartile = 4 AND whole_county_hpsa) AS double_burden_counties,
  sum(pop) FILTER (WHERE burden_quartile = 4 AND whole_county_hpsa) / sum(pop) AS double_burden_pop_share
FROM county_model GROUP BY state HAVING count(*) FILTER (WHERE burden_quartile = 4 AND whole_county_hpsa) > 0 ORDER BY double_burden_pop DESC;

-- 6. National shortage context, de-duplicated at HPSA level (components repeat HPSA-level fields)
CREATE OR REPLACE VIEW a6_national_shortage AS
WITH d AS (SELECT DISTINCT ON (hpsa_id) * FROM stg_hpsa WHERE status = 'Designated' AND designation_type IN ('HPSA Geographic', 'HPSA Geographic High Needs', 'Geographic HPSA', 'HPSA Population'))
SELECT count(*) AS designated_area_hpsas, sum(shortage_fte) AS practitioners_needed_fte, count(*) FILTER (WHERE shortage_fte IS NULL) AS hpsas_without_shortage_value
FROM d;

CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'places_counties' AS measure, count(*)::DOUBLE AS value FROM stg_county
UNION ALL SELECT 'places_counties_with_all_burden_measures', count(*) FROM county_model
UNION ALL SELECT 'hpsa_rows', count(*) FROM stg_hpsa
UNION ALL SELECT 'hpsa_designated_area_counties', count(*) FROM county_hpsa
UNION ALL SELECT 'hpsa_designated_area_fips_not_in_places', count(*) FILTER (WHERE fips NOT IN (SELECT fips FROM stg_county)) FROM county_hpsa
UNION ALL SELECT 'hpsa_unmatched_outside_territories', count(*) FILTER (WHERE fips NOT IN (SELECT fips FROM stg_county) AND left(fips, 2) NOT IN ('60','64','66','68','69','70','72','78')) FROM county_hpsa
UNION ALL SELECT 'hpsa_rows_missing_fips', count(*) FILTER (WHERE fips IS NULL OR fips = '') FROM stg_hpsa;
