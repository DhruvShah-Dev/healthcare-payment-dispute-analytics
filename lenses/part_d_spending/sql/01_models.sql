-- Part D lens: staging + analysis models. Parameters are set by scripts/build_analysis.py
-- (min_claims) before this file runs. Source grain notes are in README.md.

-- Brand/generic proxy. CMS publishes no brand/generic flag in these files; it lists generics under
-- generic-style names with variants (e.g. 'Levothyroxine Sodium*', 'Metformin HCl ER', truncated 'Butalb').
-- Rule: a product is generic-labeled when the first word of its name equals, or is a prefix (>= 4 chars)
-- of, the first word of the generic name. Audited by hand against the top products; see README.
CREATE OR REPLACE MACRO first_word(x) AS split_part(trim(regexp_replace(lower(x), '[^a-z0-9]+', ' ', 'g')), ' ', 1);
CREATE OR REPLACE MACRO is_generic(b, g) AS
  first_word(b) = first_word(g)
  OR (least(length(first_word(b)), length(first_word(g))) >= 4
      AND (starts_with(first_word(b), first_word(g)) OR starts_with(first_word(g), first_word(b))));

-- Drug-level 2020-2024 totals; 'Overall' rows are the all-manufacturer total per brand/generic pair.
CREATE OR REPLACE VIEW stg_drug AS
SELECT
  trim(Brnd_Name) AS brand_name,
  trim(Gnrc_Name) AS generic_name,
  is_generic(Brnd_Name, Gnrc_Name) AS generic_labeled,
  TRY_CAST(Tot_Mftr AS INTEGER)                    AS n_manufacturers,
  TRY_CAST(Tot_Spndng_2020 AS DOUBLE) AS spend_2020, TRY_CAST(Tot_Spndng_2021 AS DOUBLE) AS spend_2021,
  TRY_CAST(Tot_Spndng_2022 AS DOUBLE) AS spend_2022, TRY_CAST(Tot_Spndng_2023 AS DOUBLE) AS spend_2023,
  TRY_CAST(Tot_Spndng_2024 AS DOUBLE) AS spend_2024,
  TRY_CAST(Tot_Clms_2024 AS DOUBLE)   AS claims_2024,
  TRY_CAST(Tot_Dsg_Unts_2024 AS DOUBLE) AS units_2024,
  TRY_CAST(Tot_Benes_2024 AS DOUBLE)  AS benes_2024,
  TRY_CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2024 AS DOUBLE) AS avg_per_unit_2024,
  TRY_CAST(Chg_Avg_Spnd_Per_Dsg_Unt_23_24 AS DOUBLE)  AS unit_price_chg_23_24,
  TRY_CAST(CAGR_Avg_Spnd_Per_Dsg_Unt_20_24 AS DOUBLE) AS unit_price_cagr_20_24,
  Outlier_Flag_2024 = '1' AS outlier_2024
FROM read_csv('data/raw/DSD_PTD_RY26_P04_V10_DY24_BGM.csv', all_varchar = true)
WHERE Mftr_Name = 'Overall';

-- 1. National brand vs generic composition, 2024
CREATE OR REPLACE VIEW a1_brand_generic_mix AS
SELECT CASE WHEN generic_labeled THEN 'Generic-labeled' ELSE 'Brand-labeled' END AS product_type,
       count(*) AS products, sum(spend_2024) AS spend_2024, sum(claims_2024) AS claims_2024,
       sum(spend_2024) / sum(sum(spend_2024)) OVER () AS spend_share,
       sum(claims_2024) / sum(sum(claims_2024)) OVER () AS claims_share,
       sum(spend_2024) / sum(claims_2024) AS spend_per_claim
FROM stg_drug WHERE spend_2024 > 0 GROUP BY generic_labeled;

-- 2. Concentration: spend by drug rank
CREATE OR REPLACE VIEW a2_top_drugs AS
SELECT row_number() OVER (ORDER BY spend_2024 DESC) AS spend_rank, brand_name, generic_name, generic_labeled,
       spend_2024, claims_2024, spend_2024 / sum(spend_2024) OVER () AS spend_share,
       sum(spend_2024) OVER (ORDER BY spend_2024 DESC) / sum(spend_2024) OVER () AS cum_spend_share,
       spend_2024 / claims_2024 AS spend_per_claim, unit_price_chg_23_24, unit_price_cagr_20_24, outlier_2024
FROM stg_drug WHERE spend_2024 > 0 ORDER BY spend_2024 DESC;

-- 3. Spend trend 2020-2024 by product type
CREATE OR REPLACE VIEW a3_spend_trend AS
SELECT CASE WHEN generic_labeled THEN 'Generic-labeled' ELSE 'Brand-labeled' END AS product_type, y AS year, sum(v) AS spend
FROM stg_drug, LATERAL (VALUES (2020, spend_2020), (2021, spend_2021), (2022, spend_2022), (2023, spend_2023), (2024, spend_2024)) t(y, v)
GROUP BY ALL ORDER BY 1, 2;

