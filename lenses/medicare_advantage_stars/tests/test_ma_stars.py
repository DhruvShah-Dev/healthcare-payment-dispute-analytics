"""Invariant checks. Run from lenses/medicare_advantage_stars/: python -m pytest tests -q  (after scripts/extract.py)"""
import json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / "data/interim/stars_summary.csv").exists(), reason="run acquire.py and extract.py first")


@pytest.fixture(scope="module")
def con():
    os.chdir(ROOT)
    c = duckdb.connect()
    c.execute((ROOT / "sql/01_models.sql").read_text(encoding="utf-8"))
    return c


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/source_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_grain_one_row_per_contract_year(con):
    r = dict(con.sql("SELECT * FROM v_reconcile").fetchall())
    assert r["duplicate_contract_year_stars"] == 0 and r["duplicate_contract_year_enroll"] == 0


def test_all_four_star_years_and_three_enrollment_years_loaded(con):
    assert [r[0] for r in con.sql("SELECT DISTINCT star_year FROM stg_stars ORDER BY 1").fetchall()] == [2024, 2025, 2026, 2027]
    assert [r[0] for r in con.sql("SELECT DISTINCT enroll_year FROM stg_enroll ORDER BY 1").fetchall()] == [2024, 2025, 2026]


def test_ratings_are_half_star_steps_in_range(con):
    bad = con.sql("SELECT count(*) FROM stg_stars WHERE ma_rating IS NOT NULL AND (ma_rating < 1 OR ma_rating > 5 OR (ma_rating * 2) % 1 <> 0)").fetchone()[0]
    assert bad == 0


def test_pdp_contracts_have_no_ma_rating(con):
    assert con.sql("SELECT count(*) FROM stg_stars WHERE org_type LIKE '%PDP%' AND ma_rating IS NOT NULL").fetchone()[0] == 0


def test_suppressed_enrollment_is_null_not_zero(con):
    assert con.sql("SELECT count(*) FROM stg_enroll WHERE suppressed AND enrollment IS NOT NULL").fetchone()[0] == 0


def test_distribution_shares_sum_to_one(con):
    for y, s in con.sql("SELECT star_year, sum(contract_share) FROM a1_distribution GROUP BY 1").fetchall():
        assert abs(s - 1) < 1e-9
    for y, s in con.sql("SELECT star_year, sum(enrollment_share) FROM a1_distribution WHERE star_year >= 2025 GROUP BY 1").fetchall():
        assert abs(s - 1) < 1e-9


def test_transitions_partition(con):
    bad = con.sql("SELECT count(*) FROM a3_transitions WHERE improved + unchanged + declined <> contracts_rated_both").fetchone()[0]
    assert bad == 0


def test_cohort_uses_correct_enrollment_months(con):
    # base enrollment must be October of the year before the star year
    n = con.sql("""SELECT count(*) FROM cohort c JOIN stg_enroll b ON b.contract = c.contract AND b.enroll_year = c.star_year - 1
                   WHERE abs(b.enrollment - c.base_enrollment) > 0.5""").fetchone()[0]
    assert n == 0 and con.sql("SELECT min(base_enrollment) FROM cohort").fetchone()[0] >= 1000


def test_hhi_and_shares_valid(con):
    r = con.sql("SELECT top3_share, top5_share, hhi_0_to_1 FROM a4b_concentration").fetchone()
    assert 0 < r[0] <= r[1] <= 1 and 0 < r[2] < 1


def test_models_run(con):
    from build_analysis import fit
    d, d2, m1, m2 = fit(con.sql("SELECT * FROM cohort").df())
    assert len(d) > 500 and len(d2) > 500 and m1.nobs == len(d)
