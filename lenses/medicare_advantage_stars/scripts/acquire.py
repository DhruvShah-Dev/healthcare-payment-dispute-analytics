"""Download CMS Star Ratings data tables (2024-2027) and monthly contract enrollment (October 2024-2026)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
STARS = "https://www.cms.gov/medicare/health-drug-plans/part-c-d-performance-data"
ENROLL = "https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-advantagepart-d-contract-and-enrollment-data/monthly-enrollment-contract"
SOURCES = [
    (f"cms_star_ratings_data_tables_{y}", f"https://www.cms.gov/files/zip/{f}", STARS, f"{y} Star Ratings")
    for y, f in [("2024", "2024-star-ratings-data-tables-jul-2-2024.zip"), ("2025", "2025-star-ratings-data-tables.zip"),
                 ("2026", "2026-star-ratings-data-tables.zip"), ("2027", "2027-star-ratings-data-tables-oct-8-2026.zip")]
] + [
    (f"cms_monthly_enrollment_contract_{y}_10", f"https://www.cms.gov/files/zip/monthly-enrollment-contract-october-{y}.zip", ENROLL, f"Enrollment as of October {y}")
    for y in (2024, 2025, 2026)
]
if __name__ == "__main__":
    for sid, url, landing, period in SOURCES:
        rec = fetch(sid, url, ROOT / "data/raw" / url.rsplit("/", 1)[1], MANIFEST, kind="zip",
                    publisher="Centers for Medicare & Medicaid Services", landing_url=landing, period=period)
        print(sid, rec["bytes"], rec["sha256"][:12])
