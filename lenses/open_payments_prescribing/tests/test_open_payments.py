"""Invariant checks. Run from lenses/open_payments_prescribing/: python -m pytest tests -q  (loads ~4.7 GB of CSV; about 2 minutes)"""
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


def test_payment_totals_reconcile_across_levels(con):
    a = con.sql("SELECT sum(amount) FROM stg_op").fetchone()[0]
    b = con.sql("SELECT sum(total_usd) FROM op_npi").fetchone()[0]
    c = con.sql("SELECT sum(usd) FROM a1_by_nature").fetchone()[0]
    assert abs(a - b) < 1 and abs(a - c) < 1


def test_filters_applied(con):
    assert con.sql("SELECT count(*) FROM stg_op WHERE amount <= 0 OR npi IS NULL OR npi = ''").fetchone()[0] == 0


def test_one_row_per_prescriber(con):
    n, d = con.sql("SELECT count(*), count(DISTINCT npi) FROM prescriber").fetchone()
    assert n == d
    n, d = con.sql("SELECT count(*), count(DISTINCT npi) FROM model_npi").fetchone()
    assert n == d


def test_non_covered_types_excluded(con):
    assert con.sql("SELECT count(*) FROM prescriber WHERE specialty IN ('Pharmacist', 'Naturopath')").fetchone()[0] == 0


def test_tiers_partition_model_population(con):
    assert con.sql("SELECT sum(prescribers) FROM a3_tiers").fetchone()[0] == con.sql("SELECT count(*) FROM model_npi").fetchone()[0]
    assert con.sql("SELECT count(*) FROM model_npi WHERE payments_usd = 0 AND payment_tier <> '0 None'").fetchone()[0] == 0
    assert con.sql("SELECT count(*) FROM model_npi WHERE payments_usd >= 10000 AND payment_tier <> '4 $10,000+'").fetchone()[0] == 0


def test_shares_in_unit_interval(con):
    assert con.sql("SELECT count(*) FROM model_npi WHERE brand_claim_share NOT BETWEEN 0 AND 1 OR brand_cost_share NOT BETWEEN 0 AND 1").fetchone()[0] == 0


def test_nonphysician_practitioners_are_paid_in_data(con):
    # guards against the earlier bug: NPs/PAs looked unpaid when only physician-type recipients were loaded
    share = con.sql("SELECT avg((payments_usd > 0)::INT) FROM model_npi WHERE specialty = 'Nurse Practitioner'").fetchone()[0]
    assert share > 0.4


def test_concentration_shares_ordered(con):
    r = con.sql("SELECT top1pct_share, top10pct_share FROM a2_concentration").fetchone()
    assert 0 < r[0] < r[1] <= 1


def test_model_runs_and_sign(con):
    from build_analysis import fit
    d, mods = fit(con.sql("SELECT * FROM model_npi").df())
    key = "C(tier, Treatment('None'))[T.$10,000+]"
    assert mods["brand_claim_share"].params[key] > 0
