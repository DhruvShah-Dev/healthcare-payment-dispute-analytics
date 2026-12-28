"""House style for every report page: colours, KPI cards, padding, lines and tables.

polish(report) edits the look of a finished report in place. It never changes fields, measures,
filters or the number of visuals, and running it twice gives the same result.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

INK, MUTED, HAIR, PAGE = "#191919", "#5B6470", "#E3E8EF", "#F3F6FA"
NAVY, BLUE, TEAL, AMBER, CORAL = "#0E3D7E", "#257DE0", "#0B8A7D", "#F2A600", "#DC3C3D"
COLORS = {"#0F2A43": NAVY, "#2F80C0": BLUE, "#0B7A75": TEAL, "#E3A008": AMBER, "#D1603D": CORAL, "#556677": MUTED, "#B9CCE0": "#DCE9FA",
          "#F2F5F8": PAGE, "#E6EBF1": HAIR, "#E4EAF0": HAIR}
SEMI = "Segoe UI Semibold"
SERIES = [BLUE, "#F47230", TEAL, AMBER, "#6A4CE2", NAVY, CORAL, "#98A2B3"]  # charts take these in order
LABELS = {"Directional parents": "Clear decisions", "Directional coverage": "Clear share of all decisions"}  # plain names on cards


def lit(v: str) -> dict: return {"expr": {"Literal": {"Value": v}}}
def solid(c: str) -> dict: return {"solid": {"color": lit(f"'{c}'")}}
def props(selector=None, **k) -> dict: return {"properties": k, **({"selector": selector} if selector else {})}
def pad(top, right, bottom, left) -> list: return [props(top=lit(f"{top}D"), right=lit(f"{right}D"), bottom=lit(f"{bottom}D"), left=lit(f"{left}D"))]


def recolor(text: str) -> str:
    return re.sub("|".join(COLORS), lambda m: COLORS[m.group().upper()], text, flags=re.I)


def card(v: dict) -> None:
    """Left-aligned KPI: small label, then the value in dark ink."""
    old = v["objects"]["labels"][0]["properties"]
    v["visualType"] = "cardVisual"
    v["query"] = {"queryState": {"Data": v["query"]["queryState"]["Values"]}}
    for p in v["query"]["queryState"]["Data"]["projections"]:
        if p["nativeQueryRef"] in LABELS:
            p["displayName"] = LABELS[p["nativeQueryRef"]]
    d = {"id": "default"}
    v["objects"] = {
        "layout": [props(d, cellPadding=lit("0D"), paddingUniform=lit("0D"), backgroundShow=lit("false"))], "padding": [props(d, paddingUniform=lit("0D"))],
        "label": [props(d, show=lit("true"), fontSize=lit("11D"), fontColor=solid(MUTED), fontFamily=lit("'Segoe UI'"), horizontalAlignment=lit("'left'"), position=lit("'aboveValue'"))],
        "value": [props(d, fontSize=lit("22D"), fontColor=solid(INK), fontFamily=lit(f"'{SEMI}'"), horizontalAlignment=lit("'left'"),
                        labelDisplayUnits=old["labelDisplayUnits"], labelPrecision=old["labelPrecision"])],
        "outline": [props(d, show=lit("false"))], "fillCustom": [props(d, show=lit("false"))]}
    v["visualContainerObjects"]["padding"] = pad(8, 12, 8, 16)


def table(v: dict) -> None:
    o = v["objects"]
    o.setdefault("columnHeaders", [props()])[0]["properties"] |= {"columnAdjustment": lit("'growToFit'"), "wordWrap": lit("true"), "fontFamily": lit(f"'{SEMI}'")}
    o.setdefault("values", [props()])[0]["properties"] |= {"fontColorPrimary": solid(INK), "fontColorSecondary": solid(INK), "backColorPrimary": solid("#FFFFFF"), "backColorSecondary": solid("#FFFFFF")}
    o["grid"] = [props(gridVertical=lit("false"), gridHorizontal=lit("true"), gridHorizontalColor=solid(HAIR), rowPadding=lit("5D"), outlineColor=solid(HAIR))]


def words(v: dict, name: str, box: dict) -> None:
    """Text boxes: readable sizes and room at the edges."""
    paragraphs = v["objects"]["general"][0]["properties"]["paragraphs"]
    runs = [r for p in paragraphs for r in p["textRuns"]]
    size = lambda r: float(r["textStyle"]["fontSize"][:-2])
    def resize(f):
        for r in runs:
            r["textStyle"]["fontSize"] = f"{f(size(r)):g}px"
    c = v.setdefault("visualContainerObjects", {})
    if name == "title":
        resize(lambda s: 24 if s >= 20 else 14)
        c["padding"] = pad(8 if box["height"] < 80 else 12, 24, 4, 24 if box["height"] < 80 else 32)
    elif name in ("note", "caveat"):
        resize(lambda s: 12 if sum(len(r["value"]) for r in runs) * 5.9 < box["width"] - 32 else 11)
        c["padding"] = pad(10, 14, 4, 14)
    elif name == "text" or name.startswith("panel_") or box["height"] > 300:
        resize(lambda s: s if s < 8 else 14)
        for r in runs:
            if r["textStyle"]["fontFamily"] == SEMI:
                r["textStyle"]["fontSize"] = "17px"
        c["padding"] = pad(18, 20, 12, 20)
    elif "background" in c and any(r["value"].strip() for r in runs):
        c["padding"] = pad(14, 16, 10, 16)


def polish(report: Path) -> None:
    for f in [*(report / "StaticResources").rglob("*.json"), *(report / "definition/pages").rglob("*.json")]:
        f.write_text(recolor(f.read_text(encoding="utf-8")), encoding="utf-8")
    settings = report / "definition/report.json"
    r = json.loads(settings.read_text(encoding="utf-8"))
    r["objects"] = {"outspacePane": [props(expanded=lit("false"))]}  # filter pane starts closed
    theme = {"name": "House", "dataColors": SERIES, "foreground": INK, "background": "#FFFFFF", "tableAccent": BLUE}
    (report / "StaticResources/RegisteredResources").mkdir(parents=True, exist_ok=True)
    save(report / "StaticResources/RegisteredResources/House.json", theme)
    r["themeCollection"]["customTheme"] = {"name": "House.json", "reportVersionAtImport": r["themeCollection"]["baseTheme"]["reportVersionAtImport"], "type": "RegisteredResources"}
    r["resourcePackages"] = [x for x in r["resourcePackages"] if x["name"] != "RegisteredResources"] + [
        {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "House.json", "path": "House.json", "type": "CustomTheme"}]}]
    save(settings, r)
    for page in (report / "definition/pages").glob("*/page.json"):
        p = json.loads(page.read_text(encoding="utf-8"))
        p.setdefault("objects", {})["outspace"] = [props(color=solid(PAGE), transparency=lit("0D"))]
        save(page, p)
        items = {f.parent.name: json.loads(f.read_text(encoding="utf-8")) for f in page.parent.glob("visuals/*/visual.json")}
        for name, item in items.items():
            v, box = item["visual"], item["position"]
            c = v.setdefault("visualContainerObjects", {})
            kind = v["visualType"]
            if kind == "textbox":
                words(v, name, box)
                partner = items.get(re.sub("_(accent|bar)$", "", name)) if re.search("_(accent|bar)$", name) else None
                if partner and box["z"] != 0:  # colour strip: sits behind the card and shows 4 px along its top edge
                    q = partner["position"]
                    top, bottom = min(box["y"], q["y"]), q["y"] + q["height"]
                    box.update(x=q["x"] + 1, y=top, width=q["width"] - 2, height=40, z=0)
                    q.update(y=top + 4, height=bottom - top - 4, z=1)
                    c["border"] = [props(show=lit("false"), radius=lit("0D"))]
                    if partner["visual"]["visualType"] == "textbox":
                        partner["visual"]["visualContainerObjects"]["border"] = c["border"]
                continue
            c["border"] = [props(show=lit("false"), radius=lit("0D"))]
            if kind == "card":
                card(v)
            elif kind == "tableEx":
                table(v)
            elif kind == "slicer":
                v["objects"]["data"] = [props(mode=lit("'Dropdown'"))]
                if "title" not in c or "text" not in c["title"][0]["properties"]:  # no title: show the field name instead
                    v["objects"]["header"] = [props(show=lit("true"), fontColor=solid(MUTED), textSize=lit("9D"))]
                    c["padding"] = pad(2, 8, 2, 8)
                    for p in v["query"]["queryState"]["Values"]["projections"]:
                        p.setdefault("displayName", p["nativeQueryRef"].capitalize())
                    box["height"] = max(box["height"], 54)
            elif kind == "lineChart":
                v["objects"]["lineStyles"] = [props(strokeWidth=lit("3D"), lineChartType=lit("'linear'"))]
                if len(v["query"]["queryState"].get("Y", {}).get("projections", [])) == 2:  # two lines need two clearly different colours
                    v["objects"]["dataPoint"] = [props({"metadata": y["queryRef"]}, fill=solid(h)) for y, h in zip(v["query"]["queryState"]["Y"]["projections"], SERIES)]
            if kind in ("barChart", "clusteredColumnChart", "lineChart", "tableEx", "scatterChart"):
                c.setdefault("subTitle", [props(show=lit("false"))])  # the automatic one repeats the field names
                title = c.get("title", [props()])[0]["properties"]
                if "text" in title:
                    title["fontColor"] = solid(INK)
                if kind not in ("tableEx",) and "labels" in v["objects"]:
                    state = v["query"]["queryState"]
                    many = "Series" in state or len(state["Y"]["projections"]) > 1
                    v["objects"]["labels"][0]["properties"] |= {"color": solid(INK), "fontFamily": lit(f"'{SEMI}'"), **({"fontSize": lit("9D")} if many else {}),
                                                                **({"labelDisplayUnits": lit("1D")} if "FaersSignals" in json.dumps(state) else {})}
        order = sorted(items.values(), key=lambda i: (i["position"]["y"], i["position"]["x"], i["position"]["z"]))
        for n, item in enumerate(order):
            item["position"]["tabOrder"] = n
        for name, item in items.items():
            save(page.parent / "visuals" / name / "visual.json", item)


def save(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
