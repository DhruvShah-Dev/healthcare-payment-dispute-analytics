"""Extract the needed members of each FAERS quarterly zip into data/interim/<quarter>/ (raw zips are never modified)."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
QUARTERS = ["2024q1", "2024q2", "2024q3", "2024q4"]
NEEDED = ("DEMO", "DRUG", "REAC", "OUTC", "DELETE")


def main() -> None:
    for q in QUARTERS:
        dest = ROOT / "data/interim" / q
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(ROOT / "data/raw" / f"faers_ascii_{q}.zip") as z:
            for info in z.infolist():
                name = Path(info.filename).name
                if name.lower().endswith(".txt") and name.upper().startswith(NEEDED):
                    target = dest / name.upper().replace(".TXT", ".txt")
                    if not target.exists() or target.stat().st_size != info.file_size:
                        with z.open(info) as src, target.open("wb") as out:
                            out.write(src.read())
        print(q, sorted(p.name for p in dest.iterdir()))


if __name__ == "__main__":
    main()
