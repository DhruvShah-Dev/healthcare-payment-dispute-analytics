-- Colorectal screening opportunity map. Run after 01_models.sql (uses stg_county, county_hpsa).
-- Grain: screening_county = one row per county (all 3,143 PLACES counties, not the 2,956 in county_model, which needs eight other measures).
-- Unscreened adults are an ESTIMATE: residents aged 45-75 x (1 - modelled screening rate). The rate comes from 2022 survey responses.

-- Crude prevalence, not age-adjusted: the target is a headcount in the county as it is.
CREATE OR REPLACE VIEW stg_screening AS
SELECT countyfips AS fips, TRY_CAST(colon_screen_crudeprev AS DOUBLE) / 100 AS screened_rate,
  TRY_CAST(regexp_extract(colon_screen_crude95ci, '\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\)', 1) AS DOUBLE) / 100 AS screened_rate_low,
  TRY_CAST(regexp_extract(colon_screen_crude95ci, '\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\)', 2) AS DOUBLE) / 100 AS screened_rate_high,
  TRY_CAST(regexp_extract(geolocation, 'POINT \(([-0-9.]+) ([-0-9.]+)\)', 1) AS DOUBLE) AS lon,
  TRY_CAST(regexp_extract(geolocation, 'POINT \(([-0-9.]+) ([-0-9.]+)\)', 2) AS DOUBLE) AS lat
FROM read_csv('data/raw/places_county_2025.csv', all_varchar = true);

-- YEAR 5 = 1 July 2023, the population year PLACES itself uses. Census publishes five-year bands, so age 75 is taken as one fifth of 75-79.
CREATE OR REPLACE VIEW stg_age AS
SELECT STATE || COUNTY AS fips,
  AGE4549_TOT::DOUBLE + AGE5054_TOT::DOUBLE + AGE5559_TOT::DOUBLE + AGE6064_TOT::DOUBLE + AGE6569_TOT::DOUBLE + AGE7074_TOT::DOUBLE AS pop_45_74,
  AGE7579_TOT::DOUBLE / 5 AS pop_75_est
FROM read_csv('data/raw/census_cc_est2024_agesex_all.csv', all_varchar = true) WHERE "YEAR" = '5';

-- Office-based, non-resident MDs and DOs in primary care, minus pediatricians (they do not see 45-75 year olds).
-- NP and PA counts are all specialties; AHRF does not say who works in primary care, so they are context only.
CREATE OR REPLACE VIEW stg_ahrf AS
SELECT fips, TRY_CAST(md_do_pcp_ofc_24_nr AS INTEGER) - TRY_CAST(md_do_pcp_ped_ofc_24_nr AS INTEGER) AS adult_pcps,
  TRY_CAST(np_npi_24 AS INTEGER) AS nps_all_specialties, TRY_CAST(pa_npi_24 AS INTEGER) AS pas_all_specialties,
  TRY_CAST(rural_urban_contnm_23 AS INTEGER) AS rucc
FROM read_csv('data/interim/ahrf_primary_care.csv', all_varchar = true);

-- CMS by-provider file: who BILLED Medicare in 2024 and where. Used only to locate practices, never to infer who orders tests.
CREATE OR REPLACE TABLE cms_adult_pc AS
SELECT Rndrng_NPI AS npi, lpad(Rndrng_Prvdr_Zip5, 5, '0') AS zip5, Rndrng_Prvdr_City AS city, Rndrng_Prvdr_State_Abrvtn AS state
FROM read_csv('data/raw/cms_physician_by_provider_2024.csv', all_varchar = true)
WHERE Rndrng_Prvdr_Ent_Cd = 'I' AND Rndrng_Prvdr_Cntry = 'US'
  AND Rndrng_Prvdr_Type IN ('Family Practice', 'Internal Medicine', 'General Practice', 'Geriatric Medicine');

-- ZIP to county by largest land overlap. Approximate: a ZIP can cross counties. The 2020 file uses Connecticut's old counties,
-- which PLACES no longer uses, so Connecticut stays unmatched rather than being guessed.
CREATE OR REPLACE VIEW zip_county AS
SELECT GEOID_ZCTA5_20 AS zip5, arg_max(GEOID_COUNTY_20, AREALAND_PART::BIGINT) AS fips
FROM read_csv('data/raw/census_zcta520_county20.txt', delim = '|', header = true, all_varchar = true)
WHERE GEOID_ZCTA5_20 IS NOT NULL AND GEOID_ZCTA5_20 <> '' GROUP BY 1;

CREATE OR REPLACE VIEW cms_adult_pc_county AS
SELECT z.fips, count(DISTINCT c.npi) AS cms_adult_pc_physicians
FROM cms_adult_pc c JOIN zip_county z USING (zip5) JOIN stg_county s ON s.fips = z.fips GROUP BY 1;

