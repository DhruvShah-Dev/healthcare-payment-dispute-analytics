"""Visual helpers for building PBIP reports from Python: design tokens, cards, charts, tables, slicers and page headers."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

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
                                             "fontSize": lit("28D"), "fontFamily": lit(f"'{FONT_BOLD}'")}}]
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
        c = panel_box() | pad(12, 16, 12, 16)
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
