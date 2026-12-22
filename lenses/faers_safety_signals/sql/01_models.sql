-- FAERS signal screening on the official 2024 quarterly ASCII files.
-- Case = one de-duplicated FAERS case (latest version per CASEID, withdrawn cases removed). A drug "case" = the drug is PRIMARY SUSPECT (role_cod = 'PS').
-- Requires the table study_drug(term, part_d_generic, spend) created by scripts/build_analysis.py from data/manifests/drug_list.json.

CREATE OR REPLACE VIEW raw_demo AS
SELECT primaryid, caseid, TRY_CAST(caseversion AS INTEGER) AS caseversion, TRY_CAST(fda_dt AS INTEGER) AS fda_dt, occr_country, sex, TRY_CAST(age AS DOUBLE) AS age, age_cod
FROM read_csv('data/interim/*/DEMO*.txt', delim = '$', quote = '', escape = '', header = true, all_varchar = true, null_padding = true, strict_mode = false);

CREATE OR REPLACE VIEW deleted_cases AS
SELECT DISTINCT trim(caseid) AS caseid FROM read_csv('data/interim/*/DELETE*.txt', delim = '$', header = false, all_varchar = true, names = ['caseid'])
WHERE trim(caseid) ~ '^[0-9]+$';

-- One row per case: highest case version, then latest FDA date, then largest primaryid.
CREATE OR REPLACE TABLE cases AS
SELECT primaryid, caseid, occr_country, sex, age, age_cod FROM raw_demo
WHERE caseid NOT IN (SELECT caseid FROM deleted_cases)
QUALIFY row_number() OVER (PARTITION BY caseid ORDER BY caseversion DESC NULLS LAST, fda_dt DESC NULLS LAST, primaryid DESC) = 1;

CREATE OR REPLACE TABLE case_terms AS
SELECT DISTINCT r.primaryid, r.pt AS term
FROM read_csv('data/interim/*/REAC*.txt', delim = '$', quote = '', escape = '', header = true, all_varchar = true, null_padding = true, strict_mode = false) r
JOIN cases c USING (primaryid) WHERE r.pt IS NOT NULL AND r.pt <> '';

CREATE OR REPLACE TABLE case_outcomes AS
SELECT o.primaryid, bool_or(o.outc_cod = 'DE') AS death, true AS serious
FROM read_csv('data/interim/*/OUTC*.txt', delim = '$', quote = '', escape = '', header = true, all_varchar = true, null_padding = true, strict_mode = false) o
JOIN cases c USING (primaryid) GROUP BY o.primaryid;

CREATE OR REPLACE TABLE ps_drug_rows AS
SELECT d.primaryid, upper(d.drugname) AS drugname, upper(d.prod_ai) AS prod_ai
FROM read_csv('data/interim/*/DRUG*.txt', delim = '$', quote = '', escape = '', header = true, all_varchar = true, null_padding = true, strict_mode = false) d
JOIN cases c USING (primaryid) WHERE d.role_cod = 'PS';

CREATE OR REPLACE TABLE drug_cases AS
SELECT DISTINCT s.term AS drug, p.primaryid
FROM ps_drug_rows p JOIN study_drug s ON p.prod_ai LIKE '%' || s.term || '%' OR p.drugname LIKE '%' || s.term || '%';

CREATE OR REPLACE VIEW totals AS SELECT count(*)::DOUBLE AS n_all FROM cases;
CREATE OR REPLACE VIEW term_totals AS SELECT term, count(*)::DOUBLE AS n_term FROM case_terms GROUP BY term;

CREATE OR REPLACE VIEW drug_totals AS
SELECT d.drug, count(*)::DOUBLE AS n_d, count(o.primaryid)::DOUBLE AS n_serious, count(*) FILTER (WHERE o.death)::DOUBLE AS n_death,
       count(*) FILTER (WHERE c.occr_country = 'US')::DOUBLE AS n_us
FROM drug_cases d JOIN cases c USING (primaryid) LEFT JOIN case_outcomes o USING (primaryid) GROUP BY d.drug;

CREATE OR REPLACE VIEW pairs AS
WITH a AS (SELECT d.drug, t.term, count(*)::DOUBLE AS a FROM drug_cases d JOIN case_terms t USING (primaryid) GROUP BY ALL)
SELECT a.drug, a.term, a.a, (dt.n_d - a.a) AS b, (tt.n_term - a.a) AS c, ((SELECT n_all FROM totals) - dt.n_d - (tt.n_term - a.a)) AS d, (SELECT n_all FROM totals) AS n_all, dt.n_d
FROM a JOIN drug_totals dt USING (drug) JOIN term_totals tt USING (term);

CREATE OR REPLACE VIEW stats AS
SELECT *, (a / (a + b)) / (c / (c + d)) AS prr,
  n_all * power(a * d - b * c, 2) / ((a + b) * (c + d) * (a + c) * (b + d)) AS chi2,
  (a * d) / (b * c) AS ror,
  exp(ln((a * d) / (b * c)) - 1.96 * sqrt(1 / a + 1 / b + 1 / c + 1 / d)) AS ror_lo,
  exp(ln((a * d) / (b * c)) + 1.96 * sqrt(1 / a + 1 / b + 1 / c + 1 / d)) AS ror_hi
