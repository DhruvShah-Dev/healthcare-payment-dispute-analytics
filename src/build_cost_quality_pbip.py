"""Build the HealthcareCostQuality PBIP: one 12-page report for the whole project.

Pages: overview, payment disputes (2), readmissions, and seven lenses, plus About.
Separate from the IDR-only report (src/build_phase9_pbip.py), which this script never modifies.
Run from the repo root:  python -B src/build_cost_quality_pbip.py
Data: IDR exports under reports/phase*/ and lens CSVs under lenses/*/data/processed (local, gitignored).
"""
from __future__ import annotations

import csv
import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "HealthcareCostQuality"
OUT = ROOT / "powerbi" / NAME
REPORT = OUT / f"{NAME}.Report"
MODEL = OUT / f"{NAME}.SemanticModel"
IDR_REPORT = ROOT / "powerbi" / "HealthcareIDR" / "HealthcareIDR.Report"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"

# Design tokens
NAVY, BLUE, AMBER, TEAL, CORAL, SLATE = "#0F2A43", "#2F80C0", "#E3A008", "#0B7A75", "#D1603D", "#556677"
CANVAS, LINE, GRID, PALE = "#F2F5F8", "#D9E0E8", "#E6EBF1", "#B9CCE0"
NOTE_FILL, NOTE_LINE, NOTE_INK = "#FFF8E6", "#F0DCA6", "#5C4300"
FONT, FONT_BOLD = "Segoe UI", "Segoe UI Semibold"
M_, G_, W_ = 24, 16, 1232                      # margin, gutter, content width
KPI_Y, KPI_H, PANEL_Y, PANEL_H, NOTE_Y, NOTE_H = 88, 88, 192, 464, 668, 40
KPI_W = (W_ - 3 * G_) // 4                      # 296
HALF_W = (W_ - G_) // 2                         # 608

S, I, D = "string", "int64", "double"
R = "reports/"


def lens(l, f): return f"lenses/{l}/data/processed/{f}.csv"


# name: (relative csv, columns, M steps after typing, {column: sortByColumn}, added columns, final step)
TABLES = {
    # ---- payment disputes (IDR exports)
    "IdrTotal": (R + "phase8_2026-12-10_v3/operations_period.csv",
                 {"period": S, "scope": S, "initiations": I, "closures": I, "payment_determinations": I},
                 ['Kept = Table.SelectRows(Typed, each [scope] = "total")'], {}, {}, "Kept"),
    "IdrCategory": (R + "phase8_2026-12-10_v3/operations_period.csv",
                    {"period": S, "scope": S, "payment_determinations": I},
                    ['Kept = Table.SelectRows(Typed, each [scope] <> "total")',
                     'Labeled = Table.TransformColumns(Kept, {{"scope", each if _ = "air_ambulance" then "Air ambulance" else "Emergency / nonemergency", type text}})'],
                    {}, {}, "Labeled"),
    "IdrOutcomes": (R + "phase7_2026-12-10_v2/rates.csv",
                    {"period": S, "category": S, "all_parents": I, "provider_parents": I, "directional_parents": I},
                    ['Kept = Table.SelectRows(Typed, each [period] <> "ALL_PERIODS" and [category] <> "all_categories")',
                     'Labeled = Table.TransformColumns(Kept, {{"category", each if _ = "air_ambulance" then "Air ambulance" else "Emergency / nonemergency", type text}})'],
                    {}, {}, "Labeled"),
    "IdrOffers": (R + "phase6_2026-12-10_v2/distributions.csv",
                  {"period": S, "metric": S, "eligible_rows": I, "median": D},
                  ['Kept = Table.SelectRows(Typed, each [period] <> "ALL")'], {}, {}, "Kept"),
    # ---- readmissions
    "Readmissions": (lens("readmissions", "hospital_readmissions_analytic"),
                     {"condition_short": S, "excess_readmission_ratio": D, "hospital_overall_rating": D},
                     ['Rated = Table.AddColumn(Typed, "rating", each if [hospital_overall_rating] = null then "Not rated" else Text.From(Int64.From([hospital_overall_rating])) & " star", type text)',
                      'Ordered = Table.AddColumn(Rated, "rating_order", each if [hospital_overall_rating] = null then 0 else Int64.From([hospital_overall_rating]), Int64.Type)'],
                     {"rating": "rating_order"}, {"rating": S, "rating_order": I}, "Ordered"),
    # ---- lenses
    "PartDMix": (lens("part_d_spending", "a1_brand_generic_mix"),
                 {"product_type": S, "spend_2024": D, "claims_2024": D, "spend_share": D, "claims_share": D}, [], {}, {}, "Typed"),
    "PartDGap": (lens("part_d_spending", "a4_generic_gap"), {"generic_name": S, "gross_gap_conservative": D},
                 ['Sorted = Table.Sort(Typed, {{"gross_gap_conservative", Order.Descending}})', 'Top = Table.FirstN(Sorted, 12)',
                  'Scaled = Table.AddColumn(Top, "gap_musd", each [gross_gap_conservative] / 1000000, type number)'],
                 {}, {"gap_musd": D}, "Scaled"),
    "NursingQuintile": ("lenses/nursing_home_quality/data/processed/a2_staffing_quintiles.csv",
                        {"staffing_quintile": I, "median_health_score": D},
                        ['Labeled = Table.AddColumn(Typed, "quintile", each "Q" & Text.From([staffing_quintile]), type text)'],
                        {}, {"quintile": S}, "Labeled"),
    "NursingOwnership": (lens("nursing_home_quality", "a1_ownership"),
                         {"ownership": S, "facilities": I, "median_total_nurse_hprd": D, "median_health_score": D}, [], {}, {}, "Typed"),
    "HospitalDRG": (lens("hospital_charge_variation", "a2_drg_spread"),
                    {"drg": S, "discharges": D, "charge_p90_p10": D, "pay_p90_p10": D},
                    ['Sorted = Table.Sort(Typed, {{"discharges", Order.Descending}})', 'Top = Table.FirstN(Sorted, 12)',
                     'Labeled = Table.AddColumn(Top, "drg_label", each "DRG " & [drg], type text)'], {}, {"drg_label": S}, "Labeled"),
    "HospitalOwnership": (lens("hospital_charge_variation", "a4_ownership"),
                          {"ownership": S, "median_relative_markup": D},
                          ['Kept = Table.SelectRows(Typed, each [ownership] <> "Other")'], {}, {}, "Kept"),
    "PaymentTiers": (lens("open_payments_prescribing", "a3_tiers"),
                     {"payment_tier": S, "prescribers": I, "mean_brand_claim_share": D},
                     ['Ordered = Table.AddColumn(Typed, "tier_order", each Number.FromText(Text.Start([payment_tier], 1)), Int64.Type)',
                      'Labeled = Table.AddColumn(Ordered, "tier", each Text.Middle([payment_tier], 2), type text)'],
                     {"tier": "tier_order"}, {"tier_order": I, "tier": S}, "Labeled"),
    "PaymentSpecialty": (lens("open_payments_prescribing", "a4_specialty_paid_vs_unpaid"),
                         {"specialty": S, "prescribers": I, "brand_claim_share_paid": D, "brand_claim_share_unpaid": D},
                         ['Sorted = Table.Sort(Typed, {{"prescribers", Order.Descending}})', 'Top = Table.FirstN(Sorted, 8)'], {}, {}, "Top"),
    "AccessBurden": (lens("access_gaps", "a3_burden_quartiles"),
                     {"burden_quartile": I, "counties": I, "population": D, "pop_share_whole_county_hpsa": D},
                     ['Labeled = Table.AddColumn(Typed, "quartile", each "Q" & Text.From([burden_quartile]), type text)'], {}, {"quartile": S}, "Labeled"),
    "AccessSize": (lens("access_gaps", "a4_size_class"), {"size_class": S, "share_counties_whole_county_hpsa": D},
                   ['Ordered = Table.AddColumn(Typed, "size_order", each Number.FromText(Text.Start([size_class], 1)), Int64.Type)',
                    'Labeled = Table.AddColumn(Ordered, "size", each Text.Middle([size_class], 2), type text)'],
                   {"size": "size_order"}, {"size_order": I, "size": S}, "Labeled"),
    "FaersSignals": (lens("faers_safety_signals", "a2_top_signals"),
                     {"drug": S, "term": S, "cases_with_term": D, "prr": D, "rk": I},
                     ['Kept = Table.SelectRows(Typed, each [rk] <= 3)'], {}, {}, "Kept"),
    "StarsMix": (lens("medicare_advantage_stars", "a1_distribution"),
                 {"star_year": I, "bucket": S, "contracts": I, "enrollment_share": D},
                 ['Recent = Table.SelectRows(Typed, each [star_year] >= 2025 and [enrollment_share] <> null)',
                  'Ordered = Table.AddColumn(Recent, "bucket_order", each Number.FromText(Text.Start([bucket], 1)), Int64.Type)',
                  'Labeled = Table.AddColumn(Ordered, "rating", each Text.Middle([bucket], 2), type text)',
                  'Year = Table.AddColumn(Labeled, "star_year_label", each Text.From([star_year]), type text)'],
                 {"rating": "bucket_order"}, {"bucket_order": I, "rating": S, "star_year_label": S}, "Year"),
    "StarsGrowth": (lens("medicare_advantage_stars", "a2_growth_by_rating"),
                    {"star_year": I, "bucket": S, "median_log_growth": D},
                    ['Ordered = Table.AddColumn(Typed, "bucket_order", each Number.FromText(Text.Start([bucket], 1)), Int64.Type)',
                     'Labeled = Table.AddColumn(Ordered, "rating", each Text.Middle([bucket], 2), type text)',
                     'Year = Table.AddColumn(Labeled, "star_year_label", each Text.From([star_year]), type text)'],
                    {"rating": "bucket_order"}, {"bucket_order": I, "rating": S, "star_year_label": S}, "Year"),
}
PERCENT = {"spend_share", "claims_share", "mean_brand_claim_share", "pop_share_whole_county_hpsa",
           "share_counties_whole_county_hpsa", "brand_claim_share_paid", "brand_claim_share_unpaid",
           "enrollment_share", "median_log_growth"}

