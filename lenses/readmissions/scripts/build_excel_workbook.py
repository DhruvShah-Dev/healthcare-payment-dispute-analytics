"""Build excel/cms_readmissions_executive_workbook.xlsx: a live readmissions workbook. Needs Excel on Windows."""
import re
from pathlib import Path

import pandas as pd

import excel_kit as K

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "hospital_readmissions_analytic.csv"
OUT = ROOT / "excel" / "cms_readmissions_executive_workbook.xlsx"
STATES = dict(AK="Alaska", AL="Alabama", AR="Arkansas", AZ="Arizona", CA="California", CO="Colorado", CT="Connecticut", DC="District of Columbia", DE="Delaware", FL="Florida", GA="Georgia", HI="Hawaii", IA="Iowa", ID="Idaho", IL="Illinois", IN="Indiana", KS="Kansas",
              KY="Kentucky", LA="Louisiana", MA="Massachusetts", MD="Maryland", ME="Maine", MI="Michigan", MN="Minnesota", MO="Missouri", MS="Mississippi", MT="Montana", NC="North Carolina", ND="North Dakota", NE="Nebraska", NH="New Hampshire", NJ="New Jersey", NM="New Mexico",
              NV="Nevada", NY="New York", OH="Ohio", OK="Oklahoma", OR="Oregon", PA="Pennsylvania", RI="Rhode Island", SC="South Carolina", SD="South Dakota", TN="Tennessee", TX="Texas", UT="Utah", VA="Virginia", VT="Vermont", WA="Washington", WI="Wisconsin", WV="West Virginia", WY="Wyoming")
CONDITIONS = ["Heart Attack", "Heart Failure", "Pneumonia", "COPD", "CABG", "Hip/Knee Replacement"]
LABEL = {"Heart Attack": "Heart attack", "Heart Failure": "Heart failure", "CABG": "Heart bypass surgery", "Hip/Knee Replacement": "Hip or knee replacement"}
BANDS = ["Well below expected", "Below expected", "Above expected", "Well above expected"]
STARS = ["1 star", "2 stars", "3 stars", "4 stars", "5 stars", "Not rated"]
PRIORITY = {"Critical": "bad", "High": "warn", "Monitor": "info", "None": "good", "No volume": "none"}
ALL, SHOW = "All states", 100
VS = '+0.0%;-0.0%;0.0%'
KEEP = set("UPMC SSM HCA LLC UCI UCSF UCLA UNC UT UF UH USC LSU JFK LP LLP UVA UCF UW IU UC UMD ECU AHN AHMC HSHS OSF ARH MUSC SGMC CAMC NGMC TRMC PIH PHS CGH FHN LMH NMC MCG MDL II III IV USA NYU NYC SUNY UAB BSA DBA CHI TJ".split())
SMALL = {"of", "and", "the", "at", "for", "with", "on"}


def nice(s):
    """Official names are in capitals; write them as names. Only the letter case changes."""
    out = []
    for i, w in enumerate(re.split(r"([\s\-/,(]+)", s)):
        u = w.upper()
        out.append(w if u in KEEP else w.lower() if i and w.lower() in SMALL else re.sub(r"'S\b", "'s", w.title()))
    return re.sub("Adventhealth", "AdventHealth", re.sub("Medstar", "MedStar", "".join(out)))


def load():
    d = pd.read_csv(DATA, low_memory=False, dtype={"facility_id": str})
    every = d.facility_id.nunique()
    d = d[d.excess_readmission_ratio.notna()].copy()
    d["hospital"] = d.facility_name.map(nice) + " (" + d.city_town.fillna("city n/a").map(nice) + ", " + d.state + ")"
    assert d.groupby("hospital").facility_id.nunique().max() == 1
    d["st"], d["region"] = d.state.map(STATES), d.state.map(d.dropna(subset="region").drop_duplicates("state").set_index("state").region)  # a few hospitals lack a region; their state gives it
    assert d.region.notna().all()
    d["stars"] = d.hospital_overall_rating.map(lambda v: "Not rated" if v != v else STARS[int(v) - 1])
    d["cond"] = d.condition.replace(LABEL)
    d["owner"] = d.hospital_ownership.fillna("n/a")
    d["ord"] = d.condition.map(CONDITIONS.index)
    d = d.sort_values(["st", "hospital", "ord"]).reset_index(drop=True)
    return d, every


