-- Medicare Advantage stars lens. Grain: stg_stars = one row per contract x star year; stg_enroll = one row per contract x October.
-- Star year Y is published in October of Y-1 and applies to plan year Y, so it is paired with enrollment in October Y-1 (baseline) and October Y (follow-up).

CREATE OR REPLACE VIEW stg_stars AS
SELECT TRY_CAST(star_year AS INTEGER) AS star_year, contract, org_type, marketing_name, parent_org, snp = 'Yes' AS snp,
  TRY_CAST(overall AS DOUBLE) AS overall, TRY_CAST(part_c AS DOUBLE) AS part_c, TRY_CAST(part_d AS DOUBLE) AS part_d,
  -- Rating used to describe a Medicare Advantage contract: Overall for MA-PD, Part C for MA-only; PDP-only contracts have no MA rating.
  CASE WHEN org_type LIKE '%PDP%' THEN NULL ELSE COALESCE(TRY_CAST(overall AS DOUBLE), TRY_CAST(part_c AS DOUBLE)) END AS ma_rating,
  CASE WHEN org_type LIKE '%PDP%' THEN 'PDP (no MA rating)' WHEN COALESCE(TRY_CAST(overall AS DOUBLE), TRY_CAST(part_c AS DOUBLE)) IS NOT NULL THEN 'Rated'
       WHEN overall = 'Plan too new to be measured' OR part_c = 'Plan too new to be measured' THEN 'Too new' WHEN overall = 'Plan too small to be measured' THEN 'Too small'
       WHEN overall = 'Not enough data available' OR part_c = 'Not enough data available' THEN 'Not enough data' ELSE 'Not applicable / other' END AS rating_status
FROM read_csv('data/interim/stars_summary.csv', all_varchar = true);

CREATE OR REPLACE VIEW stg_enroll AS
SELECT TRY_CAST(enroll_year AS INTEGER) AS enroll_year, contract, org_type, plan_type, parent_org, TRY_CAST(enrollment AS DOUBLE) AS enrollment,
       enrollment = '*' AS suppressed
FROM read_csv('data/interim/enrollment_october.csv', all_varchar = true);

CREATE OR REPLACE VIEW star_bucket AS
SELECT *, CASE WHEN ma_rating IS NULL THEN NULL WHEN ma_rating <= 2.5 THEN '1 2.5 or below' WHEN ma_rating = 3 THEN '2 3.0' WHEN ma_rating = 3.5 THEN '3 3.5'
               WHEN ma_rating = 4 THEN '4 4.0' ELSE '5 4.5-5.0' END AS bucket
FROM stg_stars;

-- 1. Distribution of Medicare Advantage ratings, with enrollment at publication (October of Y-1; October 2023 enrollment is not loaded, so 2024 shows contracts only)
CREATE OR REPLACE VIEW a1_distribution AS
SELECT s.star_year, s.bucket, count(*) AS contracts, sum(e.enrollment) AS enrollment,
  sum(e.enrollment) / sum(sum(e.enrollment)) OVER (PARTITION BY s.star_year) AS enrollment_share,
  count(*)::DOUBLE / sum(count(*)) OVER (PARTITION BY s.star_year) AS contract_share
FROM star_bucket s LEFT JOIN stg_enroll e ON e.contract = s.contract AND e.enroll_year = s.star_year - 1
WHERE s.bucket IS NOT NULL GROUP BY s.star_year, s.bucket ORDER BY 1, 2;

CREATE OR REPLACE VIEW a1b_headline AS
SELECT s.star_year, count(*) AS rated_contracts, sum(e.enrollment) AS rated_enrollment,
  sum(e.enrollment) FILTER (WHERE s.ma_rating >= 4) / sum(e.enrollment) AS enrollment_share_4plus,
  count(*) FILTER (WHERE s.ma_rating >= 4)::DOUBLE / count(*) AS contract_share_4plus,
  sum(e.enrollment * s.ma_rating) / sum(e.enrollment) AS enrollment_weighted_rating, avg(s.ma_rating) AS mean_contract_rating
FROM stg_stars s LEFT JOIN stg_enroll e ON e.contract = s.contract AND e.enroll_year = s.star_year - 1
WHERE s.ma_rating IS NOT NULL GROUP BY 1 ORDER BY 1;

-- 2. Cohorts: stars Y with enrollment October Y-1 (base) and October Y (follow-up); star-year 2025 and 2026 only
CREATE OR REPLACE VIEW cohort AS
SELECT s.star_year, s.contract, s.parent_org, s.org_type, s.snp, s.ma_rating, s.bucket, b.enrollment AS base_enrollment, f.enrollment AS follow_enrollment,
  f.contract IS NULL AS exited, ln(f.enrollment / b.enrollment) AS growth,
  s.ma_rating - p.ma_rating AS rating_change
FROM star_bucket s
JOIN stg_enroll b ON b.contract = s.contract AND b.enroll_year = s.star_year - 1
LEFT JOIN stg_enroll f ON f.contract = s.contract AND f.enroll_year = s.star_year
LEFT JOIN stg_stars p ON p.contract = s.contract AND p.star_year = s.star_year - 1
WHERE s.star_year IN (2025, 2026) AND s.bucket IS NOT NULL AND b.enrollment >= 1000;