PAGE_GUIDE = [
    ("Payment disputes", "Dispute activity", "How many federal payment disputes start, close and reach a payment decision each quarter?"),
    ("Payment disputes", "Outcomes and offers", "Who wins clear decisions, and how far apart are the two sides' offers?"),
    ("Hospital quality", "Readmissions", "Where do hospitals exceed the CMS readmission benchmark?"),
    ("Medicare cost", "Part D spending", "How much of Part D claims and spending is brand vs generic?"),
    ("Quality and staffing", "Nursing homes", "How do staffing and inspection results differ by ownership?"),
    ("Medicare cost", "Hospital charges", "How much do list charges and payments vary between hospitals?"),
    ("Industry influence", "Industry payments", "Is receiving industry payments linked to more brand prescribing?"),
    ("Access to care", "Access gaps", "Where do primary-care shortages overlap with health burden?"),
    ("Drug safety", "Safety signals", "Which adverse events are reported disproportionately for common drugs?"),
    ("Medicare Advantage", "Medicare Advantage", "Where is enrollment concentrated and how does growth vary by rating?"),
]

# Measures reference: (name, DAX, format)
MEASURES = {
    "IdrTotal": [
        ("Disputes started", "SUM('IdrTotal'[initiations])", "#,##0"),
        ("Disputes closed", "SUM('IdrTotal'[closures])", "#,##0"),
        ("Payment decisions", "SUM('IdrTotal'[payment_determinations])", "#,##0"),
        ("Closed per started", "DIVIDE([Disputes closed], [Disputes started])", "0.0%"),
    ],
    "IdrCategory": [("Decisions by type", "SUM('IdrCategory'[payment_determinations])", "#,##0")],
    "IdrOutcomes": [
        ("Provider share of clear decisions", "DIVIDE(SUM('IdrOutcomes'[provider_parents]), SUM('IdrOutcomes'[directional_parents]))", "0.0%"),
        ("Clear decisions", "SUM('IdrOutcomes'[directional_parents])", "#,##0"),
        ("Directional coverage", "DIVIDE(SUM('IdrOutcomes'[directional_parents]), SUM('IdrOutcomes'[all_parents]))", "0.0%"),
    ],
    "IdrOffers": [
        ("Median offer gap (USD)", "IF(HASONEVALUE('IdrOffers'[period]), CALCULATE(MAX('IdrOffers'[median]), 'IdrOffers'[metric] = \"offer_gap_abs_usd\"))", "$#,##0"),
        ("Median offer / QPA", "IF(HASONEVALUE('IdrOffers'[period]), CALCULATE(MAX('IdrOffers'[median]), 'IdrOffers'[metric] = \"prevailing_to_qpa_ratio\"))", "0.00"),
        ("Usable offer records", "CALCULATE(SUM('IdrOffers'[eligible_rows]), 'IdrOffers'[metric] = \"offer_gap_abs_usd\")", "#,##0"),
    ],
    "Readmissions": [
        ("Results with a ratio", "COUNT('Readmissions'[excess_readmission_ratio])", "#,##0"),
        ("Share above benchmark", "DIVIDE(CALCULATE(COUNT('Readmissions'[excess_readmission_ratio]), 'Readmissions'[excess_readmission_ratio] > 1), COUNT('Readmissions'[excess_readmission_ratio]))", "0.0%"),
        ("Difference vs benchmark", "AVERAGE('Readmissions'[excess_readmission_ratio]) - 1", "+0.0%;-0.0%;0.0%"),
        ("1-star difference", "CALCULATE([Difference vs benchmark], 'Readmissions'[rating_order] = 1)", "+0.0%;-0.0%;0.0%"),
        ("5-star difference", "CALCULATE([Difference vs benchmark], 'Readmissions'[rating_order] = 5)", "+0.0%;-0.0%;0.0%"),
    ],
    "PartDMix": [
        ("Share of claims", "SUM('PartDMix'[claims_share])", "0.0%"),
        ("Share of spend", "SUM('PartDMix'[spend_share])", "0.0%"),
        ("Generic share of claims", "CALCULATE(SUM('PartDMix'[claims_share]), 'PartDMix'[product_type] = \"Generic-labeled\")", "0.0%"),
        ("Generic share of spend", "CALCULATE(SUM('PartDMix'[spend_share]), 'PartDMix'[product_type] = \"Generic-labeled\")", "0.0%"),
        ("Part D spending", "SUM('PartDMix'[spend_2024])", "$#,##0"),
        ("Part D claims", "SUM('PartDMix'[claims_2024])", "#,##0"),
    ],
    "PartDGap": [("Gross gap ($M)", "SUM('PartDGap'[gap_musd])", "$#,##0")],
    "NursingQuintile": [("Median survey score", "AVERAGE('NursingQuintile'[median_health_score])", "0")],
    "NursingOwnership": [
        ("Nurse hours per resident day", "AVERAGE('NursingOwnership'[median_total_nurse_hprd])", "0.00"),
        ("Survey score by ownership", "AVERAGE('NursingOwnership'[median_health_score])", "0"),
        ("For-profit nurse hours", "CALCULATE(AVERAGE('NursingOwnership'[median_total_nurse_hprd]), 'NursingOwnership'[ownership] = \"For profit\")", "0.00"),
        ("Non-profit nurse hours", "CALCULATE(AVERAGE('NursingOwnership'[median_total_nurse_hprd]), 'NursingOwnership'[ownership] = \"Non profit\")", "0.00"),
        ("For-profit survey score", "CALCULATE(AVERAGE('NursingOwnership'[median_health_score]), 'NursingOwnership'[ownership] = \"For profit\")", "0"),
        ("Non-profit survey score", "CALCULATE(AVERAGE('NursingOwnership'[median_health_score]), 'NursingOwnership'[ownership] = \"Non profit\")", "0"),
    ],
    "HospitalDRG": [
        ("Charge spread (P90/P10)", "AVERAGE('HospitalDRG'[charge_p90_p10])", "0.0\"x\""),
        ("Payment spread (P90/P10)", "AVERAGE('HospitalDRG'[pay_p90_p10])", "0.0\"x\""),
    ],
    "HospitalOwnership": [
        ("Charge-to-payment index", "AVERAGE('HospitalOwnership'[median_relative_markup])", "0.00"),
        ("For-profit index", "CALCULATE(AVERAGE('HospitalOwnership'[median_relative_markup]), 'HospitalOwnership'[ownership] = \"For-profit\")", "0.00"),
        ("Non-profit index", "CALCULATE(AVERAGE('HospitalOwnership'[median_relative_markup]), 'HospitalOwnership'[ownership] = \"Non-profit\")", "0.00"),
    ],
    "PaymentTiers": [
        ("Brand share of claims", "AVERAGE('PaymentTiers'[mean_brand_claim_share])", "0.0%"),
        ("Brand share, no payments", "CALCULATE(AVERAGE('PaymentTiers'[mean_brand_claim_share]), 'PaymentTiers'[tier_order] = 0)", "0.0%"),
        ("Brand share, $10k+ payments", "CALCULATE(AVERAGE('PaymentTiers'[mean_brand_claim_share]), 'PaymentTiers'[tier_order] = 4)", "0.0%"),
        ("Prescribers matched", "SUM('PaymentTiers'[prescribers])", "#,##0"),
        ("Prescribers with a payment", "DIVIDE(CALCULATE(SUM('PaymentTiers'[prescribers]), 'PaymentTiers'[tier_order] > 0), SUM('PaymentTiers'[prescribers]))", "0.0%"),
    ],
    "PaymentSpecialty": [
        ("Brand share, paid", "AVERAGE('PaymentSpecialty'[brand_claim_share_paid])", "0.0%"),
        ("Brand share, unpaid", "AVERAGE('PaymentSpecialty'[brand_claim_share_unpaid])", "0.0%"),
    ],
    "AccessBurden": [
        ("Residents in shortage areas", "SUM('AccessBurden'[pop_share_whole_county_hpsa])", "0.0%"),
        ("Lowest-burden quartile", "CALCULATE(SUM('AccessBurden'[pop_share_whole_county_hpsa]), 'AccessBurden'[burden_quartile] = 1)", "0.0%"),
        ("Highest-burden quartile", "CALCULATE(SUM('AccessBurden'[pop_share_whole_county_hpsa]), 'AccessBurden'[burden_quartile] = 4)", "0.0%"),
        ("Counties covered", "SUM('AccessBurden'[counties])", "#,##0"),
        ("Residents covered", "SUM('AccessBurden'[population])", "#,##0"),
    ],
    "AccessSize": [("Counties in shortage areas", "SUM('AccessSize'[share_counties_whole_county_hpsa])", "0%")],
    "FaersSignals": [
        ("Reporting ratio (PRR)", "IF(ISINSCOPE('FaersSignals'[term]), AVERAGE('FaersSignals'[prr]))", "0.0"),
        ("Cases", "SUM('FaersSignals'[cases_with_term])", "#,##0"),
        ("Drugs screened", "DISTINCTCOUNT('FaersSignals'[drug])", "0"),
        ("Signals shown", "COUNTROWS('FaersSignals')", "0"),
        ("Highest reporting ratio", "MAX('FaersSignals'[prr])", "#,##0"),
    ],
    "StarsMix": [
        ("Enrollment share", "SUM('StarsMix'[enrollment_share])", "0%"),
        ("Share in 4+ stars, latest year", "CALCULATE(SUM('StarsMix'[enrollment_share]), 'StarsMix'[bucket_order] >= 4, 'StarsMix'[star_year] = MAX('StarsMix'[star_year]))", "0%"),
        ("Rated contracts, latest year", "CALCULATE(SUM('StarsMix'[contracts]), 'StarsMix'[star_year] = MAX('StarsMix'[star_year]))", "#,##0"),
    ],
    "StarsGrowth": [
        ("Median enrollment growth", "AVERAGE('StarsGrowth'[median_log_growth])", "+0.0%;-0.0%;0.0%"),
        ("4.0 growth, latest year", "CALCULATE(AVERAGE('StarsGrowth'[median_log_growth]), 'StarsGrowth'[rating] = \"4.0\", 'StarsGrowth'[star_year] = MAX('StarsGrowth'[star_year]))", "+0.0%;-0.0%;0.0%"),
        ("3.5 growth, latest year", "CALCULATE(AVERAGE('StarsGrowth'[median_log_growth]), 'StarsGrowth'[rating] = \"3.5\", 'StarsGrowth'[star_year] = MAX('StarsGrowth'[star_year]))", "+0.0%;-0.0%;0.0%"),
    ],
}


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_model() -> None:
    definition = MODEL / "definition"
    (definition / "tables").mkdir(parents=True, exist_ok=True)
    write_json(MODEL / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}})
    (definition / "database.tmdl").write_text(
        f"database {NAME}\n\tcompatibilityLevel: 1702\n\tcompatibilityMode: powerBI\n\tlanguage: 1033\n", encoding="utf-8")
    model = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
             "\tsourceQueryCulture: en-US", "\tdiscourageImplicitMeasures", ""]
    model += [f"ref table {n}" for n in list(TABLES) + ["PageGuide"]] + ["", "ref expression DataRoot", ""]
    (definition / "model.tmdl").write_text("\n".join(model), encoding="utf-8")
    root_m = str(ROOT).replace('"', '""')
    (definition / "expressions.tmdl").write_text(
        f'expression DataRoot = "{root_m}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n', encoding="utf-8")
    for name, (rel, columns, steps, sorts, added, final) in TABLES.items():
        path = ROOT / rel
        if not path.exists():
            raise SystemExit(f"Missing {path}")
        with path.open(encoding="utf-8", newline="") as s:
            reader = csv.DictReader(s)
            missing = set(columns) - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"{name}: missing columns {missing}")
            if next(reader, None) is None:
                raise ValueError(f"{name}: empty source")
        lines = [f"table {name}"]
        for column, dtype in (dict(columns) | added).items():
            lines += [f"\tcolumn {column}", f"\t\tdataType: {dtype}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {column}"]
            if column in PERCENT:
                lines.append("\t\tformatString: 0.0%")
            if column in sorts:
                lines.append(f"\t\tsortByColumn: {sorts[column]}")
            lines.append("")
        for measure, expression, fmt in MEASURES.get(name, []):
            lines += [f"\tmeasure '{measure}' = {expression}", f"\t\tformatString: {fmt}", ""]
        typed = ", ".join(f'{{"{c}", {"type text" if t == S else "Int64.Type" if t == I else "type number"}}}' for c, t in columns.items())
        quoted = ", ".join('"' + c + '"' for c in columns)
        m = [f'Source = Csv.Document(File.Contents(DataRoot & "\\{rel.replace("/", chr(92))}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv])',
             'Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])',
             f'Selected = Table.SelectColumns(Promoted, {{{quoted}}}, MissingField.Error)',
             f'Typed = Table.TransformColumnTypes(Selected, {{{typed}}}, "en-US")'] + steps
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet"]
        lines += [f"\t\t\t    {x}{',' if i < len(m) - 1 else ''}" for i, x in enumerate(m)]
        lines += ["\t\t\tin", f"\t\t\t    {final}", ""]
        (definition / "tables" / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")
    # Static navigation table
    rows = ", ".join("{" + ", ".join('"' + v.replace('"', '""') + '"' for v in r) + "}" for r in PAGE_GUIDE)
    guide = ["table PageGuide"]
    for c, label in (("Area", "Area"), ("Page", "Page"), ("Question", "Question")):
        guide += [f"\tcolumn {c}", "\t\tdataType: string", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}", ""]
    guide += ["\tpartition PageGuide = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet",
              f'\t\t\t    Source = #table(type table [Area = text, Page = text, Question = text], {{{rows}}})',
              "\t\t\tin", "\t\t\t    Source", ""]
    (definition / "tables" / "PageGuide.tmdl").write_text("\n".join(guide), encoding="utf-8")


# ---------------------------------------------------------------- report helpers
def lit(v: str) -> dict: return {"expr": {"Literal": {"Value": v}}}
def solid(c: str) -> dict: return {"solid": {"color": lit(f"'{c}'")}}


def ref(table, name, kind):
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
            "queryRef": f"{table}.{name}", "nativeQueryRef": name}