def write(path, d, every):
    k = K.Book(path, "Hospital readmissions")
    f, wb = k.f, k.wb
    db, pl, lk, ex, me, hs, rs, ca = [k.sheet(n, c, n == "Calc") for n, c in [("Dashboard", K.NAVY), ("Priority List", K.BLUE), ("Hospital Lookup", K.BLUE), ("Explore", K.BLUE), ("Method", K.GREY), ("Hospitals", K.GREY), ("Results", K.GREY), ("Calc", None)]]

    # ---- data
    cols = [("hospital", "Hospital", 58, "General", 0, None), ("st", "State", 20, "General", 0, None), ("region", "Region", 12, "General", 0, None), ("stars", "Star rating", 12, "General", 0, None), ("cond", "Condition", 25, "General", 0, None),
            ("excess_readmission_ratio", "Ratio", 10, "0.0000", 1, None), ("number_of_discharges", "Discharges", 13, K.INT, 1, None), ("number_of_readmissions", "Readmissions", 15, K.INT, 1, None),
            (None, "Vs expected", 12, VS, 1, "=[@Ratio]-1"), (None, "Opportunity score", 13, "0.0", 1, '=IF([@Discharges]="","",MAX(0,([@Ratio]-1)*[@Discharges]))'),
            (None, "Band", 22, "General", 0, f'=IF([@Ratio]<LowCutoff,"{BANDS[0]}",IF([@Ratio]<1,"{BANDS[1]}",IF([@Ratio]<HighCutoff,"{BANDS[2]}","{BANDS[3]}")))'),
            (None, "Priority", 13, "General", 0, '=IF([@Discharges]="","No volume",IF([@[Opportunity score]]<=0,"None",IF([@[Opportunity score]]<HighScore,"Monitor",IF([@[Opportunity score]]<CriticalScore,"High","Critical"))))')]
    k.table(rs, "tblResults", d, cols); rs.freeze_panes(1, 1)
    names = [c[1] for c in cols]
    R = lambda c: f"tblResults[{c}]"
    h = d.drop_duplicates("hospital")
    HK = f"{R('Hospital')},[@Hospital]"
    hcols = [("hospital", "Hospital", 58, "General", 0, None), ("st", "State", 20, "General", 0, None), ("stars", "Star rating", 12, "General", 0, None), ("owner", "Ownership", 42, "General", 0, None),
             (None, "Results", 10, "0", 1, f"=COUNTIFS({HK})"), (None, "Above expected", 11, "0", 1, f'=COUNTIFS({HK},{R("Ratio")},">1")'), (None, "Average vs expected", 12, VS, 1, f"=AVERAGEIFS({R('Vs expected')},{HK})"),
             (None, "Opportunity score", 13, "0.0", 1, f"=SUMIFS({R('Opportunity score')},{HK})"), (None, "Discharges", 13, K.INT, 1, f"=SUMIFS({R('Discharges')},{HK})"), (None, "Readmissions", 15, K.INT, 1, f"=SUMIFS({R('Readmissions')},{HK})")]
    n = k.table(hs, "tblHospitals", h, hcols); hs.freeze_panes(1, 1)
    H = lambda c: f"tblHospitals[{c}]"
    wb.define_name("HospitalNames", f"=Hospitals!$A$2:$A${n + 1}")

    # ---- Method, with editable cutoffs
    end = k.notes(me, "Method", "How each number is worked out. Change a yellow cell and every sheet updates.", [
        ("Measures", [("Ratio", "Excess readmission ratio published by CMS: predicted 30-day readmissions divided by expected, for similar patients. 1.00 is as expected."), ("Vs expected", "Ratio minus 1. +5% means 5% more readmissions than expected."),
                      ("Opportunity score", "(Ratio - 1) x discharges, never below zero. It ranks where to look first. It is not a count of avoidable readmissions."), ("Average", "Simple average of the ratios. Each hospital and condition counts once.")]),
        ("Read with care", [("Missing results", f"CMS leaves out small numbers. {h.shape[0]:,} of {every:,} hospitals have at least one published ratio; the rest are not shown."),
                            ("No volume", "The ratio is published but the number of discharges is not, so there is no opportunity score."), ("Star rating", "Overall CMS rating. Readmissions are part of that rating, so the two are linked by design.")]),
        ("Source", [("Data", "CMS Hospital Readmissions Reduction Program, July 2021 to June 2024, and CMS Hospital General Information.")])])
    me.set_row(end, 26); me.write(end, 1, "Cutoffs", f(bold=True, font_size=12))
    for i, (name, a, v, nf, b) in enumerate([("LowCutoff", "Well below expected", .95, "0.00", "Ratio under this"), ("HighCutoff", "Well above expected", 1.05, "0.00", "Ratio at or over this"), ("HighScore", "High priority", 50, "0", "Score at or over this"), ("CriticalScore", "Critical priority", 150, "0", "Score at or over this")], end + 1):
        me.set_row(i, 22); me.write(i, 1, a, f(bold=True, indent=1)); me.write(i, 2, b, f(indent=1)); me.write(i, 3, v, f(num_format=nf, bg_color=K.INPUT, bold=True, align="right", indent=1, border=1, border_color=K.HAIR))
        wb.define_name(name, f"=Method!$D${i + 1}")
    me.set_column(3, 3, 12)

    # ---- Calc
    ca.set_column("A:AF", 14)
    ca.write("A1", "Match"); ca.write_formula("B1", f'=IF(StatePick="{ALL}","*",StatePick)'); wb.define_name("Crit", "=Calc!$B$1")
    S = f"{R('State')},Crit"
    for i, (a, x) in enumerate([("Results", f"=COUNTIFS({S})"), ("Above", f'=COUNTIFS({S},{R("Ratio")},">1")'), ("Average", f'=IFERROR(AVERAGEIFS({R("Vs expected")},{S}),"n/a")'), ("Score", f"=SUMIFS({R('Opportunity score')},{S})"), ("Critical", f'=COUNTIFS({S},{R("Priority")},"Critical")'), ("High", f'=COUNTIFS({S},{R("Priority")},"High")'), ("Hospitals", f"=COUNTIFS({H('State')},Crit)")], 1):
        ca.write(i, 0, a); ca.write_formula(i, 1, x)
    ca.write_row("D1", ["Condition", "Score", "Sorted", "Score"])
    conds = [LABEL.get(c, c) for c in CONDITIONS]
    for r, c in enumerate(conds, 2):
        ca.write(r - 1, 3, c); ca.write_formula(r - 1, 4, f"=SUMIFS({R('Opportunity score')},{S},{R('Condition')},D{r})")
        k.put(ca, r - 1, 5, f"@=INDEX(SORTBY($D$2:$D$7,$E$2:$E$7,-1),{r - 1})", f()); ca.write_formula(r - 1, 6, f"=LARGE($E$2:$E$7,{r - 1})")
    ca.write_row("I1", ["Band", "Results"])
    for r, b in enumerate(BANDS, 2):
        ca.write(r - 1, 8, b); ca.write_formula(r - 1, 9, f"=COUNTIFS({S},{R('Band')},I{r})")
    ca.write_row("L1", ["Stars", "Vs expected"])
    for r, s in enumerate(STARS[:5], 2):
        ca.write(r - 1, 11, s); ca.write_formula(r - 1, 12, f"=IFERROR(AVERAGEIFS({R('Vs expected')},{S},{R('Star rating')},L{r}),0)")
    ca.write_row("O1", ["Condition", "Picked hospital", "State average"])
    P = f"{R('Hospital')},Pick,{R('Condition')}"
    for r, c in enumerate(conds, 2):
        ca.write(r - 1, 14, c); ca.write_formula(r - 1, 15, f"=IFERROR(AVERAGEIFS({R('Vs expected')},{P},O{r}),NA())")
    ca.write("S1", "Top hospitals")
    hn = [c[1] for c in hcols]
    pick = [hn.index(c) + 1 for c in ("Hospital", "Results", "Above expected", "Average vs expected", "Opportunity score")]
    ca.write_dynamic_array_formula("S2", f'=IFERROR(INDEX(SORT(FILTER(tblHospitals[],(StatePick="{ALL}")+({H("State")}=StatePick)),{hn.index("Opportunity score") + 1},-1),SEQUENCE(8),{{{",".join(map(str, pick))}}}),"")', f())
    ca.write("Y1", "State list")
    for r, s in enumerate([ALL, *sorted(d.st.unique())], 1):
        ca.write(r, 24, s)

    # ---- Dashboard
    k.page(db, 34)
    k.band(db, "Hospital readmissions", "30-day readmissions compared with what CMS expects for similar patients. July 2021 to June 2024.")
    k.picker(db, "State", ALL, f"=Calc!$Y$2:$Y${d.st.nunique() + 2}", "StatePick")
    k.card(db, 0, "Hospitals with results", "=Calc!$B$8", K.INT, '=TEXT(Calc!$B$2,"#,##0")&" published results"', K.NAVY)
    k.card(db, 1, "Results above expected", '=IFERROR(Calc!$B$3/Calc!$B$2,"n/a")', K.PCT1, '=TEXT(Calc!$B$3,"#,##0")&" of "&TEXT(Calc!$B$2,"#,##0")', K.AMBER)
    k.card(db, 2, "Average vs expected", "=Calc!$B$4", VS, "0% is as expected", K.BLUE)
    k.card(db, 3, "Opportunity score", "=Calc!$B$5", K.INT, "Ranks where to look first", K.TEAL)
    k.card(db, 4, "Critical results", "=Calc!$B$6", "0", '="Plus "&TEXT(Calc!$B$7,"#,##0")&" high priority"', K.RED)
    for r in range(7, 23):
        db.set_row(r, 13.5)
    db.set_row(23, 12)
    k.bars(db, "B8", "Opportunity score by condition", "=Calc!$F$2:$F$7", [("Opportunity score", "=Calc!$G$2:$G$7", K.BLUE)], K.INT, (K.WL, 288), left=.25)
    k.bars(db, "K8", "Results by band", "=Calc!$I$2:$I$5", [("Results", "=Calc!$J$2:$J$5", K.BLUE)], K.INT, (K.WR, 288), colors=[K.GREEN, "#8FD69B", K.AMBER, K.RED], left=.34)
    g = lambda c, i: f"=Calc!${c}${i + 2}"
    k.panel(db, 24, "Hospitals with the highest score", [(1, 5, "Hospital", 0), (7, 7, "Vs expected", 1), (8, 8, "Score", 1)],
            [[(g("S", i), "General", False), (g("V", i), VS, False), (g("W", i), K.INT, True)] for i in range(8)], link=("Priority List", "Priority list"))
    k.bars(db, "K25", "Average vs expected, by CMS star rating", "=Calc!$L$2:$L$6", [("Vs expected", "=Calc!$M$2:$M$6", K.RED)], VS, (K.WR, 325), column=True, lo=None, neg=K.GREEN, gap=60)

    # ---- Priority list
    want = ["Hospital", "State", "Condition", "Star rating", "Vs expected", "Discharges", "Opportunity score", "Priority"]
    k.listing(pl, "Where to look first", f"The {SHOW} hospital and condition pairs with the highest opportunity score.",
              [("Hospital", 58, "General", 0), ("State", 20, "General", 0), ("Condition", 25, "General", 0), ("Star rating", 12, "General", 0), ("Vs expected", 12, VS, 1), ("Discharges", 12, K.INT, 1), ("Score", 14, K.INT, 1), ("Priority", 12, "General", 0)], SHOW,
              f"=INDEX(SORT(FILTER(tblResults[],ISNUMBER({R('Opportunity score')})),{names.index('Opportunity score') + 1},-1),SEQUENCE({SHOW}),{{{','.join(str(names.index(c) + 1) for c in want)}}})", pills={"J": PRIORITY}, bars=("I",))

    # ---- Hospital lookup
    k.page(lk, 15)
    k.band(lk, "Hospital lookup", "Pick a hospital in the yellow cell.")
    k.picker(lk, None, "='Priority List'!$C$5", "=HospitalNames", "Pick", wide=True)
    X = lambda c: f"XLOOKUP(Pick,{H('Hospital')},{H(c)})"
    k.card(lk, 0, "CMS star rating", "=" + X("Star rating"), "General", "=" + X("State"), K.AMBER)
    k.card(lk, 1, "Results above expected", f'={X("Above expected")}&" of "&{X("Results")}', "General", "conditions with a result", K.NAVY)
    k.card(lk, 2, "Average vs expected", "=" + X("Average vs expected"), VS, f'="State average: "&TEXT(AVERAGEIFS({R("Vs expected")},{R("State")},{X("State")}),"+0.0%;-0.0%;0.0%")', K.BLUE)
    k.card(lk, 3, "Opportunity score", "=" + X("Opportunity score"), K.INT, f'="Number "&(1+COUNTIFS({H("State")},{X("State")},{H("Opportunity score")},">"&{X("Opportunity score")}))&" of "&COUNTIFS({H("State")},{X("State")})&" in the state"', K.TEAL)
    k.card(lk, 4, "Readmissions", f'=IF({X("Readmissions")}=0,"n/a",{X("Readmissions")})', K.INT, f'="from "&TEXT({X("Discharges")},"#,##0")&" discharges reported"', K.GREEN)
    has = lambda c, i, z: f'=IF(COUNTIFS({P},Calc!$O${i},{R(c)},">=0")=0,"n/a",SUMIFS({R(c)},{P},Calc!$O${i}))'
    k.panel(lk, 7, "Results by condition", [(1, 4, "Condition", 0), (5, 5, "Discharges", 1), (7, 7, "Vs expected", 1), (8, 8, "Score", 1)],
            [[(c, "General", False), (has("Discharges", i, 0), K.INT, False), (f'=IFERROR(Calc!$P${i},"n/a")', VS, True), (has("Opportunity score", i, 0), K.INT, False)] for i, c in enumerate(conds, 2)], height=30, bold_first=0)
    k.bars(lk, "K8", "Readmissions vs expected", "=Calc!$O$2:$O$7", [("Vs expected", "=Calc!$P$2:$P$7", K.RED)], VS, (K.WR, 309), lo=None, neg=K.GREEN, left=.36)

    k.explore(ex, "Explore results", "Click a condition, star rating or region to filter every table and the chart.", {0: 2.5, 1: 26, **{c: 20 for c in range(2, 6)}, 6: 12, 7: 3, 8: 26, **{c: 14 for c in range(9, 13)}, 13: 2.5})
    db.activate(); wb.close()


