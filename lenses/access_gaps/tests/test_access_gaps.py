"""Invariant checks. Run from lenses/access_gaps/: python -m pytest tests -q  (after scripts/normalize_hpsa.py)"""
import json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / "data/interim/hpsa_primary_care.csv").exists(), reason="run acquire.py and normalize_hpsa.py first")


@pytest.fixture(scope="module")
def con():
    os.chdir(ROOT)
    c = duckdb.connect()
    c.execute((ROOT / "sql/01_models.sql").read_text(encoding="utf-8"))
    return c


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/source_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_normalizer_preserves_row_count(con):
    import csv
    with (ROOT / "data/raw/hrsa_hpsa_primary_care_detail.csv").open(encoding="utf-8-sig", newline="") as f:
        raw_rows = sum(1 for _ in csv.reader(f)) - 1
    assert con.sql("SELECT count(*) FROM stg_hpsa").fetchone()[0] == raw_rows == 81_289


def test_county_grain_unique(con):
    n, d = con.sql("SELECT count(*), count(DISTINCT fips) FROM stg_county").fetchone()
    assert n == d == 3143


def test_county_hpsa_one_row_per_county(con):
    n, d = con.sql("SELECT count(*), count(DISTINCT fips) FROM county_hpsa").fetchone()
    assert n == d


def test_whole_county_is_subset_of_area_hpsa(con):
    assert con.sql("SELECT count(*) FROM county_model WHERE whole_county_hpsa AND NOT has_area_hpsa").fetchone()[0] == 0


def test_burden_quartiles_balanced(con):
    sizes = [r[0] for r in con.sql("SELECT counties FROM a3_burden_quartiles").fetchall()]
    assert len(sizes) == 4 and max(sizes) - min(sizes) <= 1


def test_burden_index_standardized(con):
    # mean of z-score averages is ~0 over the full modelled set
    assert abs(con.sql("SELECT avg(burden_index) FROM county_model").fetchone()[0]) < 0.05


def test_shortage_constant_within_hpsa(con):
    bad = con.sql("SELECT count(*) FROM (SELECT hpsa_id FROM stg_hpsa WHERE status = 'Designated' GROUP BY 1 HAVING count(DISTINCT shortage_fte) > 1)").fetchone()[0]
    assert bad == 0


def test_unmatched_hpsa_are_territories_except_few(con):
    r = dict(con.sql("SELECT * FROM v_reconcile").fetchall())
    assert r["hpsa_unmatched_outside_territories"] <= 5 and r["hpsa_rows_missing_fips"] == 0


def test_models_run(con):
    from build_analysis import fit
    d, m, tests = fit(con.sql("SELECT * FROM county_model").df())
    assert len(tests) == 11 and all(0 <= p <= 1 for p in tests.values())