def col(t, n): return (t, n, "Column")
def mea(t, n): return (t, n, "Measure")


def pad(top=0, right=0, bottom=0, left=0) -> dict:
    return {"padding": [{"properties": {"top": lit(f"{top}D"), "right": lit(f"{right}D"),
                                         "bottom": lit(f"{bottom}D"), "left": lit(f"{left}D")}}]}


def panel_box(fill="#FFFFFF", line=LINE, radius=6) -> dict:
    out = {"background": [{"properties": {"show": lit("true"), "color": solid(fill), "transparency": lit("0D")}}]}
    if line:
        out["border"] = [{"properties": {"show": lit("true"), "color": solid(line), "radius": lit(f"{radius}D"), "width": lit("1D")}}]
    return out


def add(page: Path, name: str, kind: str, pos: tuple, roles=None, *, text=None, fill=None, line=None, radius=6,
        title=None, subtitle=None, alt=None, color=None, accent=NAVY, units="1D", precision="1L",
        inner_pad=None, align=None) -> None:
    x, y, w, h = pos
    v = {"$schema": SCHEMA + "visualContainer/2.9.0/schema.json", "name": name,
         "position": {"x": x, "y": y, "z": 2 if name.endswith("_accent") else 1, "height": h, "width": w, "tabOrder": 0},
         "visual": {"visualType": kind, "drillFilterOtherVisuals": False}}
    objects = v["visual"].setdefault("objects", {})
    if roles:
        v["visual"]["query"] = {"queryState": {r: {"projections": [ref(*f) for f in fs]} for r, fs in roles.items()}}
        if kind == "barChart":
            t, p, k = roles["Y"][0]
            v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": {k: {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}},
                                                                 "direction": "Descending"}], "isDefaultSort": False}
    if kind == "card":
        objects["labels"] = [{"properties": {"labelDisplayUnits": lit(units), "labelPrecision": lit(precision), "color": solid(accent),
                                             "fontSize": lit("26D"), "fontFamily": lit(f"'{FONT_BOLD}'")}}]
        objects["categoryLabels"] = [{"properties": {"show": lit("true"), "color": solid(SLATE), "fontSize": lit("12D"),
                                                     "fontFamily": lit(f"'{FONT}'")}}]
    if kind in ("barChart", "clusteredColumnChart", "lineChart"):
        multi = len(roles.get("Y", [])) > 1 or "Series" in roles
        axis = {"showAxisTitle": lit("false"), "labelColor": solid(SLATE), "fontSize": lit("11D"), "gridlineColor": solid(GRID)}
        if kind == "barChart":
            axis |= {"show": lit("false"), "gridlineShow": lit("false")}
        if kind == "lineChart":
            axis["start"] = lit("0D")
        objects["valueAxis"] = [{"properties": axis}]
        objects["categoryAxis"] = [{"properties": {"showAxisTitle": lit("false"), "labelColor": solid(SLATE), "fontSize": lit("11D")}}]
        objects["legend"] = [{"properties": {"show": lit("true" if multi else "false"), "position": lit("'Top'"),
                                             "fontSize": lit("11D"), "labelColor": solid(SLATE)}}]
        if kind == "lineChart":
            objects["lineStyles"] = [{"properties": {"strokeWidth": lit("3D")}}]
        else:
            objects["labels"] = [{"properties": {"show": lit("true"), "color": solid(NAVY), "fontSize": lit("11D")}}]
        if color and not multi:
            objects["dataPoint"] = [{"properties": {"defaultColor": solid(color)}}]
    if kind == "tableEx":
        objects["columnHeaders"] = [{"properties": {"backColor": solid(NAVY), "fontColor": solid("#FFFFFF"), "fontSize": lit("12D"),
                                                    "fontFamily": lit(f"'{FONT_BOLD}'")}}]
        objects["values"] = [{"properties": {"fontSize": lit("12D"), "fontColorPrimary": solid(NAVY), "backColorPrimary": solid("#FFFFFF"),
                                             "backColorSecondary": solid("#F6F8FB")}}]
        objects["grid"] = [{"properties": {"gridVertical": lit("false"), "gridHorizontal": lit("true"),
                                           "gridHorizontalColor": solid(GRID), "rowPadding": lit("5D")}}]
    if kind == "slicer":
        objects["data"] = [{"properties": {"mode": lit("'Dropdown'")}}]
        objects["header"] = [{"properties": {"show": lit("false")}}]
        objects["items"] = [{"properties": {"fontSize": lit("12D"), "fontColor": solid(NAVY)}}]
    if isinstance(text, str):
        text = [(text, 13, SLATE, FONT)]
    if text is not None:
        objects["general"] = [{"properties": {"paragraphs": [
            {"horizontalTextAlignment": align or "left",
             "textRuns": [{"value": t, "textStyle": {"fontFamily": f, "fontSize": f"{s}px", "color": c}}]} for t, s, c, f in text]}}]
        c = panel_box(fill, line, radius) if fill else {}
        if inner_pad:
            c |= pad(*inner_pad)
        if c:
            v["visual"]["visualContainerObjects"] = c
    elif kind != "textbox":
        c = panel_box() | (pad(4, 16, 4, 16) if kind == "card" else pad(12, 16, 12, 16))
        c["general"] = [{"properties": {"altText": lit(f"'{(alt or title or name).replace(chr(39), '')}'")}}]
        if title:
            t = {"show": lit("true"), "text": lit(f"'{title}'"), "fontColor": solid(NAVY), "fontSize": lit("14D"),
                 "fontFamily": lit(f"'{FONT_BOLD}'"), "alignment": lit("'left'")}
            c["title"] = [{"properties": t}]
            if subtitle:
                c["subTitle"] = [{"properties": {"show": lit("true"), "text": lit(f"'{subtitle}'"), "fontColor": solid(SLATE),
                                                 "fontSize": lit("11D"), "alignment": lit("'left'")}}]
        else:
            c["title"] = [{"properties": {"show": lit("false")}}]
        v["visual"]["visualContainerObjects"] = c
    write_json(page / "visuals" / name / "visual.json", v)