FROM pairs WHERE a > 0 AND b > 0 AND c > 0 AND d > 0;

-- Terms about product use or reporting rather than a clinical event: tested, shown, not counted as clinical signals.
CREATE OR REPLACE VIEW nonspecific_terms AS
SELECT unnest(['Drug ineffective', 'Off label use', 'Death', 'Product use issue', 'Intentional product use issue', 'Product dose omission issue',
  'Inappropriate schedule of product administration', 'Wrong technique in product use process', 'No adverse event', 'Incorrect dose administered',
  'Exposure during pregnancy', 'Product dose omission in error', 'Intentional dose omission', 'Product storage error', 'Drug dose omission',
  'Accidental exposure to product', 'Drug interaction', 'Product quality issue', 'Device use issue', 'Condition aggravated', 'Disease progression',
  'Malignant neoplasm progression', 'Therapeutic response decreased', 'Treatment failure', 'Extra dose administered', 'Accidental overdose', 'Accidental underdose',
  'Underdose', 'Overdose', 'Product availability issue', 'Product distribution issue', 'Product dose omission', 'Product administration error', 'Inability to afford medication',
  'Treatment noncompliance', 'Incorrect route of product administration', 'Expired product administered', 'Product complaint', 'Prescribed overdose', 'Prescribed underdose', 'Surgery',
  'Device deployment issue', 'Device defective', 'Needle issue', 'Syringe issue', 'Product leakage', 'Device difficult to use', 'Expired device used', 'Incorrect disposal of product',
  'Circumstance or information capable of leading to medication error', 'Intercepted product administration error', 'Product tampering', 'Counterfeit product administered',
  'Drug dose titration not performed', 'Product use complaint', 'Device malfunction', 'Device issue', 'Device material issue', 'Product physical issue', 'Product packaging issue',
  'Medical procedure', 'Therapeutic product effect decreased', 'Poor quality device used', 'Needle issue', 'Device leakage', 'Product contamination', 'Product preparation error',
  'Product administered at inappropriate site', 'Wrong product administered', 'Product label confusion', 'Product complaint']) AS term;

CREATE OR REPLACE VIEW signals AS
SELECT s.*, lower(s.term) NOT IN (SELECT lower(term) FROM nonspecific_terms) AS clinical_term, (a >= 3 AND prr >= 2 AND chi2 >= 4) AS evans_signal
FROM stats s;

-- Terms flagged for many unrelated drugs point to reporting clusters rather than drug effects.
CREATE OR REPLACE VIEW cross_drug_terms AS
SELECT term, count(DISTINCT drug) AS flagged_drugs FROM signals WHERE evans_signal AND clinical_term GROUP BY term HAVING count(DISTINCT drug) >= 6;

CREATE OR REPLACE VIEW a1_drug_summary AS
SELECT t.drug, s.part_d_generic, s.spend / 1e9 AS part_d_spend_bn, t.n_d AS cases, t.n_serious / t.n_d AS serious_share, t.n_death / t.n_d AS death_share, t.n_us / t.n_d AS us_share,
  count(*) FILTER (WHERE g.clinical_term AND g.evans_signal AND g.term NOT IN (SELECT term FROM cross_drug_terms)) AS clinical_signal_terms,
  count(*) FILTER (WHERE g.clinical_term) AS clinical_terms_tested
FROM drug_totals t JOIN study_drug s ON s.term = t.drug LEFT JOIN signals g ON g.drug = t.drug GROUP BY ALL ORDER BY part_d_spend_bn DESC;

CREATE OR REPLACE VIEW a2_top_signals AS
SELECT drug, term, a AS cases_with_term, prr, ror, ror_lo, ror_hi, row_number() OVER (PARTITION BY drug ORDER BY prr DESC, a DESC) AS rk
FROM signals WHERE clinical_term AND evans_signal AND a >= 20 AND term NOT IN (SELECT term FROM cross_drug_terms) QUALIFY rk <= 5 ORDER BY drug, rk;

CREATE OR REPLACE VIEW v_reconcile AS
SELECT 'demo_rows_all_quarters' AS measure, (SELECT count(*) FROM raw_demo)::DOUBLE AS value
UNION ALL SELECT 'withdrawn_case_ids', (SELECT count(*) FROM deleted_cases)
UNION ALL SELECT 'cases_after_dedup_and_withdrawals', (SELECT count(*) FROM cases)
UNION ALL SELECT 'duplicate_caseids_after_dedup', (SELECT count(*) - count(DISTINCT caseid) FROM cases)
UNION ALL SELECT 'cases_with_reactions', (SELECT count(DISTINCT primaryid) FROM case_terms)
UNION ALL SELECT 'distinct_reaction_terms', (SELECT count(DISTINCT term) FROM case_terms)
UNION ALL SELECT 'study_drugs_with_ps_cases', (SELECT count(*) FROM drug_totals)
UNION ALL SELECT 'negative_2x2_cells', (SELECT count(*) FROM pairs WHERE a < 0 OR b < 0 OR c < 0 OR d < 0)
UNION ALL SELECT 'cross_drug_cluster_terms', (SELECT count(*) FROM cross_drug_terms);