CREATE OR REPLACE VIEW a2_growth_by_rating AS
SELECT star_year, bucket, count(*) AS contracts, count(*) FILTER (WHERE exited) AS exited_contracts, sum(base_enrollment) AS base_enrollment,
  sum(follow_enrollment) FILTER (WHERE NOT exited) / sum(base_enrollment) FILTER (WHERE NOT exited) - 1 AS pooled_growth_continuing,
  median(growth) FILTER (WHERE NOT exited AND follow_enrollment >= 1000) AS median_log_growth
FROM cohort GROUP BY 1, 2 ORDER BY 1, 2;

-- 3. Rating transitions between consecutive star years for contracts rated in both
CREATE OR REPLACE VIEW a3_transitions AS
SELECT a.star_year AS from_year, count(*) AS contracts_rated_both,
  count(*) FILTER (WHERE b.ma_rating > a.ma_rating) AS improved, count(*) FILTER (WHERE b.ma_rating = a.ma_rating) AS unchanged, count(*) FILTER (WHERE b.ma_rating < a.ma_rating) AS declined,
  count(*) FILTER (WHERE a.ma_rating >= 4 AND b.ma_rating < 4) AS fell_below_4, count(*) FILTER (WHERE a.ma_rating < 4 AND b.ma_rating >= 4) AS rose_to_4plus,
  avg(b.ma_rating - a.ma_rating) AS mean_change
FROM stg_stars a JOIN stg_stars b ON a.contract = b.contract AND b.star_year = a.star_year + 1
WHERE a.ma_rating IS NOT NULL AND b.ma_rating IS NOT NULL GROUP BY 1 ORDER BY 1;

-- 4. Parent organizations: October 2026 enrollment in rated MA contracts with 2027 stars
CREATE OR REPLACE VIEW a4_parents AS
SELECT s.parent_org, count(*) AS rated_contracts, sum(e.enrollment) AS enrollment,
  sum(e.enrollment) / sum(sum(e.enrollment)) OVER () AS enrollment_share,
  sum(e.enrollment * s.ma_rating) / sum(e.enrollment) AS enrollment_weighted_rating,
  sum(e.enrollment) FILTER (WHERE s.ma_rating >= 4) / sum(e.enrollment) AS share_enrollment_4plus
FROM stg_stars s JOIN stg_enroll e ON e.contract = s.contract AND e.enroll_year = 2026
WHERE s.star_year = 2027 AND s.ma_rating IS NOT NULL AND e.enrollment IS NOT NULL GROUP BY s.parent_org ORDER BY enrollment DESC;

CREATE OR REPLACE VIEW a4b_concentration AS
WITH p AS (SELECT enrollment, row_number() OVER (ORDER BY enrollment DESC) AS rk, sum(enrollment) OVER () AS tot FROM a4_parents)
SELECT count(*) AS parents, sum(enrollment) AS enrollment, sum(enrollment) FILTER (WHERE rk <= 3) / max(tot) AS top3_share, sum(enrollment) FILTER (WHERE rk <= 5) / max(tot) AS top5_share,
       sum(power(enrollment / tot, 2)) AS hhi_0_to_1
FROM p;

CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'stars_rows_2027' AS measure, count(*)::DOUBLE AS value FROM stg_stars WHERE star_year = 2027
UNION ALL SELECT 'stars_2027_ma_contracts_rated', count(*) FROM stg_stars WHERE star_year = 2027 AND ma_rating IS NOT NULL
UNION ALL SELECT 'enrollment_rows_2026', count(*) FROM stg_enroll WHERE enroll_year = 2026
UNION ALL SELECT 'enrollment_suppressed_rows_2026', count(*) FILTER (WHERE suppressed) FROM stg_enroll WHERE enroll_year = 2026
UNION ALL SELECT 'rated_2027_without_oct2026_enrollment', count(*) FROM stg_stars s WHERE s.star_year = 2027 AND s.ma_rating IS NOT NULL AND NOT EXISTS (SELECT 1 FROM stg_enroll e WHERE e.contract = s.contract AND e.enroll_year = 2026)
UNION ALL SELECT 'cohort_2025_contracts', count(*) FROM cohort WHERE star_year = 2025
UNION ALL SELECT 'cohort_2026_contracts', count(*) FROM cohort WHERE star_year = 2026
UNION ALL SELECT 'cohort_exited_2025', count(*) FILTER (WHERE exited) FROM cohort WHERE star_year = 2025
UNION ALL SELECT 'cohort_exited_2026', count(*) FILTER (WHERE exited) FROM cohort WHERE star_year = 2026
UNION ALL SELECT 'duplicate_contract_year_stars', (SELECT count(*) FROM (SELECT star_year, contract FROM stg_stars GROUP BY 1, 2 HAVING count(*) > 1))
UNION ALL SELECT 'duplicate_contract_year_enroll', (SELECT count(*) FROM (SELECT enroll_year, contract FROM stg_enroll GROUP BY 1, 2 HAVING count(*) > 1));