def chrome(page: Path, title: str, subtitle: str, source: str, note: str) -> None:
    add(page, "title", "textbox", (0, 0, 1280, 72),
        text=[(title, 22, "#FFFFFF", FONT_BOLD), (subtitle, 12, PALE, FONT)], fill=NAVY, line=None, radius=0, inner_pad=(10, 24, 6, 24))
    add(page, "note", "textbox", (M_, NOTE_Y, W_, NOTE_H),
        text=[(f"Source: {source}  Note: {note}", 11, NOTE_INK, FONT)], fill=NOTE_FILL, line=NOTE_LINE, inner_pad=(8, 14, 6, 14))


def kpis(page: Path, items: list[tuple], y: int = KPI_Y) -> None:
    """items: (name, measure_ref, accent, alt, units, precision)"""
    for i, (name, mref, accent, alt, units, prec) in enumerate(items):
        x = M_ + i * (KPI_W + G_)
        add(page, name, "card", (x, y, KPI_W, KPI_H), {"Values": [mref]}, alt=alt, accent=accent, units=units, precision=prec,
            title=None)
        add(page, f"{name}_accent", "textbox", (x, y, 5, KPI_H), text=" ", fill=accent, line=None, radius=0)


def patch(page: Path, name: str, change) -> None:
    path = page / "visuals" / name / "visual.json"
    v = json.loads(path.read_text(encoding="utf-8"))
    change(v["visual"])
    write_json(path, v)


