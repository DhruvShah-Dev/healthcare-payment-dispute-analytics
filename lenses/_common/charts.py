"""Static charts for every lens, drawn from each lens's data/processed/*.csv.

Run from lenses/:  python -B _common/charts.py [lens ...]     (writes <lens>/reports/figures/*.png)
Palette: validated reference categorical slots 1-2 (blue, orange) on a white surface; sequential = one blue hue.
"""
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

LENSES = Path(__file__).resolve().parents[1]
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9aa0a6"
SEQ = ["#cfe2f8", "#9cc4f1", "#5b9ee8", "#257de0", "#1859a6"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "figure.facecolor": "white", "axes.facecolor": "white"})


def read(lens, name):
    return pd.read_csv(LENSES / lens / "data/processed" / f"{name}.csv")


def finish(fig, lens, fname, title, source, subtitle=None):
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, fontweight="bold", color=INK, y=0.995)
    if subtitle:
        fig.text(0.01, 0.905, subtitle, ha="left", fontsize=9.5, color=INK2)
    fig.text(0.01, -0.035, source, ha="left", fontsize=7.5, color=INK2)
    out = LENSES / lens / "reports/figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / fname, dpi=150, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print("wrote", lens, fname)


def style(ax, grid="y"):
    ax.grid(axis=grid, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def bar_labels(ax, bars, fmt, horizontal=False, pad=3):
    for b in bars:
        v = b.get_width() if horizontal else b.get_height()
        x, y = (v, b.get_y() + b.get_height() / 2) if horizontal else (b.get_x() + b.get_width() / 2, v)
        ax.annotate(fmt(v), (x, y), xytext=(pad, 0) if horizontal else (0, pad), textcoords="offset points",
                    ha="left" if horizontal else "center", va="center" if horizontal else "bottom", fontsize=8.5, color=INK)


def part_d():
    mix = read("part_d_spending", "a1_brand_generic_mix").set_index("product_type")
    gap = read("part_d_spending", "a4_generic_gap").nlargest(8, "gross_gap_conservative").iloc[::-1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.6})
    cats = ["Generic-labeled", "Brand-labeled"]; x = np.arange(2); w = 0.36
    r1 = a.bar(x - w / 2, [mix.loc[c, "claims_share"] * 100 for c in cats], w - 0.04, color=BLUE, label="Share of claims")
    r2 = a.bar(x + w / 2, [mix.loc[c, "spend_share"] * 100 for c in cats], w - 0.04, color=ORANGE, label="Share of spending")
    a.set_xticks(x, cats); a.set_ylim(0, 100); a.set_ylabel("% of Part D total"); style(a)
    bar_labels(a, r1, lambda v: f"{v:.0f}%"); bar_labels(a, r2, lambda v: f"{v:.0f}%")
    a.legend(frameon=False, loc="upper center", ncol=2, fontsize=8.5, bbox_to_anchor=(0.5, 1.02))
    a.set_title("Claims vs spending, 2024", loc="left", fontsize=10, color=INK2)
    bars = b.barh(gap.generic_name.str.slice(0, 20), gap.gross_gap_conservative / 1e6, color=BLUE, height=0.62)
    bar_labels(b, bars, lambda v: f"${v:,.0f}M", horizontal=True); style(b, "x")
    b.set_xlim(0, gap.gross_gap_conservative.max() / 1e6 * 1.2); b.set_xlabel("Conservative gross brand-vs-generic gap ($M)")
    b.set_title("Largest molecule-level gaps (not savings)", loc="left", fontsize=10, color=INK2)
    finish(fig, "part_d_spending", "brand_generic_mix_and_gap.png", "Generics are 87% of Part D claims but 13% of spending",
           "Source: CMS Medicare Part D Spending by Drug, 2024. Brand/generic inferred from product names and validated against CMS's prescriber-level split. Gaps are gross, before rebates.")