CREATE OR REPLACE TABLE screening_county AS
WITH base AS (
  -- PLACES gives independent cities the same name as the neighboring county (Baltimore, St. Louis, Fairfax ...)
  SELECT c.fips, c.state, c.county || CASE WHEN c.state IN ('MD', 'MO', 'VA') AND right(c.fips, 3)::INT >= 510 THEN ' (city)' ELSE '' END AS county, c.pop, a.pop_45_74 + a.pop_75_est AS pop_45_75, s.screened_rate, s.screened_rate_low, s.screened_rate_high,
    (a.pop_45_74 + a.pop_75_est) * (1 - s.screened_rate) AS unscreened,
    (a.pop_45_74 + a.pop_75_est) * (1 - s.screened_rate_high) AS unscreened_low,
    (a.pop_45_74 + a.pop_75_est) * (1 - s.screened_rate_low) AS unscreened_high,
    p.adult_pcps, p.nps_all_specialties, p.pas_all_specialties, p.rucc,
    CASE WHEN c.state = 'CT' THEN NULL ELSE COALESCE(m.cms_adult_pc_physicians, 0) END AS cms_adult_pc_physicians,
    COALESCE(h.whole_county_geographic_hpsa, false) AS whole_county_hpsa, COALESCE(h.has_area_hpsa, false) AS has_area_hpsa, h.max_score AS hpsa_score,
    s.lon, s.lat
  FROM stg_county c JOIN stg_screening s USING (fips) JOIN stg_age a USING (fips) JOIN stg_ahrf p USING (fips)
    LEFT JOIN cms_adult_pc_county m USING (fips) LEFT JOIN county_hpsa h USING (fips)),
bench AS (SELECT sum(unscreened) / sum(adult_pcps) AS national_load, quantile_cont(unscreened, 0.75) AS volume_cut FROM base),
flag AS (
  SELECT b.*, b.unscreened / NULLIF(b.adult_pcps, 0) AS unscreened_per_pcp, national_load, volume_cut,
    b.unscreened >= volume_cut AS high_volume,
    b.adult_pcps = 0 OR b.unscreened / NULLIF(b.adult_pcps, 0) >= national_load AS high_load   -- no physician at all counts as high load
  FROM base b CROSS JOIN bench)
SELECT *,
  rank() OVER (ORDER BY unscreened DESC) AS rank_unscreened,
  rank() OVER (ORDER BY adult_pcps DESC) AS rank_pcps,
  rank() OVER (PARTITION BY state ORDER BY unscreened DESC) AS rank_in_state,
  -- counties with no physician rank first on load, largest unscreened count first
  row_number() OVER (ORDER BY (adult_pcps = 0) DESC, unscreened_per_pcp DESC, unscreened DESC) AS rank_load,
  CASE WHEN high_volume AND NOT high_load THEN '1 Large need, more PCPs' WHEN high_volume THEN '2 Large need, fewer PCPs'
       WHEN high_load THEN '3 Smaller need, fewer PCPs' ELSE '4 Smaller need, more PCPs' END AS segment,
  -- plot position only: Alaska and Hawaii are drawn as insets below the Southwest
  CASE state WHEN 'AK' THEN -118 + ((CASE WHEN lon > 0 THEN lon - 360 ELSE lon END) + 152) * 0.30 WHEN 'HI' THEN -104 + (lon + 157) * 0.9 ELSE lon END AS map_x,
  CASE state WHEN 'AK' THEN 26 + (lat - 62) * 0.35 WHEN 'HI' THEN 25.5 + (lat - 20.5) * 0.9 ELSE lat END AS map_y
FROM flag;

CREATE OR REPLACE VIEW s1_national AS
SELECT count(*) AS counties, sum(pop_45_75) AS adults_45_75, sum(unscreened) AS unscreened, 1 - sum(unscreened) / sum(pop_45_75) AS screened_rate,
  sum(adult_pcps) AS adult_pcps, max(national_load) AS national_load, max(volume_cut) AS volume_cut, count(*) FILTER (WHERE adult_pcps = 0) AS counties_without_pcp,
  sum(unscreened) FILTER (WHERE adult_pcps = 0) AS unscreened_without_pcp FROM screening_county;

CREATE OR REPLACE VIEW s2_segments AS
SELECT segment, count(*) AS counties, sum(unscreened) AS unscreened, sum(unscreened) / (SELECT sum(unscreened) FROM screening_county) AS unscreened_share,
  sum(adult_pcps) AS adult_pcps, sum(unscreened) / NULLIF(sum(adult_pcps), 0) AS unscreened_per_pcp, 1 - sum(unscreened) / sum(pop_45_75) AS screened_rate
FROM screening_county GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE VIEW s3_state AS
SELECT state, count(*) AS counties, sum(unscreened) AS unscreened, 1 - sum(unscreened) / sum(pop_45_75) AS screened_rate, sum(adult_pcps) AS adult_pcps,
  sum(unscreened) / NULLIF(sum(adult_pcps), 0) AS unscreened_per_pcp, count(*) FILTER (WHERE segment LIKE '2%') AS large_need_fewer_physicians
