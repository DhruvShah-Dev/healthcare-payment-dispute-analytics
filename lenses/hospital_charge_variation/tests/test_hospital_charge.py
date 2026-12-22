"""Invariant checks. Run from lenses/hospital_charge_variation/: python -m pytest tests -q"""
import json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not list((ROOT / "data/raw").glob("*.[cC][sS][vV]")), reason="run scripts/acquire.py first")


@pytest.fixture(scope="module")
def con():
    os.chdir(ROOT)
    c = duckdb.connect()
    c.execute((ROOT / "sql/01_models.sql").read_text(encoding="utf-8"))
    return c


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/source_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_grain_unique_hospital_drg_year(con):
    assert con.sql("SELECT count(*) FROM (SELECT yr, ccn, drg FROM stg_inp GROUP BY ALL HAVING count(*) > 1)").fetchone()[0] == 0


def test_published_row_counts(con):
    # row counts as published by the CMS API stats endpoint at download time
    assert con.sql("SELECT count(*) FROM stg_inp WHERE yr = 2024").fetchone()[0] == 145_879


def test_index_is_one_at_national_level(con):
    # discharge-weighted mean charge/payment index over all hospitals must equal 1 when no hospital is filtered out
    v = con.sql("""SELECT sum(i.discharges * i.avg_charge) / sum(i.discharges * r.nat_charge)
                   FROM stg_inp i JOIN drg_ref r USING (yr, drg) WHERE i.yr = 2024 AND i.discharges > 0 AND i.avg_charge > 0 AND i.avg_total_payment > 0""").fetchone()[0]
    assert abs(v - 1) < 1e-9


def test_charges_exceed_payments_and_spread_larger(con):
    r = con.sql("SELECT charge_index_p90_p10, payment_index_p90_p10, median_hospital_charge_to_payment FROM a1_national WHERE yr = 2024").fetchone()
    assert r[2] > 1 and r[0] > r[1] > 1


def test_drg_spread_percentiles_ordered(con):
    bad = con.sql("SELECT count(*) FROM a2_drg_spread WHERE NOT (charge_p10 <= charge_p50 AND charge_p50 <= charge_p90 AND pay_p10 <= pay_p50 AND pay_p50 <= pay_p90)").fetchone()[0]
    assert bad == 0 and con.sql("SELECT count(*) FROM a2_drg_spread").fetchone()[0] == 15


def test_state_minimum_hospitals(con):
    assert con.sql("SELECT min(hospitals) FROM a3_state").fetchone()[0] >= 10


def test_join_coverage_high(con):
    r = dict(con.sql("SELECT * FROM v_reconcile").fetchall())
    assert r["index_hospitals_matched_to_general_info"] / r["hospitals_with_index_2024"] > 0.98


def test_regression_runs_and_for_profit_positive(con):
    from build_analysis import fit
    d, m, rho = fit(con.sql("SELECT * FROM hosp_index_2024").df())
    assert m.params["C(ownership, Treatment('Non-profit'))[T.For-profit]"] > 0 and -1 <= rho.statistic <= 1
