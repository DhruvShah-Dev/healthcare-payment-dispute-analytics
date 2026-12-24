"""Checks for the screening opportunity map. Run from lenses/access_gaps/: python -m pytest tests -q"""
import csv, io, json, sys, zipfile
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
sys.path.insert(0, str(ROOT / "scripts"))
from download import sha256_file  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / "data/interim/ahrf_primary_care.csv").exists(), reason="run acquire_screening.py and normalize_ahrf.py first")


@pytest.fixture(scope="module")
def con():
    from build_screening import connect
    return connect()


def one(con, q):
    return con.sql(q).fetchone()


def test_hashes_match_manifest():
    for s in json.loads((ROOT / "data/manifests/screening_manifest.json").read_text())["sources"]:
        assert sha256_file(ROOT / s["local_path"]) == s["sha256"], s["source_id"]


def test_every_places_county_is_ranked_once(con):
    assert one(con, "SELECT count(*), count(DISTINCT fips) FROM screening_county") == (3143, 3143)
    assert one(con, "SELECT count(DISTINCT county || state) FROM screening_county")[0] == 3143
    assert one(con, "SELECT count(*) FROM screening_county WHERE unscreened IS NULL OR adult_pcps IS NULL OR adult_pcps < 0 OR segment IS NULL OR map_x IS NULL")[0] == 0


def test_one_county_recomputed_from_raw_files(con):
    fips = "48201"  # Harris, TX, recomputed in plain Python from the untouched downloads
    with (ROOT / "data/raw/census_cc_est2024_agesex_all.csv").open(encoding="latin-1") as f:
        a = next(r for r in csv.DictReader(f) if r["STATE"] + r["COUNTY"] == fips and r["YEAR"] == "5")
    with (ROOT / "data/raw/places_county_2025.csv").open(encoding="utf-8-sig") as f:
        rate = float(next(r for r in csv.DictReader(f) if r["countyfips"] == fips)["colon_screen_crudeprev"])
    pop = sum(int(a[f"AGE{b}_TOT"]) for b in (4549, 5054, 5559, 6064, 6569, 7074)) + int(a["AGE7579_TOT"]) / 5
    with zipfile.ZipFile(ROOT / "data/raw/hrsa_ahrf_county_cy2024.zip") as z:
        with z.open(next(n for n in z.namelist() if n.endswith("ahrfcy2024_hp.csv"))) as raw:
            r = csv.reader(io.TextIOWrapper(raw, encoding="latin-1")); h = [x.strip() for x in next(r)]
            row = next(x for x in r if x[h.index("fips_st_cnty")].strip().zfill(5) == fips)
    pcps = int(row[h.index("md_do_pcp_ofc_24_nr")]) - int(row[h.index("md_do_pcp_ped_ofc_24_nr")])
    got = one(con, f"SELECT unscreened, adult_pcps FROM screening_county WHERE fips = '{fips}'")
    assert got[0] == pytest.approx(pop * (1 - rate / 100)) and got[1] == pcps


def test_interval_brackets_estimate(con):
    assert one(con, "SELECT count(*) FROM screening_county WHERE NOT (unscreened_low <= unscreened AND unscreened <= unscreened_high)")[0] == 0


def test_total_is_close_to_cdc_survey_estimate(con):
    # CDC, 2022 BRFSS: 61.4% of adults 45-75 up to date, about 69.4M people, so about 43.6M not up to date
    assert one(con, "SELECT unscreened FROM s1_national")[0] == pytest.approx(69.4e6 / 0.614 * 0.386, rel=0.05)


def test_counties_without_physicians_are_flagged_not_dropped(con):
    n, high, null = one(con, "SELECT count(*), count(*) FILTER (WHERE high_load), count(*) FILTER (WHERE unscreened_per_pcp IS NULL) FROM screening_county WHERE adult_pcps = 0")
    assert n == high == null > 0


def test_segments_partition_counties(con):
    assert one(con, "SELECT sum(counties), count(*) FROM s2_segments") == (3143, 4)


def test_report_leads_with_the_2022_limit(con):
    from build_screening import report
    text = report(con)
    assert "rates are from 2022" in text.split("## The answer")[0]
    assert "performed" in text


def test_lab_trap_is_visible_and_claims_stay_out_of_the_ranking(con):
    share = dict(con.sql("SELECT hcpcs, lab_share FROM s5_stool_test_billers").fetchall())
    assert share["81528"] > 0.99 and share["82274"] > 0.5
    sql = (ROOT / "sql/02_screening_opportunity.sql").read_text(encoding="utf-8")
    ranking = sql[sql.index("TABLE screening_county AS"):sql.index("VIEW s1_national")]
    assert "provider_service" not in ranking and "Tot_Srvcs" not in ranking


def test_connecticut_ranked_but_zip_view_blank(con):
    assert one(con, "SELECT count(*), count(cms_adult_pc_physicians) FROM screening_county WHERE state = 'CT'") == (9, 0)


def test_cms_physicians_reconcile(con):
    r = dict(con.sql("SELECT * FROM s7_reconcile").fetchall())
    parts = r["cms_physicians_placed_in_a_county"] + r["cms_physicians_unplaced_connecticut"] + r["cms_physicians_unplaced_other"]
    assert parts == r["cms_adult_pc_physicians"] and r["cms_physicians_placed_in_a_county"] / parts > 0.95