def nursing():
    q = read("nursing_home_quality", "a2_staffing_quintiles"); o = read("nursing_home_quality", "a1_ownership").sort_values("median_total_nurse_hprd")
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw={"wspace": 0.3})
    bars = a.bar([f"Q{int(i)}" for i in q.staffing_quintile], q.median_health_score, color=SEQ[::-1][:5][::-1] if False else [SEQ[4 - i] for i in range(5)], width=0.62)
    bar_labels(a, bars, lambda v: f"{v:.0f}"); style(a); a.set_ylabel("Median health-survey score (higher = worse)")
    a.set_xlabel("Staffing quintile (Q1 = fewest nurse hours per resident)"); a.set_ylim(0, q.median_health_score.max() * 1.18)
    a.set_title("Inspection score by staffing level", loc="left", fontsize=10, color=INK2)
    o = o.sort_values("median_health_score")
    bars = b.bar(o.ownership, o.median_health_score, color=BLUE, width=0.55)
    bar_labels(b, bars, lambda v: f"{v:.0f}"); style(b); b.set_ylim(0, q.median_health_score.max() * 1.18); b.set_ylabel("Median health-survey score (higher = worse)")
    b.set_title("Inspection score by ownership", loc="left", fontsize=10, color=INK2)
    finish(fig, "nursing_home_quality", "staffing_vs_inspection.png", "Facilities with more nurse hours score better on inspections",
           "Source: CMS Provider Data Catalog nursing home files, Nov 2026. Associations; the adjusted model is in the findings report.")


def hospital():
    d = read("hospital_charge_variation", "a2_drg_spread").sort_values("discharges").tail(12)
    o = read("hospital_charge_variation", "a4_ownership")
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 5), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.45})
    y = np.arange(len(d)); h = 0.38
    names = [f"DRG {r.drg}" for r in d.itertuples()]
    r1 = a.barh(y + h / 2, d.charge_p90_p10, h - 0.04, color=ORANGE, label="List charges")
    r2 = a.barh(y - h / 2, d.pay_p90_p10, h - 0.04, color=BLUE, label="Medicare payments")
    a.set_yticks(y, names); style(a, "x"); a.set_xlabel("90th / 10th percentile hospital, same DRG")
    bar_labels(a, r1, lambda v: f"{v:.1f}", horizontal=True); bar_labels(a, r2, lambda v: f"{v:.1f}", horizontal=True)
    a.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0)); a.set_xlim(0, d.charge_p90_p10.max() * 1.15); a.set_ylim(-0.7, len(d) + 0.4)
    a.set_title("Spread between hospitals, 12 highest-volume DRGs", loc="left", fontsize=10, color=INK2)
    o = o[o.ownership != "Other"].sort_values("median_relative_markup")
    yy = np.arange(len(o))
    b.hlines(yy, o.p25_markup, o.p75_markup, color=GREY, lw=3); b.scatter(o.median_relative_markup, yy, s=70, color=BLUE, zorder=3)
    for i, r in enumerate(o.itertuples()):
        b.annotate(f"{r.median_relative_markup:.2f}", (r.median_relative_markup, i), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=8.5, color=INK)
    b.axvline(1, color=INK2, lw=0.8, ls=":"); b.set_yticks(yy, o.ownership); style(b, "x"); b.set_xlabel("Index (1.00 = national average); bar = IQR"); b.set_ylim(-0.6, len(o) - 0.4)
    b.set_title("Relative markup by ownership", loc="left", fontsize=10, color=INK2)
    finish(fig, "hospital_charge_variation", "charge_vs_payment_spread.png", "Hospital list prices vary about twice as much as Medicare payments",
           "Source: CMS Medicare Inpatient Hospitals by Provider and Service, 2024, with Hospital General Information. Charges are list prices, not what insurers or patients pay.")


def open_payments():
    t = read("open_payments_prescribing", "a3_tiers"); s = read("open_payments_prescribing", "a4_specialty_paid_vs_unpaid").nlargest(8, "prescribers").iloc[::-1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"wspace": 0.5})
    lab = [x[2:].replace('$', r'\$') for x in t.payment_tier]
    bars = a.bar(lab, t.mean_brand_claim_share * 100, color=[SEQ[i] for i in range(5)], width=0.62)
    bar_labels(a, bars, lambda v: f"{v:.1f}%"); style(a); a.set_ylabel("Mean brand share of claims (%)"); a.set_xlabel("Total 2024 industry payments to the clinician")
    a.set_ylim(0, t.mean_brand_claim_share.max() * 100 * 1.2); a.tick_params(axis="x", labelsize=8)
    a.set_title("Unadjusted, all specialties", loc="left", fontsize=10, color=INK2)
    y = np.arange(len(s))
    b.hlines(y, s.brand_claim_share_unpaid * 100, s.brand_claim_share_paid * 100, color=GREY, lw=2.5)
    b.scatter(s.brand_claim_share_unpaid * 100, y, s=60, color=BLUE, zorder=3, label="No payments")
    b.scatter(s.brand_claim_share_paid * 100, y, s=60, color=ORANGE, zorder=3, label="Any payment")
    b.set_yticks(y, [x[:24] for x in s.specialty]); style(b, "x"); b.set_xlabel("Mean brand share of claims (%)"); b.legend(frameon=False, fontsize=8.5, loc="lower right")
    b.set_title("Within specialty: paid vs unpaid", loc="left", fontsize=10, color=INK2)
    finish(fig, "open_payments_prescribing", "payments_vs_brand_share.png", "Clinicians receiving payments prescribe more brand drugs, even within specialty",
           "Source: CMS Open Payments 2024 general payments x Medicare Part D prescribers 2024. Association, not proof of influence; adjusted estimates are in the findings report.")