if __name__ == "__main__":
    d, every = load()
    conds = [LABEL.get(c, c) for c in CONDITIONS]
    K.build(OUT, lambda p: write(p, d, every), sheet="Explore", source="tblResults",
            pivots=[dict(cell="B14", name="BandByCondition", row="Condition", col="Band", values=[("Hospital", "Results", "count", K.INT)], order=conds, col_order=BANDS),
                    dict(cell="I14", name="ByStars", row="Star rating", values=[("Hospital", "Results", "count", K.INT), ("Vs expected", "Average", "avg", VS), ("Opportunity score", "Score", "sum", K.INT)], order=STARS),
                    dict(cell="B26", name="TopStates", row="State", values=[("Opportunity score", "Score", "sum", K.INT), ("Hospital", "Results", "count", K.INT), ("Vs expected", "Average", "avg", VS)], top=10, total="Top 10 total")],
            titles={"B13": "Results by condition and band", "I13": "Results by star rating", "B25": "Ten states with the highest score"},
            slicers={"from": "B4", "to": "M4", "fields": [("Condition", 2, 2.0, 24, conds), ("Star rating", 3, 1.3, 30, STARS), ("Region", 3, 1.3, 30)]},
            chart=dict(pivot="BandByCondition", box=("I25", "M37"), title="Results by condition and band", kind=52, format="#,##0", colors=[K.GREEN, "#8FD69B", K.AMBER, K.RED]))
    bad = [b for b in K.errors(OUT) if not (b[0] == "Calc" and b[1][0] == "P")]  # a hospital can lack a result for some conditions
    assert not bad, bad[:5]
