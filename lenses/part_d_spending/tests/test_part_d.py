"""Invariant checks for the Part D lens. Run from lenses/part_d_spending/: python -m pytest tests -q"""
import json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / "data/raw").exists() or not any((ROOT / "data/raw").glob("*.csv")),
                                reason="raw CMS files not downloaded; run scripts/acquire.py")


@pytest.fixture(scope="module")
def con():
    os.chdir(ROOT)
    c = duckdb.connect()
    c.execute("SET VARIABLE min_claims = 10000")
    c.execute((ROOT / "sql/01_models.sql").read_text(encoding="utf-8"))
    return c


def test_raw_hashes_match_manifest():
    m = json.loads((ROOT / "data/manifests/source_manifest.json").read_text())
    for s in m["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_no_duplicate_drug_grain(con):
    n, d = con.sql("SELECT count(*), count(DISTINCT brand_name || '|' || generic_name) FROM stg_drug").fetchone()
    assert n == d == 3625 or n == d  # grain: one Overall row per brand/generic pair


def test_mix_partitions_total(con):
    total = con.sql("SELECT sum(spend_2024) FROM stg_drug WHERE spend_2024 > 0").fetchone()[0]
    parts = con.sql("SELECT sum(spend_2024) FROM a1_brand_generic_mix").fetchone()[0]
    assert abs(total - parts) < 1
    assert abs(con.sql("SELECT sum(spend_share) FROM a1_brand_generic_mix").fetchone()[0] - 1) < 1e-9


def test_generic_share_of_claims_plausible(con):
    share = con.sql("SELECT claims_share FROM a1_brand_generic_mix WHERE product_type='Generic-labeled'").fetchone()[0]
    assert 0.80 < share < 0.95


@pytest.mark.parametrize("brand,generic,expected", [
    ("Levothyroxine Sodium*", "Levothyroxine Sodium", True), ("Metformin HCl ER", "Metformin HCl", True),
    ("Butalbital-Acetaminophen-Caffe", "Butalb/Acetaminophen/Caffeine", True),
    ("Eliquis", "Apixaban", False), ("Ozempic", "Semaglutide", False), ("Lantus Solostar", "Insulin Glargine,Hum.Rec.Anlog", False)])
def test_generic_rule(con, brand, generic, expected):
    assert con.execute("SELECT is_generic(?, ?)", [brand, generic]).fetchone()[0] is expected


def test_conservative_gap_never_exceeds_either_basis(con):
    bad = con.sql("""SELECT count(*) FROM a4_generic_gap WHERE gross_gap_conservative >
        least(gross_gap_per_claim_basis, gross_gap_per_unit_basis) + 1e-6 OR gross_gap_conservative < 0""").fetchone()[0]
    assert bad == 0


def test_state_cost_does_not_exceed_national(con):
    r = dict(con.sql("SELECT * FROM v_reconcile").fetchall())
    assert r["geo_state_level_drug_cost_total"] <= r["geo_national_drug_cost_total"] * 1.0001


def test_fifty_states_plus_dc(con):
    assert con.sql("SELECT count(*) FROM a6_state_profile").fetchone()[0] == 51


def test_heuristic_close_to_official_split(con):
    rows = con.sql("SELECT source, brand_claim_share, brand_cost_share FROM a7_heuristic_validation").fetchall()
    heur = next(r for r in rows if r[0].startswith("name heuristic"))
    obs = next(r for r in rows if "no suppressed cell" in r[0])
    assert abs(heur[2] - obs[2]) < 0.03     # cost share within 3 points
    assert abs(heur[1] - obs[1]) < 0.05     # claim share within 5 points


def test_prescriber_cells_not_zero_filled(con):
    # suppressed brand cells must be NULL, not 0
    n_null = con.sql("SELECT count(*) FROM stg_prescriber WHERE brand_claims IS NULL").fetchone()[0]
    assert n_null > 100_000