-- 4. Generic-substitution screen at generic-molecule level (descriptive gross gap, NOT savings)
CREATE OR REPLACE VIEW a4_generic_gap AS
WITH side AS (
  SELECT generic_name,
    sum(spend_2024) FILTER (WHERE NOT generic_labeled) AS brand_spend,
    sum(claims_2024) FILTER (WHERE NOT generic_labeled) AS brand_claims,
    sum(units_2024)  FILTER (WHERE NOT generic_labeled) AS brand_units,
    sum(spend_2024) FILTER (WHERE generic_labeled) AS gen_spend,
    sum(claims_2024) FILTER (WHERE generic_labeled) AS gen_claims,
    sum(units_2024)  FILTER (WHERE generic_labeled) AS gen_units,
    count(*) FILTER (WHERE NOT generic_labeled) AS brand_products
  FROM stg_drug WHERE spend_2024 > 0 AND claims_2024 > 0 GROUP BY generic_name)
SELECT *,
  brand_spend / brand_claims AS brand_per_claim, gen_spend / gen_claims AS gen_per_claim,
  brand_spend / brand_units  AS brand_per_unit,  gen_spend / gen_units  AS gen_per_unit,
  brand_claims * greatest(0, brand_spend / brand_claims - gen_spend / gen_claims) AS gross_gap_per_claim_basis,
  brand_units  * greatest(0, brand_spend / brand_units  - gen_spend / gen_units)  AS gross_gap_per_unit_basis,
  least(brand_claims * greatest(0, brand_spend / brand_claims - gen_spend / gen_claims),
        brand_units  * greatest(0, brand_spend / brand_units  - gen_spend / gen_units)) AS gross_gap_conservative,
  brand_claims / (brand_claims + gen_claims) AS brand_claim_share
FROM side
WHERE brand_claims >= getvariable('min_claims') AND gen_claims >= getvariable('min_claims');

-- 5. Price movement among the largest products
CREATE OR REPLACE VIEW a5_unit_price_movement AS
SELECT brand_name, generic_name, generic_labeled, spend_2024, unit_price_chg_23_24, unit_price_cagr_20_24, outlier_2024
FROM stg_drug WHERE spend_2024 >= 1e8 AND unit_price_cagr_20_24 IS NOT NULL ORDER BY unit_price_cagr_20_24 DESC;

-- State level (50 states + DC) from the geography file; drug rows below CMS's claim threshold are absent.
CREATE OR REPLACE VIEW stg_geo AS
SELECT Prscrbr_Geo_Lvl AS geo_level, Prscrbr_Geo_Cd AS geo_code, Prscrbr_Geo_Desc AS geo_name,
       trim(Brnd_Name) AS brand_name, trim(Gnrc_Name) AS generic_name,
       is_generic(Brnd_Name, Gnrc_Name) AS generic_labeled,
       TRY_CAST(Tot_Prscrbrs AS DOUBLE) AS prescribers, TRY_CAST(Tot_Clms AS DOUBLE) AS claims,
       TRY_CAST(Tot_Drug_Cst AS DOUBLE) AS drug_cost, TRY_CAST(Tot_Benes AS DOUBLE) AS benes,
       Opioid_Drug_Flag = 'Y' AS opioid, Antbtc_Drug_Flag = 'Y' AS antibiotic, Antpsyct_Drug_Flag = 'Y' AS antipsychotic
FROM read_csv('data/raw/MUP_DPR_RY26_P04_V10_DY24_Geo.csv', all_varchar = true);

CREATE OR REPLACE VIEW a6_state_profile AS
SELECT geo_name AS state, sum(drug_cost) AS drug_cost, sum(claims) AS claims,
  sum(drug_cost) FILTER (WHERE NOT generic_labeled) / sum(drug_cost) AS brand_cost_share,
  sum(claims)    FILTER (WHERE NOT generic_labeled) / sum(claims)    AS brand_claim_share,
  sum(claims) FILTER (WHERE opioid) / sum(claims) AS opioid_claim_share,
  sum(claims) FILTER (WHERE antibiotic) / sum(claims) AS antibiotic_claim_share,
  sum(drug_cost) / sum(claims) AS cost_per_claim
FROM stg_geo
WHERE geo_level = 'State' AND geo_name IN (
 'Alabama','Alaska','Arizona','Arkansas','California','Colorado','Connecticut','Delaware','District of Columbia','Florida','Georgia',
 'Hawaii','Idaho','Illinois','Indiana','Iowa','Kansas','Kentucky','Louisiana','Maine','Maryland','Massachusetts','Michigan','Minnesota',
 'Mississippi','Missouri','Montana','Nebraska','Nevada','New Hampshire','New Jersey','New Mexico','New York','North Carolina','North Dakota',
 'Ohio','Oklahoma','Oregon','Pennsylvania','Rhode Island','South Carolina','South Dakota','Tennessee','Texas','Utah','Vermont','Virginia',
 'Washington','West Virginia','Wisconsin','Wyoming')
GROUP BY geo_name ORDER BY brand_cost_share DESC;

