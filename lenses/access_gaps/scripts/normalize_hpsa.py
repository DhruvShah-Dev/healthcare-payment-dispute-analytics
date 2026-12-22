"""The HRSA CSV header has a trailing empty column name (66 names, 65 fields per row).
Write a cleaned copy to data/interim/ without touching the raw file; fail loudly if the shape differs from what was profiled."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/hrsa_hpsa_primary_care_detail.csv"
DST = ROOT / "data/interim/hpsa_primary_care.csv"


def main() -> int:
    DST.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with SRC.open(encoding="utf-8-sig", newline="") as f, DST.open("w", encoding="utf-8", newline="") as g:
        r, w = csv.reader(f), csv.writer(g)
        header = next(r)
        if header[-1] != "":
            raise SystemExit("unexpected header: no trailing empty column; review the source before proceeding")
        header = header[:-1]
        w.writerow(header)
        for row in r:
            if len(row) != len(header):
                raise SystemExit(f"row {n + 2} has {len(row)} fields, expected {len(header)}")
            w.writerow(row)
            n += 1
    print(f"rows written: {n:,}; columns: {len(header)}")
    return n


if __name__ == "__main__":
    main()
