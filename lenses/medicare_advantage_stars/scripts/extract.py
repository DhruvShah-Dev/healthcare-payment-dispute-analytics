"""Normalize the star-ratings summary tables and monthly contract enrollment into data/interim/ CSVs.

The summary tables ship as CSV (2024, 2025, 2027) or XLSX (2026) with a title row above the header; the columns are
'<year> Part C Summary', '<year> Part D Summary' and '<year> Overall'. Raw zips are never modified.
"""
from pathlib import Path
import io
import re
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
STAR_ZIPS = {2024: "2024-star-ratings-data-tables-jul-2-2024.zip", 2025: "2025-star-ratings-data-tables.zip",
             2026: "2026-star-ratings-data-tables.zip", 2027: "2027-star-ratings-data-tables-oct-8-2026.zip"}


def read_summary(year: int) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / STAR_ZIPS[year]) as z:
        member = next(i for i in z.infolist() if re.search(r"Summary Ratings?[^/]*\.(csv|xlsx)$", i.filename))
        data = z.read(member)
    if member.filename.endswith(".xlsx"):
        df = pd.read_excel(io.BytesIO(data), header=1, dtype=str)
    else:
        df = pd.read_csv(io.BytesIO(data), header=1, dtype=str, encoding="utf-8-sig", encoding_errors="replace")
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    col = lambda pat: next(c for c in df.columns if re.fullmatch(pat, c))
    out = pd.DataFrame({
        "star_year": year,
        "contract": df["Contract Number"].str.strip(), "org_type": df["Organization Type"].str.strip(),
        "marketing_name": df["Organization Marketing Name"].str.strip(), "parent_org": df["Parent Organization"].str.strip(),
        "snp": df["SNP"].str.strip(),
        "part_c": df[col(rf"{year} Part C Summary")].str.strip(), "part_d": df[col(rf"{year} Part D Summary")].str.strip(),
        "overall": df[col(rf"{year} Overall")].str.strip()})
    return out[out.contract.notna()]


def read_enrollment(year: int) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / f"monthly-enrollment-contract-october-{year}.zip") as z:
        member = next(i for i in z.infolist() if i.filename.lower().endswith(".csv"))
        df = pd.read_csv(io.BytesIO(z.read(member)), dtype=str, encoding="latin-1")
    out = pd.DataFrame({"enroll_year": year, "contract": df["Contract Number"].str.strip(), "org_type": df["Organization Type"].str.strip(),
                        "plan_type": df["Plan Type"].str.strip(), "parent_org": df["Parent Organization"].str.strip(),
                        "enrollment": df["Enrollment"].str.strip()})
    return out


def main() -> None:
    INTERIM.mkdir(parents=True, exist_ok=True)
    stars = pd.concat([read_summary(y) for y in STAR_ZIPS], ignore_index=True)
    stars.to_csv(INTERIM / "stars_summary.csv", index=False)
    enroll = pd.concat([read_enrollment(y) for y in (2024, 2025, 2026)], ignore_index=True)
    enroll.to_csv(INTERIM / "enrollment_october.csv", index=False)
    print(stars.groupby("star_year").size().to_dict(), enroll.groupby("enroll_year").size().to_dict())


if __name__ == "__main__":
    main()
