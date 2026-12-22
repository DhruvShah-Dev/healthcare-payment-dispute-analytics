"""Invariant checks. Run from lenses/nursing_home_quality/: python -m pytest tests -q"""
import json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not list((ROOT / "data/raw").glob("*.csv")), reason="run scripts/acquire.py first")


@pytest.fixture(scope="module")
def con():
    os.chdir(ROOT)
    c = duckdb.connect()
    c.execute((ROOT / "sql/01_models.sql").read_text(encoding="utf-8"))
    return c


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/source_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_facility_grain_unique_ccn(con):
    n, d = con.sql("SELECT count(*), count(DISTINCT ccn) FROM stg_facility").fetchone()
    assert n == d


def test_ownership_groups_partition_facilities(con):
    assert con.sql("SELECT sum(facilities) FROM a1_ownership").fetchone()[0] == con.sql("SELECT count(*) FROM stg_facility WHERE ownership IS NOT NULL").fetchone()[0]
    assert con.sql("SELECT count(*) FROM stg_facility WHERE ownership IS NULL").fetchone()[0] == 0


def test_quintiles_balanced_and_monotone_ranges(con):
    rows = con.sql("SELECT facilities, hprd_min, hprd_max FROM a2_staffing_quintiles ORDER BY staffing_quintile").fetchall()
    assert len(rows) == 5 and max(r[0] for r in rows) - min(r[0] for r in rows) <= 1
    assert all(rows[i][2] <= rows[i + 1][1] + 1e-9 for i in range(4))


def test_fines_reconcile_between_files(con):
    r = dict(con.sql("SELECT * FROM v_reconcile").fetchall())
    assert abs(r["facility_fines_usd_sum"] - r["penalty_file_fines_usd_sum"]) < 1
    assert r["facility_n_fines_sum"] == r["penalty_file_fine_records"]
    assert r["penalty_ccns_missing_from_facility_file"] == 0


def test_severity_codes_known(con):
    codes = {r[0] for r in con.sql("SELECT DISTINCT scope_severity FROM stg_citation").fetchall()}
    assert codes <= set("ABCDEFGHIJKL")


def test_ij_subset_of_harm(con):
    assert con.sql("SELECT count(*) FROM stg_citation WHERE immediate_jeopardy AND NOT actual_harm_or_worse").fetchone()[0] == 0


def test_shares_within_unit_interval(con):
    bad = con.sql("SELECT count(*) FROM a4_citation_categories WHERE share_harm_or_worse NOT BETWEEN 0 AND 1 OR share_immediate_jeopardy > share_harm_or_worse").fetchone()[0]
    assert bad == 0


def test_staffing_negatively_associated_with_score(con):
    from build_analysis import fit_models
    m = fit_models(con.sql("SELECT * FROM stg_facility").df())
    assert m["rho"] < 0 and m["ols"].params["hprd_half_hour"] < 0
