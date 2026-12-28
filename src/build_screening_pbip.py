"""Build the ScreeningOpportunity PBIP: a three-page field-team view of the colorectal screening map.

Separate from HealthcareIDR and HealthcareCostQuality, which this script never modifies. Visual helpers: src/pbip_visuals.py.
Run from the repo root:  python -B src/build_screening_pbip.py
Data: lenses/access_gaps/data/processed/screening_*.csv (local, gitignored).
"""
from __future__ import annotations

import csv
import json
import shutil
import uuid
from pathlib import Path

from pbip_visuals import (AMBER, BLUE, CANVAS, FONT, FONT_BOLD, IDR_REPORT, LINE, M_, NAVY, ROOT, SCHEMA, SLATE, TEAL, W_, G_,
                                     add, chrome, col, kpis, lit, mea, pad, solid, write_json)

NAME = "ScreeningOpportunity"
OUT = ROOT / "powerbi" / NAME
REPORT, MODEL = OUT / f"{NAME}.Report", OUT / f"{NAME}.SemanticModel"
DATA = "lenses/access_gaps/data/processed/"
S, I, D = "string", "int64", "double"
PALE_SLATE, PALE_GREY = "#8FA3B8", "#CBD5DF"  # smaller-need counties recede behind the two priority colors

# table: (csv, {display name: (source column, type, format)}, {column: sort-by column}, extra M steps, final step)
TABLES = {
    "County": ("screening_county.csv", {
        "FIPS": ("fips", S, None), "State": ("state", S, None), "County name": ("county", S, None), "Segment code": ("segment", S, None),
        "Adults 45-75": ("pop_45_75", D, "#,##0"), "Unscreened": ("unscreened", D, "#,##0"), "Low": ("unscreened_low", D, "#,##0"),
        "High": ("unscreened_high", D, "#,##0"), "Screened 2022": ("screened_rate", D, "0.0%"), "PCPs": ("adult_pcps", I, "#,##0"),
        "Per PCP": ("unscreened_per_pcp", D, "#,##0"), "Rank": ("rank_unscreened", I, "0"), "PCP rank": ("rank_pcps", I, "0"),
        "State rank": ("rank_in_state", I, "0"), "Map X": ("map_x", D, None), "Map Y": ("map_y", D, None)},
        {"Segment": "Segment order"},
        ['Labeled = Table.AddColumn(Typed, "county_label", each [county] & ", " & [state], type text)',
         'Ordered = Table.AddColumn(Labeled, "segment_order", each Number.FromText(Text.Start([segment], 1)), Int64.Type)',
         'Named = Table.AddColumn(Ordered, "segment_label", each Text.Middle([segment], 2), type text)'], "Named",
        {"County": ("county_label", S, None), "Segment order": ("segment_order", I, "0"), "Segment": ("segment_label", S, None)}),
    "Practice": ("screening_zip_practices.csv", {
        "FIPS": ("fips", S, None), "ZIP": ("zip5", S, None), "City": ("city", S, None), "Physicians": ("adult_pc_physicians", I, "#,##0")}, {}, [], "Typed", {}),
    "StoolTest": ("screening_stool_test_billers.csv", {
        "Test": ("test", S, None), "Code": ("hcpcs", S, None), "Services": ("services", D, "#,##0"), "Lab share": ("lab_share", D, "0.0%")}, {}, [], "Typed", {}),
}
MEASURES = {
    "County": [
        ("Unscreened adults", "SUM('County'[Unscreened])", "#,##0"),
        ("Adult PCPs", "SUM('County'[PCPs])", "#,##0"),
        ("Unscreened per PCP", "DIVIDE([Unscreened adults], [Adult PCPs])", "#,##0"),
        ("Screened rate, 2022", "DIVIDE(SUM('County'[Adults 45-75]) - [Unscreened adults], SUM('County'[Adults 45-75]))", "0.0%"),
        ("Counties", "COUNTROWS('County')", "#,##0"),
        ("Position X", "AVERAGE('County'[Map X])", "0.0"),
        ("Position Y", "AVERAGE('County'[Map Y])", "0.0"),
    ],
    "Practice": [("ZIP PCPs", "SUM('Practice'[Physicians])", "#,##0")],
    "StoolTest": [("Share billed by labs", "MAX('StoolTest'[Lab share])", "0%")],
}
PAGES = [("map", "Opportunity map"), ("counties", "County visit list"), ("about", "Read before use")]
LIMIT = "Screening rates are modelled from 2022 survey responses, even in CDC's 2025 release."