-- Validation inputs
CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'spending_by_drug_2024_total' AS measure, (SELECT sum(spend_2024) FROM stg_drug) AS value
UNION ALL SELECT 'geo_national_drug_cost_total', (SELECT sum(drug_cost) FROM stg_geo WHERE geo_level = 'National')
UNION ALL SELECT 'geo_state_level_drug_cost_total', (SELECT sum(drug_cost) FROM stg_geo WHERE geo_level = 'State')
UNION ALL SELECT 'geo_national_claims_total', (SELECT sum(claims) FROM stg_geo WHERE geo_level = 'National')
UNION ALL SELECT 'geo_state_level_claims_total', (SELECT sum(claims) FROM stg_geo WHERE geo_level = 'State');

-- Prescriber level (official CMS brand/generic/other split; suppressed cells are NULL, never zero).
CREATE OR REPLACE VIEW stg_prescriber AS
SELECT Prscrbr_NPI AS npi, Prscrbr_Type AS specialty, Prscrbr_State_Abrvtn AS state, TRY_CAST(Prscrbr_RUCA AS INTEGER) AS ruca,
  TRY_CAST(Tot_Clms AS DOUBLE) AS claims, TRY_CAST(Tot_Drug_Cst AS DOUBLE) AS drug_cost,
  TRY_CAST(Brnd_Tot_Clms AS DOUBLE) AS brand_claims, TRY_CAST(Brnd_Tot_Drug_Cst AS DOUBLE) AS brand_cost,
  TRY_CAST(Gnrc_Tot_Clms AS DOUBLE) AS generic_claims, TRY_CAST(Gnrc_Tot_Drug_Cst AS DOUBLE) AS generic_cost,
  TRY_CAST(Othr_Tot_Clms AS DOUBLE) AS other_claims, TRY_CAST(Othr_Tot_Drug_Cst AS DOUBLE) AS other_cost
FROM read_csv('data/raw/mup_dpr_ry26_p04_v20_dy24_npi.csv', all_varchar = true)
WHERE Prscrbr_Ent_Cd = 'I';

-- Prescribers whose brand, generic and other cells are all published (not suppressed).
CREATE OR REPLACE VIEW prescriber_observed AS
SELECT * FROM stg_prescriber
WHERE brand_claims IS NOT NULL AND generic_claims IS NOT NULL AND other_claims IS NOT NULL AND claims >= 100;

-- 7. Validation of the name-based heuristic against CMS's official split
CREATE OR REPLACE VIEW a7_heuristic_validation AS
SELECT 'official: all prescribers, published cells over total claims (suppression lowers brand)' AS source,
       sum(brand_claims) / sum(claims) AS brand_claim_share, sum(brand_cost) / sum(drug_cost) AS brand_cost_share, count(*) AS prescribers
FROM stg_prescriber
UNION ALL
SELECT 'official: prescribers with no suppressed cell and >= 100 claims' AS source,
       sum(brand_claims) / sum(brand_claims + generic_claims + other_claims) AS brand_claim_share,
       sum(brand_cost) / sum(brand_cost + generic_cost + other_cost) AS brand_cost_share,
       count(*) AS prescribers
FROM prescriber_observed
UNION ALL
SELECT 'name heuristic on drug-level file', claims_share, spend_share, products FROM a1_brand_generic_mix WHERE product_type = 'Brand-labeled';

-- 8. Brand share by prescriber specialty (official split; specialties with >= 200 observed prescribers)
CREATE OR REPLACE VIEW a8_specialty AS
SELECT specialty, count(*) AS prescribers, sum(drug_cost) AS drug_cost, sum(claims) AS claims,
  sum(brand_cost) / sum(brand_cost + generic_cost + other_cost) AS brand_cost_share,
  sum(brand_claims) / sum(brand_claims + generic_claims + other_claims) AS brand_claim_share
FROM prescriber_observed GROUP BY specialty HAVING count(*) >= 200 ORDER BY brand_cost_share DESC;

-- 9. Brand share by rural/urban class (RUCA primary codes 1-10; metro 1-3, micropolitan 4-6, small town 7-9, rural 10)
CREATE OR REPLACE VIEW a9_rural_urban AS
SELECT CASE WHEN ruca BETWEEN 1 AND 3 THEN '1 Metropolitan' WHEN ruca BETWEEN 4 AND 6 THEN '2 Micropolitan'
            WHEN ruca BETWEEN 7 AND 9 THEN '3 Small town' WHEN ruca = 10 THEN '4 Rural' END AS area_class,
  count(*) AS prescribers, sum(claims) AS claims,
  sum(brand_claims) / sum(brand_claims + generic_claims + other_claims) AS brand_claim_share,
  sum(brand_cost) / sum(brand_cost + generic_cost + other_cost) AS brand_cost_share
FROM prescriber_observed WHERE ruca BETWEEN 1 AND 10 GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE VIEW v_prescriber_coverage AS
SELECT (SELECT count(*) FROM stg_prescriber) AS individual_prescribers,
       (SELECT count(*) FROM prescriber_observed) AS observed_prescribers,
       (SELECT sum(claims) FROM prescriber_observed) / (SELECT sum(claims) FROM stg_prescriber) AS observed_claim_coverage;
