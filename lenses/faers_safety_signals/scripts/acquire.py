"""Download the official FDA FAERS quarterly ASCII files for 2024 and pick the study drugs from the Part D lens.

Study drugs = the 20 single-ingredient generics with the highest 2024 Part D spending (sibling part_d_spending lens).
"""
from pathlib import Path
import json
import subprocess
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "_common"))
from download import fetch  # noqa: E402

MANIFEST = ROOT / "data" / "manifests" / "source_manifest.json"
LANDING = "https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html"
QUARTERS = ["2024q1", "2024q2", "2024q3", "2024q4"]
N_DRUGS = 20


def top_drugs() -> list[tuple[str, str, float]]:
    f = ROOT.parent / "part_d_spending" / "data/raw/DSD_PTD_RY26_P04_V10_DY24_BGM.csv"
    if not f.exists():
        subprocess.run([sys.executable, "-B", str(ROOT.parent / "part_d_spending/scripts/acquire.py")], check=True)
    return duckdb.sql(f"""
        SELECT upper(split_part(trim(regexp_replace(trim(Gnrc_Name), '[^A-Za-z ]+', ' ', 'g')), ' ', 1)) AS term, min(trim(Gnrc_Name)) AS gname,
               sum(TRY_CAST(Tot_Spndng_2024 AS DOUBLE)) AS spend
        FROM read_csv('{f.as_posix()}', all_varchar = true)
        WHERE Mftr_Name = 'Overall' AND Gnrc_Name NOT LIKE '%/%' AND Gnrc_Name NOT LIKE '%,%' AND lower(Gnrc_Name) NOT LIKE 'insulin%'
          AND lower(trim(Brnd_Name)) <> lower(trim(Gnrc_Name)) AND length(trim(Gnrc_Name)) > 3
        GROUP BY 1 ORDER BY spend DESC LIMIT {N_DRUGS}""").fetchall()


def main() -> None:
    (ROOT / "data/manifests").mkdir(parents=True, exist_ok=True)
    drugs = top_drugs()
    (ROOT / "data/manifests/drug_list.json").write_text(json.dumps(
        [{"term": t, "part_d_generic_name": g, "part_d_spend_2024": s} for t, g, s in drugs], indent=2))
    for q in QUARTERS:
        url = f"https://fis.fda.gov/content/Exports/faers_ascii_{q}.zip"
        rec = fetch(f"faers_ascii_{q}", url, ROOT / "data/raw" / f"faers_ascii_{q}.zip", MANIFEST, kind="zip",
                    publisher="U.S. Food and Drug Administration (FAERS)", landing_url=LANDING,
                    period=f"FAERS reports for {q[:4]} Q{q[-1]} (FDA receipt date)", notes="Quarterly ASCII extract (DEMO, DRUG, REAC, OUTC, ...).")
        print(q, rec["bytes"], rec["sha256"][:12])


if __name__ == "__main__":
    main()