def q(name: str) -> str:
    return f"'{name}'"


def build_model() -> None:
    d = MODEL / "definition"
    shutil.rmtree(MODEL, ignore_errors=True)
    (d / "tables").mkdir(parents=True)
    write_json(MODEL / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}})
    (d / "database.tmdl").write_text(f"database {NAME}\n\tcompatibilityLevel: 1702\n\tcompatibilityMode: powerBI\n\tlanguage: 1033\n", encoding="utf-8")
    (d / "model.tmdl").write_text("\n".join(
        ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: en-US", "\tdiscourageImplicitMeasures", ""]
        + [f"ref table {t}" for t in TABLES] + ["", "ref expression DataRoot", ""]), encoding="utf-8")
    root = str(ROOT).replace('"', '""')
    (d / "expressions.tmdl").write_text(f'expression DataRoot = "{root}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n', encoding="utf-8")
    (d / "relationships.tmdl").write_text(
        f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, NAME + '/practice-county')}\n\tfromColumn: Practice.FIPS\n\ttoColumn: County.FIPS\n", encoding="utf-8")
    for table, (file, columns, sorts, steps, final, added) in TABLES.items():
        with (ROOT / DATA / file).open(encoding="utf-8", newline="") as f:
            missing = {c for c, _, _ in columns.values()} - set(next(csv.reader(f)))
        if missing:
            raise ValueError(f"{table}: missing columns {missing}")
        out = [f"table {table}"]
        for name, (source, dtype, fmt) in (columns | added).items():
            out += [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {source}"]
            if name == "FIPS" and table == "County":
                out.append("\t\tisKey")
            if fmt:
                out.append(f"\t\tformatString: {fmt}")
            if name in sorts:
                out.append(f"\t\tsortByColumn: {q(sorts[name])}")
            if name in ("FIPS", "Segment code", "Segment order", "Map X", "Map Y"):
                out.append("\t\tisHidden")
            out.append("")
        for name, dax, fmt in MEASURES[table]:
            out += [f"\tmeasure {q(name)} = {dax}", f"\t\tformatString: {fmt}", ""]
        kinds = {S: "type text", I: "Int64.Type", D: "type number"}
        path = (DATA + file).replace("/", "\\")
        m = [f'Source = Csv.Document(File.Contents(DataRoot & "\\{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv])',
             "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])",
             "Selected = Table.SelectColumns(Promoted, {" + ", ".join(f'"{c}"' for c, _, _ in columns.values()) + "}, MissingField.Error)",
             # an empty CSV cell must become null before typing, or number conversion fails
             'Blank = Table.ReplaceValue(Selected, "", null, Replacer.ReplaceValue, Table.ColumnNames(Selected))',
             "Typed = Table.TransformColumnTypes(Blank, {" + ", ".join(f'{{"{c}", {kinds[t]}}}' for c, t, _ in columns.values()) + '}, "en-US")', *steps]
        out += [f"\tpartition {table} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet"]
        out += [f"\t\t\t    {x}{',' if i < len(m) - 1 else ''}" for i, x in enumerate(m)] + ["\t\t\tin", f"\t\t\t    {final}", ""]
        (d / "tables" / f"{table}.tmdl").write_text("\n".join(out), encoding="utf-8")


def patch(page: Path, name: str, change) -> None:
    f = page / "visuals" / name / "visual.json"
    v = json.loads(f.read_text(encoding="utf-8"))
    change(v["visual"])
    write_json(f, v)


def compact(v: dict) -> None:
    for part in ("columnHeaders", "values"):
        v["objects"][part][0]["properties"]["fontSize"] = lit("10D")
    v["visualContainerObjects"].update(pad(12, 8, 12, 10))


def sort_by(table: str, field: str, kind: str, direction: str):
    def change(v):
        v["query"]["sortDefinition"] = {"sort": [{"field": {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": field}},
                                                  "direction": direction}], "isDefaultSort": False}
    return change


def style_map(v: dict) -> None:
    hidden = [{"properties": {"show": lit("false"), "showAxisTitle": lit("false"), "gridlineShow": lit("false")}}]
    v["objects"] |= {"categoryAxis": hidden, "valueAxis": hidden,
                     "bubbles": [{"properties": {"bubbleSize": lit("-10L")}}],
                     "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "showTitle": lit("false"), "fontSize": lit("11D"), "labelColor": solid(SLATE)}}],
                     "dataPoint": [{"properties": {"fill": solid(c)}, "selector": {"data": [{"scopeId": {"Comparison": {
                         "ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "County"}}, "Property": "Segment"}},
                         "Right": {"Literal": {"Value": f"'{s}'"}}}}}]}} for s, c in
                         (("Large need, more PCPs", BLUE), ("Large need, fewer PCPs", AMBER), ("Smaller need, fewer PCPs", PALE_SLATE), ("Smaller need, more PCPs", PALE_GREY))]}


def tighten(p: Path, names: list, top: int = 4) -> None:
    """Less inner padding, so card labels and slicer boxes are not clipped at this height."""
    for n in names:
        patch(p, n, lambda v: v["visualContainerObjects"].update(pad(top, 14, top, 14)))


def slicers(p: Path, items: list, y: int = 170) -> None:
    w = (W_ - G_ * (len(items) - 1)) // len(items)
    for i, (name, column, label) in enumerate(items):
        add(p, name, "slicer", (M_ + i * (w + G_), y, w, 84), {"Values": [col("County", column)]}, title=label, alt=f"Filter by {label.lower()}.")
    tighten(p, [i[0] for i in items], 6)


def build_report() -> None:
    shutil.rmtree(REPORT, ignore_errors=True)
    shutil.copytree(IDR_REPORT / "StaticResources", REPORT / "StaticResources")
    theme_path = next((REPORT / "StaticResources/SharedResources/BaseThemes").glob("*.json"))
    theme = json.loads(theme_path.read_text(encoding="utf-8"))
    theme.update({"dataColors": [BLUE, AMBER, PALE_SLATE, PALE_GREY, TEAL, NAVY], "foreground": NAVY, "foregroundNeutralSecondary": SLATE, "tableAccent": TEAL})
    write_json(theme_path, theme)
    (REPORT / "definition").mkdir(parents=True, exist_ok=True)
    for f in ("report.json", "version.json"):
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
    pg = lambda pid: REPORT / "definition/pages" / pid
    write_json(REPORT / "definition/pages/pages.json", {"$schema": SCHEMA + "pagesMetadata/1.1.0/schema.json", "pageOrder": [p for p, _ in PAGES], "activePageName": "map"})
    for pid, title in PAGES:
        write_json(pg(pid) / "page.json", {"$schema": SCHEMA + "page/2.1.0/schema.json", "name": pid, "displayName": title, "displayOption": "FitToPage",
                                            "height": 720, "width": 1280, "objects": {"background": [{"properties": {"color": solid(CANVAS), "transparency": lit("0D")}}]}})
    source = "CDC PLACES 2025; Census 2023 population; HRSA AHRF 2024; CMS 2024."

    p = pg("map")
    chrome(p, "Colorectal screening opportunity map", "Estimated adults aged 45-75 not up to date with screening, and the primary care physicians near them.", source,
           LIMIT + " Counts are estimates. Alaska and Hawaii are not to scale.")
    kpis(p, [("unscreened", mea("County", "Unscreened adults"), AMBER, "Estimated unscreened adults in view.", "1000000D", "2L"),
             ("pcps", mea("County", "Adult PCPs"), BLUE, "Office-based adult primary care physicians in view.", "1000D", "1L"),
             ("ratio", mea("County", "Unscreened per PCP"), NAVY, "Unscreened adults per physician in view.", "1D", "0L"),
             ("rate", mea("County", "Screened rate, 2022"), TEAL, "Share screened in view, 2022.", "1D", "1L")], y=78)
    tighten(p, ["unscreened", "pcps", "ratio", "rate"])
    slicers(p, [("state", "State", "State"), ("segment", "Segment", "Segment")])
    add(p, "countymap", "scatterChart", (M_, 260, 720, 402), {"Category": [col("County", "County")], "Series": [col("County", "Segment")],
        "X": [mea("County", "Position X")], "Y": [mea("County", "Position Y")], "Size": [mea("County", "Unscreened adults")],
        "Tooltips": [mea("County", "Adult PCPs"), mea("County", "Unscreened per PCP"), mea("County", "Screened rate, 2022")]},
        title="Where unscreened adults live", subtitle="One bubble per county; size = unscreened adults",
        alt="Map of US counties sized by estimated unscreened adults and colored by need and physician segment.")
    patch(p, "countymap", style_map)
    add(p, "bysegment", "barChart", (M_ + 720 + G_, 260, W_ - 720 - G_, 402), {"Category": [col("County", "Segment")], "Y": [mea("County", "Unscreened per PCP")]},
        title="Unscreened adults per physician", subtitle="By segment", alt="Unscreened adults per physician for each segment.", color=BLUE)

    p = pg("counties")
    chrome(p, "County visit list", "Counties ranked by unscreened adults and by primary care physicians. Select a county to see where practices are.", source,
           LIMIT + " Blank Per PCP = no PCP listed. ZIPs are approximate; none for CT.")
    slicers(p, [("state", "State", "State"), ("segment", "Segment", "Segment"), ("county", "County", "County")], y=78)
    add(p, "list", "tableEx", (M_, 168, 852, 494), {"Values": [col("County", c) for c in
        ("Rank", "County", "Unscreened", "Low", "High", "Screened 2022", "PCPs", "PCP rank", "Per PCP")]},
        title="Counties, most unscreened adults first", subtitle="Low and High come from the 95% interval on the 2022 rate",
        alt="Counties with unscreened adults, interval, screened rate, physicians and ranks.")
    patch(p, "list", sort_by("County", "Rank", "Column", "Ascending"))
    add(p, "zips", "tableEx", (M_ + 852 + G_, 168, W_ - 852 - G_, 494), {"Values": [col("County", "County"), col("Practice", "ZIP"), col("Practice", "City"),
        mea("Practice", "ZIP PCPs")]},
        title="Where the practices are", subtitle="Physicians billing Medicare in 2024, by ZIP code", alt="Primary care physicians by ZIP code for the selected county.")
    patch(p, "zips", sort_by("Practice", "ZIP PCPs", "Measure", "Descending"))
    for t in ("list", "zips"):
        patch(p, t, compact)

    p = pg("about")
    chrome(p, "Read before use", "What these numbers can and cannot tell a field team.", source, LIMIT)
    head, body, gap = (lambda t: (t, 14, NAVY, FONT_BOLD)), (lambda t: (t, 12, SLATE, FONT)), (" ", 6, SLATE, FONT)
    add(p, "text", "textbox", (M_, 88, 720, 568), fill="#FFFFFF", line=LINE, inner_pad=(18, 24, 12, 24), text=[
        head("The screening rates are from 2022"),
        body("CDC's PLACES 2025 release moved most measures to 2023 survey data, but colorectal screening still uses 2022 responses. Rates are modelled, not counted, and cannot show change since 2022."), gap,
        head("How the ranking works"),
        body("Unscreened adults = residents aged 45-75 times one minus the screened rate. Large need = top quarter of counties. Fewer PCPs = at or above the national ratio of unscreened adults per physician. Big counties rank high mostly because they are big, so check the ratio and the rate too."), gap,
        head("Who counts as a physician"),
        body("Office-based family, general, internal and geriatric medicine MDs and DOs, 2024. Nurse practitioners and physician assistants are not included because HRSA does not say which of them work in primary care."), gap,
        head("Do not use claims to find who orders tests"),
        body("CMS lists each service under whoever performed it. A lab-run stool test points to the lab, not to the clinician who ordered it. The chart shows how often that happens. This report uses CMS data only to show where practices are."), gap,
        head("Need is not demand"),
        body("These figures do not predict orders or revenue. Some adults counted here should not have routine screening. People also cross county lines for care."),
    ])
    add(p, "labs", "barChart", (M_ + 720 + G_, 88, W_ - 720 - G_, 568), {"Category": [col("StoolTest", "Test")], "Y": [mea("StoolTest", "Share billed by labs")]},
        title="Stool tests billed by a laboratory", subtitle="Percent of Original Medicare services, 2024", alt="Share of stool test services billed by clinical laboratories, by test.", color=TEAL)

    for pid, _ in PAGES:  # reading order for accessibility
        files = [(f, json.loads(f.read_text(encoding="utf-8"))) for f in (pg(pid) / "visuals").glob("*/visual.json")]
        for order, (f, v) in enumerate(sorted(files, key=lambda e: (e[1]["position"]["y"], e[1]["position"]["x"], e[1]["position"]["z"]))):
            v["position"]["tabOrder"] = order
            write_json(f, v)


if __name__ == "__main__":
    build_model()
    build_report()
    from pbip_polish import polish
    polish(REPORT)
    print("built", OUT)