def fit_signals_table(visual: dict) -> None:
    """Short headers and fixed widths, so all four columns fit without sideways scrolling."""
    layout = [("Drug", 125), ("Reaction", 235), ("Cases", 70), ("Ratio (PRR)", 105)]
    widths = []
    for item, (label, width) in zip(visual["query"]["queryState"]["Values"]["projections"], layout, strict=True):
        item["displayName"] = label
        widths.append({"properties": {"value": lit(f"{width}D")}, "selector": {"metadata": item["queryRef"]}})
    visual["objects"]["columnWidth"] = widths


def hide_air_ambulance_labels(visual: dict) -> None:
    """The air ambulance bars are tiny, so their labels overlap; values stay in the tooltip."""
    scope = ref("IdrCategory", "scope", "Column")["field"]
    visual["objects"]["labels"].append({"properties": {"showSeries": lit("false")}, "selector": {"data": [{"scopeId": {
        "Comparison": {"ComparisonKind": 0, "Left": scope, "Right": {"Literal": {"Value": "'Air ambulance'"}}}}}]}})


def page_ids():
    return [("overview", "Overview"), ("idr_activity", "Dispute activity"), ("idr_outcomes", "Outcomes and offers"),
            ("readmissions", "Readmissions"), ("part_d", "Part D spending"), ("nursing", "Nursing homes"),
            ("hospital", "Hospital charges"), ("payments", "Industry payments"), ("access", "Access gaps"),
            ("faers", "Safety signals"), ("stars", "Medicare Advantage"), ("about", "About the data")]


