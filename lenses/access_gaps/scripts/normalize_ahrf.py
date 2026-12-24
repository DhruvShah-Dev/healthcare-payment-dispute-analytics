"""Pull the few county columns the screening map needs out of HRSA's 8,500-column AHRF archive.
Headers are padded with trailing spaces in the source, so names are stripped. Blank stays blank (not zero)."""
import csv
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/hrsa_ahrf_county_cy2024.zip"
DST = ROOT / "data/interim/ahrf_primary_care.csv"
MEMBERS = {
    "ahrfcy2024_hp.csv": ["md_do_pcp_24_nr", "md_do_pcp_ofc_24_nr", "md_do_pcp_ped_ofc_24_nr", "np_npi_24", "pa_npi_24"],
    "ahrfcy2024_geo.csv": ["rural_urban_contnm_23"],
}


def read_member(z: zipfile.ZipFile, name: str, columns: list[str]) -> dict[str, list[str]]:
    path = next(n for n in z.namelist() if n.endswith("/" + name))
    with z.open(path) as raw:
        r = csv.reader(io.TextIOWrapper(raw, encoding="latin-1", newline=""))
        header = [h.strip() for h in next(r)]
        key, idx = header.index("fips_st_cnty"), [header.index(c) for c in columns]  # ValueError if a column was renamed
        rows = {}
        for row in r:
            fips = row[key].strip().zfill(5)
            if fips in rows:
                raise SystemExit(f"{name}: duplicate county {fips}")
            rows[fips] = [row[i].strip() for i in idx]
    return rows


def main() -> int:
    DST.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(SRC) as z:
        parts = [read_member(z, n, c) for n, c in MEMBERS.items()]
    if parts[0].keys() != parts[1].keys():
        raise SystemExit("AHRF modules cover different counties")
    with DST.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fips", *(c for cols in MEMBERS.values() for c in cols)])
        w.writerows([k, *parts[0][k], *parts[1][k]] for k in sorted(parts[0]))
    print(f"AHRF counties written: {len(parts[0]):,}")
    return len(parts[0])


if __name__ == "__main__":
    main()
