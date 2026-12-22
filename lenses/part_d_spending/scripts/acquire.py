"""Download the official CMS Part D files used by this lens (2024 data year)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
LANDING = "https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers"

SOURCES = [
    ("partd_spending_by_drug_dy2024",
     "https://data.cms.gov/sites/default/files/2026-06/98218f98-166c-4723-8438-c344a4ef96a6/DSD_PTD_RY26_P04_V10_DY24_BGM.csv",
     "Medicare Part D Spending by Drug", "2020-2024 calendar years (release RY26)"),
    ("partd_prescribers_by_geography_drug_dy2024",
     "https://data.cms.gov/sites/default/files/2026-05/3e80b44e-5a87-4414-959a-b6a7c8c18720/MUP_DPR_RY26_P04_V10_DY24_Geo.csv",
     "Medicare Part D Prescribers - by Geography and Drug", "2024 calendar year (release RY26)"),
    ("partd_prescribers_by_provider_dy2024",
     "https://data.cms.gov/sites/default/files/2026-08/373e45e5-33ec-452c-9302-a4bdbc203459/mup_dpr_ry26_p04_v20_dy24_npi.csv",
     "Medicare Part D Prescribers - by Provider", "2024 calendar year (release RY26 v20)"),
]

if __name__ == "__main__":
    for sid, url, title, period in SOURCES:
        rec = fetch(sid, url, ROOT / "data" / "raw" / url.rsplit("/", 1)[1], MANIFEST,
                    publisher="Centers for Medicare & Medicaid Services", landing_url=LANDING,
                    period=period, notes=title)
        print(sid, rec["bytes"], rec["sha256"][:12])
