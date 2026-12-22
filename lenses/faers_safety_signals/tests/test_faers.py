"""Invariant and known-effect checks. Run from lenses/faers_safety_signals/: python -m pytest tests -q
Needs data/interim populated (scripts/acquire.py, then scripts/extract.py)."""
import glob, json, os, sys
from pathlib import Path
import duckdb, pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not glob.glob(str(ROOT / "data/interim/*/DEMO*.txt")), reason="run acquire.py and extract.py first")


@pytest.fixture(scope="module")
def con():
    from build_analysis import connect
    return connect()


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/source_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"]


def test_parsed_rows_equal_file_lines(con):
    lines = 0
    for f in glob.glob(str(ROOT / "data/interim/*/DEMO*.txt")):
        with open(f, "rb") as fh:
            lines += sum(1 for _ in fh) - 1
    assert con.sql("SELECT count(*) FROM raw_demo").fetchone()[0] == lines


def test_one_row_per_case_and_withdrawn_removed(con):
    assert con.sql("SELECT count(*) - count(DISTINCT caseid) FROM cases").fetchone()[0] == 0
    assert con.sql("SELECT count(*) FROM cases WHERE caseid IN (SELECT caseid FROM deleted_cases)").fetchone()[0] == 0


def test_latest_version_kept(con):
    # no kept case has a higher version available in the raw data
    bad = con.sql("""SELECT count(*) FROM cases c
        JOIN raw_demo kept ON kept.primaryid = c.primaryid
        JOIN raw_demo r ON r.caseid = c.caseid AND r.caseversion > kept.caseversion""").fetchone()[0]
    assert bad == 0


def test_2x2_cells_consistent(con):
    r = con.sql("SELECT count(*) FROM pairs WHERE a + b <> n_d OR a < 0 OR b < 0 OR c < 0 OR d < 0").fetchone()[0]
    assert r == 0
    assert con.sql("SELECT count(*) FROM pairs WHERE abs((a + b + c + d) - n_all) > 0.5").fetchone()[0] == 0


def test_only_primary_suspect_rows_used(con):
    # every drug case has at least one PS row matching the study term
    assert con.sql("SELECT count(*) FROM drug_cases WHERE primaryid NOT IN (SELECT primaryid FROM ps_drug_rows)").fetchone()[0] == 0


def test_prr_matches_hand_formula(con):
    a, b, c, d, prr = con.sql("SELECT a, b, c, d, prr FROM stats LIMIT 1").fetchone()
    assert abs(prr - (a / (a + b)) / (c / (c + d))) < 1e-9


@pytest.mark.parametrize("drug,fragments", [
    ("APIXABAN", ["haemorrhage", "haematoma"]), ("RIVAROXABAN", ["haemorrhage", "melaena"]),
    ("EMPAGLIFLOZIN", ["ketoacidosis", "fournier"]), ("DAPAGLIFLOZIN", ["ketosis", "balanoposthitis", "ketoacidosis"]),
    ("DULAGLUTIDE", ["gastric emptying", "ileus"]), ("PALIPERIDONE", ["prolactin", "galactorrhoea"])])
def test_known_effects_recovered(con, drug, fragments):
    terms = [r[0].lower() for r in con.execute("SELECT term FROM signals WHERE drug = ? AND evans_signal AND clinical_term AND a >= 3", [drug]).fetchall()]
    assert any(f in t for t in terms for f in fragments), f"{drug}: none of {fragments} flagged"


def test_cross_drug_cluster_terms_excluded_from_headline(con):
    leaked = con.sql("SELECT count(*) FROM a2_top_signals WHERE term IN (SELECT term FROM cross_drug_terms)").fetchone()[0]
    assert leaked == 0
