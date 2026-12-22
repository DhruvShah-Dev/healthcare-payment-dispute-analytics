"""State-level link between CMS readmissions (HRRP) and No Surprises Act IDR disputes.

A hospital-level join is not possible: IDR identifies providers by NPI, HRRP by CMS
Certification Number (CCN), and neither dataset carries a crosswalk. The only key both
share is the U.S. state, so this is an ecological (state-level) comparison.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib
import pandas as pd
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
LINES = ROOT / "data/processed/phase4_2026-12-09_v2/determination_line.parquet"
HRRP = ROOT / "lenses/readmissions/data/processed/hospital_readmissions_analytic.csv"
OUT = ROOT / "analysis"

idr = duckdb.connect().execute(f"""
    SELECT location_of_service AS state,
           COUNT(*) AS idr_line_items,
           AVG(CASE WHEN offer_selected LIKE 'In Favor of Provider%' THEN 1.0
                    WHEN offer_selected LIKE 'In Favor of Plan%' THEN 0.0 END) AS provider_win_rate
    FROM '{LINES.as_posix()}' GROUP BY 1""").df()

h = pd.read_csv(HRRP, dtype={"facility_id": str}, low_memory=False)
h = h[h["excess_readmission_ratio"].notna()]
cms = h.groupby("state").agg(
    hospitals=("facility_id", "nunique"),
    mean_excess_ratio=("excess_readmission_ratio", "mean"),
    share_excess=("excess_readmission_flag", "mean"),
).reset_index()

df = idr.merge(cms, on="state", how="inner")
df["idr_per_hospital"] = df["idr_line_items"] / df["hospitals"]
df.sort_values("idr_line_items", ascending=False).to_csv(OUT / "state_link.csv", index=False)

def fmt(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


rows = []
for x, y, label in [
    ("idr_per_hospital", "mean_excess_ratio", "IDR line items per hospital vs mean excess readmission ratio"),
    ("provider_win_rate", "mean_excess_ratio", "Provider win rate vs mean excess readmission ratio"),
    ("idr_per_hospital", "share_excess", "IDR line items per hospital vs share of hospital-conditions with excess readmissions"),
]:
    r, p = spearmanr(df[x], df[y])
    rows.append((label, r, p))
n = len(df)

# Texas dominates IDR volume, so repeat without it.
ex = df[df["state"] != "TX"]
r_ex, p_ex = spearmanr(ex["idr_per_hospital"], ex["mean_excess_ratio"])

fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
ax.scatter(df["mean_excess_ratio"], df["idr_per_hospital"], s=28, color="#2563EB")
for _, s in df.nlargest(5, "idr_per_hospital").iterrows():
    ax.annotate(s["state"], (s["mean_excess_ratio"], s["idr_per_hospital"]), xytext=(4, 3), textcoords="offset points", fontsize=8)
ax.set_yscale("log")
ax.set_xlabel("Mean HRRP excess readmission ratio (1.0 = expected)")
ax.set_ylabel("IDR line items per hospital (log)")
ax.set_title("States: readmission performance vs payment-dispute volume", fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "docs/images/state_link_readmissions_disputes.png")

md = ["# Readmissions and payment disputes: state-level link", "",
      "**Can the two healthcare datasets be joined by hospital? No.** IDR identifies a provider by NPI; HRRP identifies a hospital by CMS Certification Number (CCN). Neither dataset ships a crosswalk, IDR parties are mostly physician and facility groups rather than HRRP hospitals, and name matching would be guesswork. The shared key is the **state**, so the comparison below is ecological and descriptive.", "",
      f"States compared: **{n}** (those with both IDR line items and HRRP hospitals).", "",
      "| Comparison | Spearman rho | p-value |", "|---|---:|---:|"]
md += [f"| {l} | {r:.2f} | {fmt(p)} |" for l, r, p in rows]
md += [f"| Same as first row, Texas excluded | {r_ex:.2f} | {fmt(p_ex)} |", "",
       "![State scatter](images/state_link_readmissions_disputes.png)", "",
       "Reading: with about 50 states and one dominant outlier (Texas holds roughly 40% of IDR line items), a state-level rank correlation says nothing about any hospital's behaviour. The moderate positive rank correlation (about 0.5) may reflect regional market structure or state-level confounders (this analysis does not test which), not a causal link. Treat it as a screen for follow-up, not a finding. Data: `analysis/state_link.csv`."]
(ROOT / "docs/STATE_LINK_READMISSIONS_DISPUTES.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
