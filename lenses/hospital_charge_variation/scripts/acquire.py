"""Download CMS Medicare Inpatient by Provider and Service (2023, 2024) and Hospital General Information."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
LANDING_INP = "https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals/medicare-inpatient-hospitals-by-provider-and-service"
SOURCES = [
    ("medicare_inpatient_by_provider_service_dy2024",
     "https://data.cms.gov/sites/default/files/2026-04/828defb5-c9e6-4442-8c1b-f27bc0799daf/MUP_INP_RY26_P03_V10_DY24_PrvSvc.CSV",
     LANDING_INP, "2024 calendar year (release RY26)"),
    ("medicare_inpatient_by_provider_service_dy2023",
     "https://data.cms.gov/sites/default/files/2025-05/ca1c9013-8c7c-4560-a4a1-28cf7e43ccc8/MUP_INP_RY25_P03_V10_DY23_PrvSvc.CSV",
     LANDING_INP, "2023 calendar year (release RY25)"),
    ("hospital_general_information_2026_10",
     "https://data.cms.gov/provider-data/sites/default/files/resources/d3bf87c5505155f549d603688414f3c6_1793059553/Hospital_General_Information_2.csv",
     "https://data.cms.gov/provider-data/dataset/xubh-q36u", "Provider Data Catalog refresh, October 2026"),
]
if __name__ == "__main__":
    for sid, url, landing, period in SOURCES:
        rec = fetch(sid, url, ROOT / "data" / "raw" / url.rsplit("/", 1)[1], MANIFEST,
                    publisher="Centers for Medicare & Medicaid Services", landing_url=landing, period=period)
        print(sid, rec["bytes"], rec["sha256"][:12])