def access():
    q = read("access_gaps", "a3_burden_quartiles"); s = read("access_gaps", "a4_size_class")
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw={"wspace": 0.3})
    lab = ["Q1\nlowest", "Q2", "Q3", "Q4\nhighest"]
    bars = a.bar(lab, q.pop_share_whole_county_hpsa * 100, color=[SEQ[i + 1] for i in range(4)], width=0.6)
    bar_labels(a, bars, lambda v: f"{v:.1f}%"); style(a); a.set_ylabel("% of residents in a whole-county shortage area")
    a.set_xlabel("County disease-burden quartile"); a.set_ylim(0, q.pop_share_whole_county_hpsa.max() * 100 * 1.2)
    a.set_title("Shortage areas cluster where burden is highest", loc="left", fontsize=10, color=INK2)
    bars = b.bar([x[2:] for x in s.size_class], s.share_counties_whole_county_hpsa * 100, color=BLUE, width=0.6)
    bar_labels(b, bars, lambda v: f"{v:.0f}%"); style(b); b.set_ylabel("% of counties that are whole-county shortage areas"); b.set_xlabel("County population")
    b.set_ylim(0, s.share_counties_whole_county_hpsa.max() * 100 * 1.2)
    b.set_title("Shortage areas are also concentrated in small counties", loc="left", fontsize=10, color=INK2)
    finish(fig, "access_gaps", "shortage_vs_burden.png", "Primary-care shortage areas overlap with high disease burden, mostly via county size and state",
           "Source: CDC PLACES 2025 county estimates (modelled) and HRSA primary-care HPSA designations. Within the same state, the adjusted difference is not distinguishable from zero.")


def screening():
    c = read("access_gaps", "screening_county").nsmallest(12, "rank_unscreened").iloc[::-1]
    t = read("access_gaps", "screening_stool_test_billers").sort_values("lab_share")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.55})
    fewer = c.segment.str.startswith("2"); k = c.unscreened / 1e3
    a.barh(c.county + ", " + c.state, k, color=[ORANGE if f else BLUE for f in fewer], height=0.62)
    a.errorbar(k, range(len(c)), xerr=[k - c.unscreened_low / 1e3, c.unscreened_high / 1e3 - k], fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
    for i, r in enumerate(c.itertuples()):
        a.annotate(f"{r.unscreened_per_pcp:,.0f} per PCP", (r.unscreened_high / 1e3, i), xytext=(5, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
    a.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=ORANGE), plt.Rectangle((0, 0), 1, 1, color=BLUE)], labels=["At or above the national 225 per PCP", "Below it"],
             frameon=False, fontsize=8.5, loc="center left", bbox_to_anchor=(0.45, 0.36))
    style(a, "x"); a.set_xlim(0, 2050); a.set_xlabel("Estimated unscreened adults aged 45-75 (thousands)")
    a.set_title("Twelve counties with the most unscreened adults", loc="left", fontsize=10, color=INK2)
    bars = b.barh(t.test, t.lab_share * 100, color=BLUE, height=0.55)
    bar_labels(b, bars, lambda v: f"{v:.0f}%", horizontal=True); style(b, "x"); b.set_xlim(0, 115); b.set_xlabel("% of Original Medicare services billed by a lab, 2024")
    b.set_title("Why claims do not show who orders a stool test", loc="left", fontsize=10, color=INK2)
    finish(fig, "access_gaps", "screening_opportunity.png", "43 million adults are not up to date with colorectal screening (2022 rates)",
           "Source: CDC PLACES 2025 (2022 survey responses, modelled), Census 2023 population, HRSA AHRF 2024, CMS 2024. Whiskers: 95% interval on the screening rate. PCP = office-based adult primary care physician.")


