"""Download CMS Provider Data Catalog nursing home files (November 2026 refresh)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
BASE = "https://data.cms.gov/provider-data/sites/default/files/resources/"
SOURCES = [
    ("nh_provider_information_2026_11", "9922f04cf94ba3989edb593db05b27b8_1795025715/NH_ProviderInfo_Nov2026.csv",
     "https://data.cms.gov/provider-data/dataset/4pq5-n9py", "Nursing home Provider Information"),
    ("nh_penalties_2026_11", "e071fabe5c22f8600fadb0e056f998b9_1795025715/NH_Penalties_Nov2026.csv",
     "https://data.cms.gov/provider-data/dataset/g6vv-u9sr", "Nursing home Penalties"),
    ("nh_health_deficiencies_2026_11", "605fbe37c48be0436ffe91deb5749b69_1795025712/NH_HealthCitations_Nov2026.csv",
     "https://data.cms.gov/provider-data/dataset/r5ix-sfxw", "Nursing home Health Deficiencies"),
]
if __name__ == "__main__":
    for sid, path, landing, title in SOURCES:
        rec = fetch(sid, BASE + path, ROOT / "data" / "raw" / path.rsplit("/", 1)[1], MANIFEST,
                    publisher="Centers for Medicare & Medicaid Services", landing_url=landing,
                    period="Provider Data Catalog refresh, November 2026", notes=title)
        print(sid, rec["bytes"], rec["sha256"][:12])
