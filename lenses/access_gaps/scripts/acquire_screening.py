"""Download the extra sources for the colorectal screening opportunity map (CDC PLACES and HPSA come from acquire.py)."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "screening_manifest.json"
RAW = ROOT / "data" / "raw"
CENSUS, HRSA, CMS = "U.S. Census Bureau", "Health Resources and Services Administration", "Centers for Medicare & Medicaid Services"
CMS_PAGE = "https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners"
PROV_SVC_API = "https://data.cms.gov/data-api/v1/dataset/92396110-2aed-4d63-a6a2-5d6207d46a29/data"
STOOL_TESTS = ["81528", "82274", "G0328", "82270"]
API_LIMIT = 5000

SOURCES = [
    ("census_county_agesex_v2024", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/cc-est2024-agesex-all.csv",
     "census_cc_est2024_agesex_all.csv", CENSUS, "https://www.census.gov/data/tables/time-series/demo/popest/2020s-counties-detail.html",
     "Vintage 2024 county estimates; the 2023-07-01 estimate is used", "csv"),
    ("census_zcta_county_2020", "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt",
     "census_zcta520_county20.txt", CENSUS, "https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html",
     "2020 ZCTA to county land-area overlap", "csv"),
    ("hrsa_ahrf_county_cy2024", "https://data.hrsa.gov/DataDownload/AHRF/AHRF_COUNTY_DATA_CY2024_CSV.zip",
     "hrsa_ahrf_county_cy2024.zip", HRSA, "https://data.hrsa.gov/data/download?data=AHRF", "AHRF 2025-2026 (CY2024) county release", "zip"),
    ("cms_physician_by_provider_2024", "https://data.cms.gov/sites/default/files/2026-05/7323ba02-52e7-4a86-b2ce-ad210c25d9aa/MUP_PHY_R26_P05_V10_D24_Prov.csv",
     "cms_physician_by_provider_2024.csv", CMS, CMS_PAGE + "/medicare-physician-other-practitioners-by-provider", "Calendar year 2024, one row per rendering NPI", "csv"),
] + [
    (f"cms_provider_service_2024_{c}", f"{PROV_SVC_API}?filter[HCPCS_Cd]={c}&size={API_LIMIT}", f"cms_provider_service_2024_{c}.json",
     CMS, CMS_PAGE + "/medicare-physician-other-practitioners-by-provider-and-service", f"Calendar year 2024, HCPCS {c}, by rendering NPI", "json")
    for c in STOOL_TESTS
]

if __name__ == "__main__":
    for sid, url, fname, pub, landing, period, kind in SOURCES:
        rec = fetch(sid, url, RAW / fname, MANIFEST, publisher=pub, landing_url=landing, period=period, kind=kind)
        if kind == "json" and len(json.loads((RAW / fname).read_text(encoding="utf-8"))) >= API_LIMIT:
            raise SystemExit(f"{sid}: hit the {API_LIMIT}-row API limit; the extract is truncated")
        print(sid, rec["bytes"], rec["sha256"][:12], flush=True)