def faers():
    t = read("faers_safety_signals", "a2_top_signals")
    drugs = ["EMPAGLIFLOZIN", "DAPAGLIFLOZIN", "RIVAROXABAN", "DULAGLUTIDE"]
    t = t[t.drug.isin(drugs) & (t.rk <= 3)]
    rows = [(d, r) for d in drugs for r in t[t.drug == d].sort_values("rk").itertuples()]
    fig, ax = plt.subplots(figsize=(10.5, 5.2)); fig.subplots_adjust(left=0.46, right=0.97, top=0.9)
    y, labels, vals, cols = [], [], [], []
    pos = 0
    colmap = {d: c for d, c in zip(drugs, [BLUE, ORANGE, BLUE, ORANGE])}
    ticks, tl = [], []
    for d in drugs:
        sub = t[t.drug == d].sort_values("rk")
        for r in sub.itertuples():
            ax.barh(pos, r.prr, color=colmap[d], height=0.62)
            ax.annotate(f"{r.prr:.0f}  ({int(r.cases_with_term)} cases)", (r.prr, pos), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
            ticks.append(pos); tl.append(f"{r.term[:34]}"); pos += 1
        ax.text(-0.68, pos - len(sub) / 2 - 0.5, d.title(), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=9.5, fontweight="bold", color=INK)
        pos += 0.7
    ax.set_yticks(ticks, tl); ax.invert_yaxis(); ax.set_xscale("log"); style(ax, "x"); ax.set_xlabel("Proportional reporting ratio (log scale)")
    finish(fig, "faers_safety_signals", "top_signals_by_drug.png", "The screen recovers known drug effects: ketoacidosis, bleeding, delayed gastric emptying",
           "Source: FDA FAERS 2024 quarterly files; primary-suspect cases, latest case version. Statistical signals, not incidence or proof of causation.")


def ma():
    d = read("medicare_advantage_stars", "a1_distribution"); d = d[d.star_year >= 2025]
    g = read("medicare_advantage_stars", "a2_growth_by_rating")
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"wspace": 0.75})
    years = sorted(d.star_year.unique()); buckets = sorted(d.bucket.unique()); bottom = np.zeros(len(years))
    for i, bk in enumerate(buckets):
        v = np.array([d[(d.star_year == y) & (d.bucket == bk)].enrollment_share.sum() * 100 for y in years])
        a.bar([str(y) for y in years], v, bottom=bottom, color=SEQ[i], width=0.55, edgecolor="white", linewidth=1.5, label=bk[2:])
        for j, val in enumerate(v):
            if val >= 6:
                a.text(j, bottom[j] + val / 2, f"{val:.0f}%", ha="center", va="center", fontsize=8.5, color="white" if i >= 3 else INK)
        bottom += v
    a.set_ylabel("% of rated Medicare Advantage enrollment"); a.set_xlabel("Star year"); style(a)
    a.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.0, 0.5), ncol=1, title="Rating", title_fontsize=8.5)
    a.set_title("Share of enrollment by rating", loc="left", fontsize=10, color=INK2)
    bks = sorted(g.bucket.unique()); x = np.arange(len(bks)); w = 0.36
    for k, (yr, col) in enumerate([(2025, BLUE), (2026, ORANGE)]):
        v = [g[(g.star_year == yr) & (g.bucket == bk)].median_log_growth.sum() * 100 for bk in bks]
        r = b.bar(x + (k - 0.5) * w, v, w - 0.04, color=col, label=f"{yr} star year")
        bar_labels(b, r, lambda z: f"{z:+.0f}", pad=2)
    b.axhline(0, color=INK2, lw=0.8); b.set_xticks(x, [bk[2:].replace(" or below", "\nor below") for bk in bks]); b.tick_params(axis="x", labelsize=8)
    b.set_ylabel("Median enrollment change (log points x100)"); style(b); b.set_ylim(-7, 15); b.legend(frameon=False, fontsize=8.5, loc="upper right")
    b.set_title("4+ star contracts grew more than 3.0-3.5", loc="left", fontsize=10, color=INK2)
    finish(fig, "medicare_advantage_stars", "ratings_and_growth.png", "Most Medicare Advantage members are in 4+ star contracts, and those contracts grew faster than 3.0-3.5 star ones",
           "Source: CMS Star Ratings tables and monthly enrollment by contract. Median growth of continuing contracts with 1,000+ members; unadjusted (within-company estimate in the findings report is weaker).")


FUNCS = {"part_d_spending": part_d, "nursing_home_quality": nursing, "hospital_charge_variation": hospital, "open_payments_prescribing": open_payments,
         "access_gaps": lambda: (access(), screening()), "faers_safety_signals": faers, "medicare_advantage_stars": ma}

if __name__ == "__main__":
    for name in (sys.argv[1:] or FUNCS):
        FUNCS[name]()