FROM screening_county GROUP BY 1 ORDER BY unscreened DESC;

-- Where practices are inside a county. ZIP-level counts only; no clinician is named or ranked.
CREATE OR REPLACE VIEW s4_zip_practices AS
SELECT z.fips, c.zip5, mode(c.city) AS city, count(DISTINCT c.npi) AS adult_pc_physicians
FROM cms_adult_pc c JOIN zip_county z USING (zip5) JOIN stg_county s ON s.fips = z.fips GROUP BY 1, 2 ORDER BY 1, 4 DESC, 2;

-- The trap: CMS lists each service under the provider who PERFORMED it.
CREATE OR REPLACE VIEW s5_stool_test_billers AS
WITH r AS (
  SELECT HCPCS_Cd AS hcpcs, Rndrng_Prvdr_Type AS provider_type, Rndrng_NPI AS npi, Tot_Srvcs::DOUBLE AS services
  FROM read_json('data/raw/cms_provider_service_2024_*.json', union_by_name = true))
SELECT hcpcs, CASE hcpcs WHEN '81528' THEN 'Stool DNA (Cologuard type)' WHEN '82274' THEN 'FIT, diagnostic code' WHEN 'G0328' THEN 'FIT, screening code' WHEN '82270' THEN 'Guaiac stool card' END AS test,
  sum(services) AS services, count(DISTINCT npi) AS billing_providers,
  sum(services) FILTER (WHERE provider_type = 'Clinical Laboratory') / sum(services) AS lab_share,
  count(DISTINCT npi) FILTER (WHERE provider_type = 'Clinical Laboratory') AS labs
FROM r GROUP BY 1 ORDER BY lab_share DESC;

-- How much the high-volume list moves when a modelled rate or a threshold moves.
CREATE OR REPLACE VIEW s6_sensitivity AS
WITH alt AS (SELECT *, unscreened_per_pcp >= median(unscreened_per_pcp) OVER () OR adult_pcps = 0 AS high_load_median,
  unscreened >= quantile_cont(unscreened, 0.90) OVER () AS top10, unscreened >= quantile_cont(unscreened, 0.50) OVER () AS top50 FROM screening_county)
SELECT 'high_volume_counties' AS measure, count(*) FILTER (WHERE high_volume)::DOUBLE AS value FROM alt
UNION ALL SELECT 'high_volume_even_at_low_end_of_interval', count(*) FILTER (WHERE high_volume AND unscreened_low >= volume_cut) FROM alt
UNION ALL SELECT 'large_need_fewer_physicians_national_ratio', count(*) FILTER (WHERE high_volume AND high_load) FROM alt
UNION ALL SELECT 'large_need_fewer_physicians_median_county_ratio', count(*) FILTER (WHERE high_volume AND high_load_median) FROM alt
UNION ALL SELECT 'large_need_fewer_physicians_top_10pct_volume', count(*) FILTER (WHERE top10 AND high_load) FROM alt
UNION ALL SELECT 'large_need_fewer_physicians_top_50pct_volume', count(*) FILTER (WHERE top50 AND high_load) FROM alt
UNION ALL SELECT 'rank_correlation_unscreened_vs_population', corr(rank_unscreened, pop_rank) FROM (SELECT rank_unscreened, rank() OVER (ORDER BY pop DESC) AS pop_rank FROM screening_county)
UNION ALL SELECT 'rank_correlation_ahrf_vs_cms_physicians', corr(a, b) FROM (SELECT rank() OVER (ORDER BY adult_pcps) AS a, rank() OVER (ORDER BY cms_adult_pc_physicians) AS b FROM screening_county WHERE cms_adult_pc_physicians IS NOT NULL);

CREATE OR REPLACE VIEW s7_reconcile AS
SELECT 'places_counties' AS measure, count(*)::DOUBLE AS value FROM stg_county
UNION ALL SELECT 'counties_ranked', count(*) FROM screening_county
UNION ALL SELECT 'cms_adult_pc_physicians', count(DISTINCT npi) FROM cms_adult_pc
UNION ALL SELECT 'cms_physicians_placed_in_a_county', sum(adult_pc_physicians) FROM s4_zip_practices
UNION ALL SELECT 'cms_physicians_unplaced_connecticut', count(DISTINCT npi) FROM cms_adult_pc WHERE state = 'CT' AND zip5 NOT IN (SELECT zip5 FROM s4_zip_practices)
UNION ALL SELECT 'cms_physicians_unplaced_other', count(DISTINCT npi) FROM cms_adult_pc WHERE state <> 'CT' AND zip5 NOT IN (SELECT zip5 FROM s4_zip_practices);
