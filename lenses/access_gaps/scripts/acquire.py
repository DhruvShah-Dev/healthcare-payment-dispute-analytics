"""Download CDC PLACES county data (2025 release) and HRSA primary care HPSA detail."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
SOURCES = [
    ("cdc_places_county_gis_2025", "https://data.cdc.gov/resource/i46a-9kgh.csv?$limit=5000", "places_county_2025.csv",
     "Centers for Disease Control and Prevention", "https://data.cdc.gov/d/i46a-9kgh", "PLACES 2025 release (BRFSS 2023, except BRFSS 2022 for colorectal screening, mammography, dental visits, teeth lost and short sleep; ACS 2019-2023; modeled estimates)"),
    ("hrsa_hpsa_primary_care_detail", "https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_PC.csv", "hrsa_hpsa_primary_care_detail.csv",
     "Health Resources and Services Administration", "https://data.hrsa.gov/data/download", "Snapshot as published 2026-12-22"),
]
if __name__ == "__main__":
    for sid, url, fname, pub, landing, period in SOURCES:
        rec = fetch(sid, url, ROOT / "data" / "raw" / fname, MANIFEST, publisher=pub, landing_url=landing, period=period)
        print(sid, rec["bytes"], rec["sha256"][:12])