def build_report() -> None:
    shutil.rmtree(REPORT, ignore_errors=True)
    shutil.copytree(IDR_REPORT / "StaticResources", REPORT / "StaticResources")
    theme_path = REPORT / "StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU10.json"
    theme = json.loads(theme_path.read_text(encoding="utf-8"))
    theme.update({"dataColors": [BLUE, AMBER, TEAL, NAVY, CORAL, "#795AA5", "#567D53", "#8794A1"],
                  "foreground": NAVY, "foregroundNeutralSecondary": SLATE, "tableAccent": TEAL})
    write_json(theme_path, theme)
    for f in ("report.json", "version.json"):
        (REPORT / "definition").mkdir(parents=True, exist_ok=True)
        shutil.copy(IDR_REPORT / "definition" / f, REPORT / "definition" / f)
    write_json(REPORT / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    for folder, kind in ((REPORT, "Report"), (MODEL, "SemanticModel")):
        write_json(folder / ".platform", {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": NAME},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{NAME}/{kind}"))}})
    write_json(OUT / f"{NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    pages = page_ids()
    write_json(REPORT / "definition/pages/pages.json", {"$schema": SCHEMA + "pagesMetadata/1.1.0/schema.json",
                                                         "pageOrder": [p for p, _ in pages], "activePageName": pages[0][0]})
    for pid, title in pages:
        write_json(REPORT / "definition/pages" / pid / "page.json", {
            "$schema": SCHEMA + "page/2.1.0/schema.json", "name": pid, "displayName": title, "displayOption": "FitToPage",
            "height": 720, "width": 1280,
            "objects": {"background": [{"properties": {"color": solid(CANVAS), "transparency": lit("0D")}}]}})
    pg = lambda pid: REPORT / "definition/pages" / pid
    L = (M_, PANEL_Y, HALF_W, PANEL_H)
    Rt = (M_ + HALF_W + G_, PANEL_Y, HALF_W, PANEL_H)
    A, B, C, Dk = BLUE, AMBER, TEAL, NAVY

    # 1 Overview ---------------------------------------------------------
    p = pg("overview")
    chrome(p, "Healthcare cost and quality", "Public US healthcare data: payment disputes, Medicare spending, quality, access and safety.",
           "CMS, CDC, FDA and HRSA public files.", "Headline measures only; each page carries its own definitions and limits. Descriptive, not causal.")
    kpis(p, [("k_disputes", mea("IdrTotal", "Disputes started"), A, "Federal payment disputes started, 2023 to 2025.", "1000000D", "1L"),
             ("k_provider", mea("IdrOutcomes", "Provider share of clear decisions"), B, "Share of clear decisions won by the provider.", "1D", "1L"),
             ("k_readm", mea("Readmissions", "Share above benchmark"), C, "Share of hospital-condition results above the readmission benchmark.", "1D", "1L"),
             ("k_generic", mea("PartDMix", "Generic share of claims"), Dk, "Generic-labeled share of Part D claims.", "1D", "1L")])
    kpis(p, [("k_charge", mea("HospitalDRG", "Charge spread (P90/P10)"), A, "Average spread in hospital list charges.", "1D", "1L"),
             ("k_brand", mea("PaymentTiers", "Prescribers with a payment"), B, "Share of Part D prescribers who received an industry payment.", "1D", "1L"),
             ("k_access", mea("AccessBurden", "Highest-burden quartile"), C, "Share of residents in shortage areas, highest burden quartile.", "1D", "1L"),
             ("k_stars", mea("StarsMix", "Share in 4+ stars, latest year"), Dk, "Share of rated enrollment in 4+ star contracts.", "1D", "0L")],
         y=KPI_Y + KPI_H + G_)
    add(p, "guide", "tableEx", (M_, 296, W_, 360), {"Values": [col("PageGuide", "Area"), col("PageGuide", "Page"), col("PageGuide", "Question")]},
        title="What each page answers", subtitle="Use the page tabs at the bottom of the window to navigate.",
        alt="Guide to the report pages and the question each one answers.")

    # 2 Dispute activity -------------------------------------------------
    p = pg("idr_activity")
    chrome(p, "Payment disputes: activity", "Federal independent dispute resolution, 2023 Q1 to 2025 Q4.",
           "CMS Federal IDR public use files and published summary tables.",
           "A dispute can appear in more than one quarter. Quarterly closed and started counts are not a cohort resolution rate.")
    kpis(p, [("started", mea("IdrTotal", "Disputes started"), A, "Published disputes started.", "1000000D", "1L"),
             ("closed", mea("IdrTotal", "Disputes closed"), Dk, "Published disputes closed.", "1000000D", "1L"),
             ("decisions", mea("IdrTotal", "Payment decisions"), C, "Published payment determinations.", "1000000D", "1L"),
             ("ratio", mea("IdrTotal", "Closed per started"), B, "Disputes closed divided by disputes started over the whole period.", "1D", "1L")])
    add(p, "trend", "lineChart", L, {"Category": [col("IdrTotal", "period")],
        "Y": [mea("IdrTotal", "Disputes started"), mea("IdrTotal", "Disputes closed")]},
        title="Disputes started and closed", subtitle="Count per quarter", alt="Published disputes started and closed by quarter.")
    add(p, "by_type", "clusteredColumnChart", Rt, {"Category": [col("IdrCategory", "period")], "Series": [col("IdrCategory", "scope")],
        "Y": [mea("IdrCategory", "Decisions by type")]},
        title="Payment decisions by dispute type", subtitle="Count per quarter; labels show emergency / nonemergency",
        alt="Payment determinations by quarter and dispute type.")
    patch(p, "by_type", hide_air_ambulance_labels)

    # 3 Outcomes and offers ----------------------------------------------
    p = pg("idr_outcomes")
    chrome(p, "Payment disputes: outcomes and offers", "Who wins clear decisions, and how far apart the offers are.",
           "CMS Federal IDR public use files (outcomes and offer fields).",
           "Defaults are included. Offer figures cover eligible single-item records only. Medians are descriptive, not a ranking of payers or providers.")
    kpis(p, [("share", mea("IdrOutcomes", "Provider share of clear decisions"), A, "Provider share of clear decisions.", "1D", "1L"),
             ("clear", mea("IdrOutcomes", "Clear decisions"), Dk, "Decisions that clearly selected the provider or the payer.", "1000000D", "2L"),
             ("coverage", mea("IdrOutcomes", "Directional coverage"), C, "Share of decisions that clearly selected one side.", "1D", "1L"),
             ("usable", mea("IdrOffers", "Usable offer records"), B, "Records with usable offer amounts.", "1000000D", "2L")])
    add(p, "provider", "lineChart", L, {"Category": [col("IdrOutcomes", "period")], "Series": [col("IdrOutcomes", "category")],
        "Y": [mea("IdrOutcomes", "Provider share of clear decisions")]},
        title="Provider share of clear decisions", subtitle="Percent per quarter, by dispute type", alt="Provider share of clear decisions by quarter and dispute type.")
    add(p, "gap", "clusteredColumnChart", Rt, {"Category": [col("IdrOffers", "period")], "Y": [mea("IdrOffers", "Median offer gap (USD)")]},
        title="Median absolute offer gap", subtitle="US dollars per quarter, eligible single-item records", alt="Median absolute difference between the two sides' offers by quarter.", color=A)

    # 4 Readmissions -----------------------------------------------------
    p = pg("readmissions")
    chrome(p, "Hospital readmissions", "CMS Hospital Readmissions Reduction Program, hospital-condition results.",
           "CMS Provider Data Catalog: HRRP and Hospital General Information.",
           "Ratio above 1.00 means more readmissions than expected for that hospital's patients. Differences are averages across results, not hospital rankings.")
    kpis(p, [("n", mea("Readmissions", "Results with a ratio"), Dk, "Hospital-condition results with a numeric ratio.", "1D", "0L"),
             ("above", mea("Readmissions", "Share above benchmark"), A, "Share of results above the 1.00 benchmark.", "1D", "1L"),
             ("one", mea("Readmissions", "1-star difference"), CORAL, "Average ratio difference from benchmark, 1-star hospitals.", "1D", "1L"),
             ("five", mea("Readmissions", "5-star difference"), C, "Average ratio difference from benchmark, 5-star hospitals.", "1D", "1L")])
    add(p, "cond", "barChart", L, {"Category": [col("Readmissions", "condition_short")], "Y": [mea("Readmissions", "Share above benchmark")]},
        title="Results above benchmark, by condition", subtitle="Percent of hospital results", alt="Share of hospital results above the readmission benchmark by condition.", color=A)
    add(p, "rating", "clusteredColumnChart", Rt, {"Category": [col("Readmissions", "rating")], "Y": [mea("Readmissions", "Difference vs benchmark")]},
        title="Readmission ratio vs benchmark, by hospital star rating", subtitle="Average difference from 1.00",
        alt="Average difference from the readmission benchmark by overall hospital star rating.", color=A)

    # 5 Part D -----------------------------------------------------------
    p = pg("part_d")
    chrome(p, "Medicare Part D spending", "Brand-labeled vs generic-labeled products, 2024.",
           "CMS Medicare Part D Spending by Drug and Prescribers.",
           "Brand or generic is inferred from product names. The gross gap is before rebates and is not a savings estimate.")
    kpis(p, [("spend", mea("PartDMix", "Part D spending"), Dk, "Total Part D spending, 2024.", "1000000000D", "0L"),
             ("claims", mea("PartDMix", "Part D claims"), A, "Total Part D claims, 2024.", "1000000000D", "2L"),
             ("gclaims", mea("PartDMix", "Generic share of claims"), C, "Generic-labeled share of claims.", "1D", "1L"),
             ("gspend", mea("PartDMix", "Generic share of spend"), B, "Generic-labeled share of spending.", "1D", "1L")])
    add(p, "mix", "clusteredColumnChart", L, {"Category": [col("PartDMix", "product_type")],
        "Y": [mea("PartDMix", "Share of claims"), mea("PartDMix", "Share of spend")]},
        title="Share of claims and spending", subtitle="Percent of Part D total", alt="Brand-labeled and generic-labeled share of claims and spending.")
    add(p, "gap", "barChart", Rt, {"Category": [col("PartDGap", "generic_name")], "Y": [mea("PartDGap", "Gross gap ($M)")]},
        title="Largest gross brand-vs-generic gaps", subtitle="Million US dollars, twelve molecules", alt="Twelve molecules with the largest conservative gross gap.", color=A)

    # 6 Nursing homes ----------------------------------------------------
    p = pg("nursing")
    chrome(p, "Nursing home staffing and inspections", "Facility-level medians by ownership and staffing level.",
           "CMS Provider Data Catalog nursing home files.",
           "Associations, not causation. A higher survey score means more deficiencies. Facilities are grouped by ownership type; no operators are ranked.")
    kpis(p, [("fp_h", mea("NursingOwnership", "For-profit nurse hours"), B, "Median nurse hours per resident day, for-profit.", "1D", "2L"),
             ("np_h", mea("NursingOwnership", "Non-profit nurse hours"), A, "Median nurse hours per resident day, non-profit.", "1D", "2L"),
             ("fp_s", mea("NursingOwnership", "For-profit survey score"), B, "Median health survey score, for-profit.", "1D", "0L"),
             ("np_s", mea("NursingOwnership", "Non-profit survey score"), A, "Median health survey score, non-profit.", "1D", "0L")])
    add(p, "quintile", "clusteredColumnChart", L, {"Category": [col("NursingQuintile", "quintile")], "Y": [mea("NursingQuintile", "Median survey score")]},
        title="Inspection score by staffing quintile", subtitle="Median survey score; Q1 = fewest nurse hours", alt="Median health survey score by staffing quintile.", color=A)
    add(p, "owner", "clusteredColumnChart", Rt, {"Category": [col("NursingOwnership", "ownership")], "Y": [mea("NursingOwnership", "Survey score by ownership")]},
        title="Inspection score by ownership", subtitle="Median survey score", alt="Median health survey score by ownership type.", color=A)

    # 7 Hospital charges -------------------------------------------------
    p = pg("hospital")
    chrome(p, "Hospital charge variation", "Medicare inpatient, 2024: spread between hospitals for the same diagnosis group.",
           "CMS Medicare Inpatient Hospitals by Provider and Service; Hospital General Information.",
           "Charges are list prices, not amounts paid. Spread is the 90th over the 10th percentile hospital, averaged over the 12 highest-volume groups.")
    kpis(p, [("cs", mea("HospitalDRG", "Charge spread (P90/P10)"), B, "Average spread in list charges.", "1D", "1L"),
             ("ps", mea("HospitalDRG", "Payment spread (P90/P10)"), A, "Average spread in Medicare payments.", "1D", "1L"),
             ("fp", mea("HospitalOwnership", "For-profit index"), B, "Charge-to-payment index, for-profit hospitals.", "1D", "2L"),
             ("np", mea("HospitalOwnership", "Non-profit index"), A, "Charge-to-payment index, non-profit hospitals.", "1D", "2L")])
    add(p, "drg", "clusteredColumnChart", L, {"Category": [col("HospitalDRG", "drg_label")],
        "Y": [mea("HospitalDRG", "Charge spread (P90/P10)"), mea("HospitalDRG", "Payment spread (P90/P10)")]},
        title="Spread by diagnosis group", subtitle="90th / 10th percentile hospital, 12 highest-volume groups", alt="Charge and payment spread for the 12 highest-volume diagnosis groups.")
    add(p, "markup", "clusteredColumnChart", Rt, {"Category": [col("HospitalOwnership", "ownership")], "Y": [mea("HospitalOwnership", "Charge-to-payment index")]},
        title="Charge-to-payment index by ownership", subtitle="Case-mix adjusted; 1.00 = national average", alt="Charge-to-payment index by hospital ownership.", color=A)

    # 8 Industry payments ------------------------------------------------
    p = pg("payments")
    chrome(p, "Industry payments and brand prescribing", "Open Payments 2024 matched to Medicare Part D prescribers.",
           "CMS Open Payments general payments; CMS Medicare Part D Prescribers.",
           "Association, not proof of influence. Prescribers are shown by specialty and payment tier; no individuals are identified.")
    kpis(p, [("pres", mea("PaymentTiers", "Prescribers matched"), Dk, "Part D prescribers matched.", "1000000D", "2L"),
             ("paid", mea("PaymentTiers", "Prescribers with a payment"), B, "Share of prescribers with any payment.", "1D", "1L"),
             ("none", mea("PaymentTiers", "Brand share, no payments"), A, "Mean brand share of claims, no payments.", "1D", "1L"),
             ("top", mea("PaymentTiers", "Brand share, $10k+ payments"), B, "Mean brand share of claims, $10,000 or more.", "1D", "1L")])
    add(p, "tiers", "clusteredColumnChart", L, {"Category": [col("PaymentTiers", "tier")], "Y": [mea("PaymentTiers", "Brand share of claims")]},
        title="Brand share of claims, by payments received", subtitle="Mean percent of claims, total 2024 payments", alt="Mean brand share of claims by payment tier.", color=A)
    add(p, "specialty", "clusteredColumnChart", Rt, {"Category": [col("PaymentSpecialty", "specialty")],
        "Y": [mea("PaymentSpecialty", "Brand share, unpaid"), mea("PaymentSpecialty", "Brand share, paid")]},
        title="Within specialty: paid vs unpaid", subtitle="Mean percent of claims, eight largest specialties", alt="Brand share of claims for paid and unpaid prescribers by specialty.")

    # 9 Access gaps ------------------------------------------------------
    p = pg("access")
    chrome(p, "Primary-care access gaps", "County-level disease burden and primary-care shortage areas.",
           "CDC PLACES 2025 county estimates; HRSA primary-care shortage designations.",
           "PLACES values are modelled estimates. After adjusting for state, the burden difference is not distinguishable from zero.")
    kpis(p, [("counties", mea("AccessBurden", "Counties covered"), Dk, "Counties analysed.", "1D", "0L"),
             ("res", mea("AccessBurden", "Residents covered"), A, "Residents in analysed counties.", "1000000D", "0L"),
             ("low", mea("AccessBurden", "Lowest-burden quartile"), C, "Residents in shortage areas, lowest burden quartile.", "1D", "1L"),
             ("high", mea("AccessBurden", "Highest-burden quartile"), B, "Residents in shortage areas, highest burden quartile.", "1D", "1L")])
    add(p, "burden", "clusteredColumnChart", L, {"Category": [col("AccessBurden", "quartile")], "Y": [mea("AccessBurden", "Residents in shortage areas")]},
        title="Residents in a shortage area, by burden", subtitle="Percent of residents; Q4 = highest burden", alt="Share of residents in whole-county shortage areas by burden quartile.", color=A)
    add(p, "size", "clusteredColumnChart", Rt, {"Category": [col("AccessSize", "size")], "Y": [mea("AccessSize", "Counties in shortage areas")]},
        title="Counties in a shortage area, by population", subtitle="Percent of counties", alt="Share of counties that are whole-county shortage areas by population size.", color=A)

    # 10 Safety signals --------------------------------------------------
    p = pg("faers")
    chrome(p, "Drug safety signals", "FDA adverse event reports, 2024: top three signals for each screened drug.",
           "FDA Adverse Event Reporting System (FAERS) quarterly files.",
           "Statistical signals, not incidence or proof of causation. Select a drug to read its signals.")
    kpis(p, [("drugs", mea("FaersSignals", "Drugs screened"), Dk, "Drugs screened.", "1D", "0L"),
             ("sig", mea("FaersSignals", "Signals shown"), A, "Signals shown.", "1D", "0L"),
             ("max", mea("FaersSignals", "Highest reporting ratio"), B, "Highest proportional reporting ratio in view.", "1D", "0L"),
             ("cases", mea("FaersSignals", "Cases"), C, "Reports behind the signals in view.", "1D", "0L")])
    add(p, "drug_filter", "slicer", (M_, 192, 400, 48), {"Values": [col("FaersSignals", "drug")]}, alt="Select a drug.")
    add(p, "signals", "barChart", (M_, 256, HALF_W, 400), {"Category": [col("FaersSignals", "term")], "Y": [mea("FaersSignals", "Reporting ratio (PRR)")]},
        title="Reporting ratio by reaction", subtitle="Proportional reporting ratio", alt="Reporting ratio for each top reaction.", color=A)
    add(p, "table", "tableEx", (M_ + HALF_W + G_, 192, HALF_W, 464), {"Values": [col("FaersSignals", "drug"), col("FaersSignals", "term"),
        mea("FaersSignals", "Cases"), mea("FaersSignals", "Reporting ratio (PRR)")]}, title="Signals", subtitle="Reaction, reports and ratio", alt="Table of drug, reaction, cases and ratio.")
    patch(p, "table", fit_signals_table)

    # 11 Medicare Advantage ---------------------------------------------
    p = pg("stars")
    chrome(p, "Medicare Advantage star ratings", "Rated enrollment and enrollment growth by contract star rating.",
           "CMS Medicare Advantage star ratings tables and monthly enrollment by contract.",
           "Unadjusted comparisons. Within the same parent company the growth difference is smaller and its interval includes zero.")
    kpis(p, [("contracts", mea("StarsMix", "Rated contracts, latest year"), Dk, "Rated contracts in the latest star year.", "1D", "0L"),
             ("share4", mea("StarsMix", "Share in 4+ stars, latest year"), A, "Share of rated enrollment in 4+ star contracts.", "1D", "0L"),
             ("g4", mea("StarsGrowth", "4.0 growth, latest year"), C, "Median enrollment growth, 4.0 star contracts.", "1D", "1L"),
             ("g35", mea("StarsGrowth", "3.5 growth, latest year"), B, "Median enrollment growth, 3.5 star contracts.", "1D", "1L")])
    add(p, "mix", "clusteredColumnChart", L, {"Category": [col("StarsMix", "rating")], "Series": [col("StarsMix", "star_year_label")],
        "Y": [mea("StarsMix", "Enrollment share")]}, title="Enrollment share by star rating", subtitle="Percent of rated enrollment, by star year",
        alt="Share of rated enrollment by star rating for each star year.")
    add(p, "growth", "clusteredColumnChart", Rt, {"Category": [col("StarsGrowth", "rating")], "Series": [col("StarsGrowth", "star_year_label")],
        "Y": [mea("StarsGrowth", "Median enrollment growth")]}, title="Median enrollment growth by star rating",
        subtitle="Continuing contracts, change in log enrollment", alt="Median enrollment growth of continuing contracts by star rating.")

    # 12 About -----------------------------------------------------------
    p = pg("about")
    chrome(p, "About the data", "Sources, definitions and how to read this report.",
           "All data are public US government files.", "Figures are descriptive. See each lens's findings report for methods, limits and adjusted estimates.")
    heading = lambda t: (t, 14, NAVY, FONT_BOLD)
    body = lambda t: (t, 12, SLATE, FONT)
    gap = (" ", 6, SLATE, FONT)
    add(p, "about_text", "textbox", (M_, 88, W_, 568), fill="#FFFFFF", line=LINE, inner_pad=(18, 24, 12, 24), text=[
        heading("Sources"),
        body("CMS Federal Independent Dispute Resolution files. CMS Hospital Readmissions Reduction Program and Hospital General Information. CMS Medicare Part D Spending by Drug and Prescribers (2024). CMS Provider Data Catalog nursing home files. CMS Medicare Inpatient Hospitals by Provider and Service (2024). CMS Open Payments (2024). CDC PLACES county data (2025) and HRSA primary-care shortage designations. FDA Adverse Event Reporting System (2024). CMS Medicare Advantage star ratings and enrollment."),
        gap,
        heading("How to read it"),
        body("These are associations in observational data, not causal effects. Suppressed values are treated as missing, not zero. Brand and generic status in Part D is inferred from product names. Hospital charges are list prices. No individual clinicians, hospitals or facilities are ranked."),
        gap,
        heading("Populations stay separate"),
        body("Payment disputes, readmissions and each lens use different populations and years. Numbers are not combined across pages."),
        gap,
        heading("Refresh"),
        body("Data load from local CSV files: IDR exports in reports/ and lens outputs in lenses/*/data/processed, which are not stored in Git. Rebuild them, set the DataRoot parameter to the repository folder, then refresh."),
    ])

    # stars: year slicer interaction not needed. Reading order for accessibility
    for pid, _ in pages:
        entries = [(f, json.loads(f.read_text(encoding="utf-8"))) for f in (pg(pid) / "visuals").glob("*/visual.json")]
        entries.sort(key=lambda e: (e[1]["position"]["y"], e[1]["position"]["x"], e[1]["position"]["z"]))
        for order, (f, item) in enumerate(entries):
            item["position"]["tabOrder"] = order
            write_json(f, item)


if __name__ == "__main__":
    build_model()
    build_report()
    from pbip_polish import polish
    polish(REPORT)
    print("built", OUT)
