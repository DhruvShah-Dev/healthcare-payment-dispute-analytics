"""Build the Phase 9 local PBIP model and report from accepted aggregate exports.

The project shell is created with Microsoft's powerbi-report-author scaffold CLI.
This module fills that shell without copying raw or row-level source data into Git.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "powerbi" / "HealthcareIDR"
REPORT = PROJECT / "HealthcareIDR.Report" / "definition"
MODEL = PROJECT / "HealthcareIDR.SemanticModel"
MANIFESTS = {
    5: "eda_phase5_2026-12-10_v2.json",
    6: "financial_phase6_2026-12-10_v2.json",
    7: "outcomes_phase7_2026-12-10_v2.json",
    8: "operations_phase8_2026-12-10_v3.json",
}
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
NAVY = "#0F2A43"
TEAL = "#0B7A75"
BLUE = "#2F80C0"
AMBER = "#E3A008"
CORAL = "#D1603D"
SLATE = "#4B6074"
CANVAS = "#EEF2F6"
PANEL_LINE = "#D5DEE8"
NOTE_FILL = "#FFF6E0"
PALE = "#C9E4E6"

# These tables retain their source grain. No relationships cross populations.
TABLES = {
    "PublisherTotal": (8, "operations_period", {"scope": "total"}, {
        "period": "string", "scope": "string", "initiations": "int64", "closures": "int64",
        "payment_determinations": "int64", "closure_to_initiation_throughput": "double",
    }),
    "PublisherCategory": (8, "operations_period", {"scope": "!total"}, {
        "period": "string", "scope": "string", "initiations": "int64", "closures": "int64",
        "payment_determinations": "int64", "closure_to_initiation_throughput": "double",
    }),
    "PUFPopulation": (5, "population", {}, {
        "period": "string", "category": "string", "line_rows": "int64", "parent_rows": "int64",
        "published_determinations": "int64", "puf_minus_published": "int64",
    }),
    "ServiceMix": (5, "mix_summary", {}, {
        "period": "string", "category": "string", "dimension": "string", "bucket_kind": "string",
        "value_bucket": "string", "line_rows": "int64", "denominator_lines": "int64", "share": "double",
    }),
    "FinancialDistribution": (6, "distributions", {"period": "!ALL"}, {
        "period": "string", "metric": "string", "eligible_rows": "int64", "minimum": "double",
        "p25": "double", "median": "double", "p75": "double", "p90": "double",
        "p95": "double", "maximum": "double",
    }),
    "FinancialCoverage": (6, "coverage", {"period": "!ALL"}, {
        "period": "string", "metric": "string", "denominator_rows": "int64",
        "eligible_rows": "int64", "coverage": "double",
    }),
    "OutcomeRates": (7, "rates", {"period": "!ALL_PERIODS", "category": "!all_categories"}, {
        "period": "string", "category": "string", "all_parents": "int64",
        "provider_parents": "int64", "payer_parents": "int64", "split_parents": "int64",
        "missing_or_other_parents": "int64", "inconsistent_parents": "int64",
        "directional_parents": "int64", "provider_rate": "double", "payer_rate": "double",
        "directional_coverage": "double", "split_share": "double",
    }),
    "DefaultRatesAll": (7, "default_rates", {"period": "ALL_PERIODS", "category": "all_categories"}, {
        "default_status": "string", "all_parents": "int64", "provider_parents": "int64",
        "payer_parents": "int64", "directional_parents": "int64", "provider_rate": "double",
    }),
    "DurationAudit": (8, "duration_audit", {}, {
        "period": "string", "category": "string", "expected_definition": "string",
        "parent_rows": "int64", "line_rows": "int64", "consistent_numeric_parents": "int64",
        "conflicting_numeric_parents": "int64", "wrong_definition_lines": "int64",
    }),
}

MEASURES = {
    "PublisherTotal": [
        ("Disputes started", "SUM('PublisherTotal'[initiations])", "#,##0"),
        ("Disputes closed", "SUM('PublisherTotal'[closures])", "#,##0"),
        ("Payment decisions", "SUM('PublisherTotal'[payment_determinations])", "#,##0"),
        ("Closed / started", "DIVIDE([Disputes closed], [Disputes started])", "0.0%"),
    ],
    "PublisherCategory": [
        ("Category initiations", "SUM('PublisherCategory'[initiations])", "#,##0"),
        ("Category closures", "SUM('PublisherCategory'[closures])", "#,##0"),
        ("Category throughput", "DIVIDE([Category closures], [Category initiations])", "0.0%"),
    ],
    "PUFPopulation": [
        ("PUF parents", "SUM('PUFPopulation'[parent_rows])", "#,##0"),
        ("PUF lines", "SUM('PUFPopulation'[line_rows])", "#,##0"),
        ("PUF publisher gap", "SUM('PUFPopulation'[puf_minus_published])", "+#,##0;-#,##0;0"),
    ],
    "ServiceMix": [
        ("Recorded code lines", "CALCULATE(SUM('ServiceMix'[line_rows]), 'ServiceMix'[dimension] = \"service_code\", 'ServiceMix'[bucket_kind] = \"recorded\")", "#,##0"),
        ("Other recorded code lines", "CALCULATE(SUM('ServiceMix'[line_rows]), 'ServiceMix'[dimension] = \"service_code\", 'ServiceMix'[bucket_kind] = \"other_recorded\")", "#,##0"),
        ("Missing or marked code lines", "CALCULATE(SUM('ServiceMix'[line_rows]), 'ServiceMix'[dimension] = \"service_code\", 'ServiceMix'[bucket_kind] = \"missing_or_marked\")", "#,##0"),
        ("Service location lines", "CALCULATE(SUM('ServiceMix'[line_rows]), 'ServiceMix'[dimension] = \"location_of_service\")", "#,##0"),
        ("Line type lines", "CALCULATE(SUM('ServiceMix'[line_rows]), 'ServiceMix'[dimension] = \"line_item_type\")", "#,##0"),
    ],
    "FinancialDistribution": [
        ("Quarter gap median USD", "IF(HASONEVALUE('FinancialDistribution'[period]), CALCULATE(MAX('FinancialDistribution'[median]), 'FinancialDistribution'[metric] = \"offer_gap_abs_usd\"))", "$#,##0.00"),
        ("Quarter prevailing to QPA median", "IF(HASONEVALUE('FinancialDistribution'[period]), CALCULATE(MAX('FinancialDistribution'[median]), 'FinancialDistribution'[metric] = \"prevailing_to_qpa_ratio\"))", "0.000"),
    ],
    "OutcomeRates": [
        ("Provider parents", "SUM('OutcomeRates'[provider_parents])", "#,##0"),
        ("Payer parents", "SUM('OutcomeRates'[payer_parents])", "#,##0"),
        ("Directional parents", "SUM('OutcomeRates'[directional_parents])", "#,##0"),
        ("All parents", "SUM('OutcomeRates'[all_parents])", "#,##0"),
        ("Provider share of clear decisions", "DIVIDE([Provider parents], [Directional parents])", "0.0%"),
        ("Directional coverage", "DIVIDE([Directional parents], [All parents])", "0.0%"),
    ],
    "DurationAudit": [
        ("Duration records checked", "SUM('DurationAudit'[parent_rows])", "#,##0"),
        ("Conflicting durations", "SUM('DurationAudit'[conflicting_numeric_parents])", "#,##0"),
    ],
}


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_sources() -> dict[int, dict]:
    result = {}
    for phase, name in MANIFESTS.items():
        path = ROOT / "data" / "manifests" / name
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for stem, expected in manifest["output_sha256"].items():
            filename = stem if stem.endswith(".csv") else f"{stem}.csv"
            export = ROOT / manifest["output_root"] / filename
            if sha256(export) != expected:
                raise ValueError(f"Accepted export hash mismatch: {export}")
        result[phase] = manifest
    return result


def source_rows(manifest: dict, stem: str, filters: dict[str, str]) -> int:
    path = ROOT / manifest["output_root"] / f"{stem}.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        count = 0
        for row in reader:
            if all((row[key] != value[1:] if value.startswith("!") else row[key] == value)
                   for key, value in filters.items()):
                count += 1
    return count


def tmdl_model(sources: dict[int, dict]) -> dict[str, int]:
    definition = MODEL / "definition"
    tables = definition / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    # Desktop can auto-create a relationship while refreshing a draft. The Phase 9
    # contract keeps these source populations disconnected, so remove that draft.
    relationship_file = definition / "relationships.tmdl"
    if relationship_file.exists():
        relationship_file.unlink()
    write_json(MODEL / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False},
    })
    (definition / "database.tmdl").write_text(
        "database HealthcareIDR\n\tcompatibilityLevel: 1702\n\tcompatibilityMode: powerBI\n\tlanguage: 1033\n",
        encoding="utf-8",
    )
    model_lines = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                   "\tsourceQueryCulture: en-US", "\tdiscourageImplicitMeasures", ""]
    model_lines += [f"ref table {name}" for name in TABLES]
    model_lines += ["", "ref expression DataRoot", ""]
    (definition / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")
    # M uses backslashes literally; the expression is a local, user-editable path.
    root_m = str(ROOT).replace('"', '""')
    (definition / "expressions.tmdl").write_text(
        f'expression DataRoot = "{root_m}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n',
        encoding="utf-8",
    )
    row_counts = {}
    for name, (phase, stem, filters, columns) in TABLES.items():
        manifest = sources[phase]
        export = ROOT / manifest["output_root"] / f"{stem}.csv"
        with export.open(encoding="utf-8", newline="") as stream:
            header = set(next(csv.reader(stream)))
        if not set(columns).issubset(header):
            raise ValueError(f"Missing accepted columns for {name}: {set(columns)-header}")
        row_counts[name] = source_rows(manifest, stem, filters)
        if not row_counts[name]:
            raise ValueError(f"Empty report table: {name}")
        lines = [f"table {name}"]
        for column, dtype in columns.items():
            lines += [f"\tcolumn {column}", f"\t\tdataType: {dtype}",
                      "\t\tsummarizeBy: none", f"\t\tsourceColumn: {column}", ""]
            if dtype == "int64":
                lines.insert(len(lines) - 1, "\t\tformatString: #,##0")
            if dtype == "double" and (column.endswith("rate") or column.endswith("coverage")
                                      or column.endswith("share") or column.endswith("throughput")):
                lines.insert(len(lines) - 1, "\t\tformatString: 0.0%")
        for measure, expression, fmt in MEASURES.get(name, []):
            lines += [f"\tmeasure '{measure}' = {expression}", f"\t\tformatString: {fmt}", ""]
        relative = (Path(manifest["output_root"]) / f"{stem}.csv").as_posix().replace("/", "\\")
        typed = ", ".join(f'{{"{col}", {"type text" if dtype == "string" else "Int64.Type" if dtype == "int64" else "type number"}}}'
                           for col, dtype in columns.items())
        selected = ", ".join(f'"{col}"' for col in columns)
        m = [f'Source = Csv.Document(File.Contents(DataRoot & "\\{relative}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv])',
             'Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])']
        previous = "Promoted"
        for index, (column, value) in enumerate(filters.items()):
            step = f"Filtered{index}"
            predicate = f'[{column}] <> "{value[1:]}"' if value.startswith("!") else f'[{column}] = "{value}"'
            m.append(f"{step} = Table.SelectRows({previous}, each {predicate})")
            previous = step
        m.append(f'Selected = Table.SelectColumns({previous}, {{{selected}}}, MissingField.Error)')
        m.append(f'Typed = Table.TransformColumnTypes(Selected, {{{typed}}}, "en-US")')
        final_step = "Typed"
        if name in ("ServiceMix", "OutcomeRates"):
            m.append('LabeledCategory = Table.TransformColumns(Typed, {{"category", each if _ = "air_ambulance" then "Air ambulance" else if _ = "emergency_nonemergency" then "Emergency / nonemergency" else _, type text}})')
            final_step = "LabeledCategory"
        if name == "PublisherCategory":
            m.append('LabeledScope = Table.TransformColumns(Typed, {{"scope", each if _ = "air_ambulance" then "Air ambulance" else if _ = "emergency_nonemergency" then "Emergency / nonemergency" else _, type text}})')
            final_step = "LabeledScope"
        if name == "FinancialCoverage":
            m.append('LabeledMetric = Table.TransformColumns(Typed, {{"metric", each if _ = "offer_gap_abs_usd" then "Offer gap (USD)" else if _ = "prevailing_to_qpa_ratio" then "Selected offer / QPA" else _, type text}})')
            final_step = "LabeledMetric"
        if name == "DefaultRatesAll":
            m.append('LabeledStatus = Table.TransformColumns(Typed, {{"default_status", each if _ = "yes" then "Yes" else if _ = "no" then "No" else "Unknown / inconsistent", type text}})')
            final_step = "LabeledStatus"
        if name == "ServiceMix":
            m += [
                'Displayed = Table.AddColumn(LabeledCategory, "display_bucket", each if [bucket_kind] = "other_recorded" then "Other recorded" else if [bucket_kind] = "missing_or_marked" then "Missing or marked" else [value_bucket], type text)',
                'Removed = Table.RemoveColumns(Displayed, {"value_bucket"})',
                'Renamed = Table.RenameColumns(Removed, {{"display_bucket", "value_bucket"}})',
            ]
            final_step = "Renamed"
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =",
                  "\t\t\tlet"]
        for index, step in enumerate(m):
            lines.append(f"\t\t\t    {step}{',' if index < len(m)-1 else ''}")
        lines += ["\t\t\tin", f"\t\t\t    {final_step}", ""]
        (tables / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")
    return row_counts


def field(table: str, name: str, kind: str = "Column") -> dict:
    return {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def projection(table: str, name: str, kind: str = "Column") -> dict:
    return {"field": field(table, name, kind), "queryRef": f"{table}.{name}",
            "nativeQueryRef": name}


def visual(name: str, visual_type: str, x: int, y: int, w: int, h: int,
           roles: dict[str, list[tuple[str, str, str]]] | None = None,
           text: str | list | None = None, fill: str | None = None, line: str | None = None,
           z: int = 1) -> dict:
    result = {"$schema": SCHEMA + "visualContainer/2.9.0/schema.json", "name": name,
              "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": 0},
              "visual": {"visualType": visual_type, "drillFilterOtherVisuals": False}}
    if roles:
        aliases = {
            ("FinancialCoverage", "period"): "Quarter",
            ("FinancialCoverage", "metric"): "Measure",
            ("FinancialCoverage", "denominator_rows"): "Records reviewed",
            ("FinancialCoverage", "eligible_rows"): "Usable records",
            ("FinancialCoverage", "coverage"): "Share usable",
            ("DefaultRatesAll", "default_status"): "Default status",
            ("DefaultRatesAll", "directional_parents"): "Clear decisions",
            ("DefaultRatesAll", "provider_rate"): "Provider share",
            ("PublisherCategory", "period"): "Quarter",
            ("PublisherCategory", "scope"): "Dispute type",
            ("PublisherCategory", "Category throughput"): "Closed/start",
            ("OutcomeRates", "period"): "Quarter",
            ("OutcomeRates", "category"): "Dispute type",
            ("ServiceMix", "period"): "Quarter",
            ("ServiceMix", "category"): "Dispute type",
        }
        def named_projection(table: str, prop: str, kind: str) -> dict:
            value = projection(table, prop, kind)
            alias = aliases.get((table, prop))
            if name.startswith("bars_") and prop == "value_bucket":
                alias = {"bars_0": "Service code", "bars_1": "Location", "bars_2": "Line type"}[name]
            if alias:
                value["displayName"] = alias
            return value
        result["visual"]["query"] = {"queryState": {
            role: {"projections": [named_projection(table, prop, kind) for table, prop, kind in values]}
            for role, values in roles.items()}}
        if visual_type == "barChart" and roles.get("Y"):
            table, prop, kind = roles["Y"][0]
            result["visual"]["query"]["sortDefinition"] = {
                "sort": [{"field": field(table, prop, kind), "direction": "Descending"}],
                "isDefaultSort": False,
            }
    literal = lambda v: {"expr": {"Literal": {"Value": v}}}
    solid = lambda c: {"solid": {"color": literal(f"'{c}'")}}
    objects = result["visual"].setdefault("objects", {})
    if visual_type == "card":
        units, precision, color = CARDS.get(name, ("1D", "0L", NAVY))
        objects["labels"] = [{"properties": {
            "labelDisplayUnits": literal(units), "labelPrecision": literal(precision),
            "color": solid(color), "fontSize": literal(f"{22 if h < 80 else 26 if h < 90 else 30}D"),
            "fontFamily": literal("'Segoe UI Semibold'")}}]
        objects["categoryLabels"] = [{"properties": {
            "show": literal("true"), "color": solid(SLATE), "fontSize": literal("12D")}}]
    chart_colors = {"bars_0": TEAL, "bars_1": BLUE, "bars_2": NAVY, "decisions": TEAL,
                    "gap_trend": TEAL, "ratio_trend": AMBER,
                    "provider_trend": TEAL, "throughput": NAVY}
    if name in chart_colors:
        objects["dataPoint"] = [{"properties": {"defaultColor": solid(chart_colors[name])}}]
    if visual_type in ("lineChart", "barChart", "clusteredColumnChart"):
        axis = {"showAxisTitle": literal("false"), "labelColor": solid(SLATE), "fontSize": literal("11D"),
                "gridlineColor": solid("#E4EAF0")}
        if visual_type == "lineChart":
            axis["start"] = literal("0D")
        if visual_type == "barChart":
            axis["show"] = literal("false")
            axis["gridlineShow"] = literal("false")
        objects["valueAxis"] = [{"properties": axis}]
        objects["categoryAxis"] = [{"properties": {
            "showAxisTitle": literal("false"), "labelColor": solid(SLATE), "fontSize": literal("11D")}}]
        if visual_type != "lineChart":
            objects["labels"] = [{"properties": {
                "show": literal("true"), "color": solid(NAVY), "fontSize": literal("11D")}}]
        else:
            objects["lineStyles"] = [{"properties": {"strokeWidth": literal("3D")}}]
        if name in ("trend", "decisions"):
            objects["legend"] = [{"properties": {"show": literal("true" if name == "trend" else "false"),
                                                 "position": literal("'Top'"), "fontSize": literal("12D")}}]
    if visual_type == "tableEx":
        objects["columnHeaders"] = [{"properties": {
            "backColor": solid(NAVY), "fontColor": solid("#FFFFFF"), "fontSize": literal("12D")}}]
        objects["values"] = [{"properties": {
            "fontSize": literal("12D"), "fontColorPrimary": solid(NAVY),
            "backColorPrimary": solid("#FFFFFF"), "backColorSecondary": solid("#F3F7FA")}}]
    if visual_type == "slicer" and name == "period_filter":
        objects["data"] = [{"properties": {"mode": literal("'Dropdown'")}}]
    if text is not None:
        if isinstance(text, str):
            text = [(text, 13, SLATE, "Segoe UI")]
        objects["general"] = [{"properties": {"paragraphs": [
            {"textRuns": [{"value": value, "textStyle": {
                "fontFamily": family, "fontSize": f"{size}px", "color": color}}]}
            for value, size, color, family in text]}}]
        if fill is not None:
            result["visual"]["visualContainerObjects"] = box_style(fill, line)
    return result


def box_style(fill: str, line: str | None = None, radius: int = 8) -> dict:
    literal = lambda v: {"expr": {"Literal": {"Value": v}}}
    result = {"background": [{"properties": {"show": literal("true"),
              "color": {"solid": {"color": literal(f"'{fill}'")}}, "transparency": literal("0D")}}]}
    if line:
        result["border"] = [{"properties": {"show": literal("true"),
                  "color": {"solid": {"color": literal(f"'{line}'")}}, "radius": literal(f"{radius}D")}}]
    return result


def col(table: str, name: str) -> tuple[str, str, str]:
    return table, name, "Column"


def measure(table: str, name: str) -> tuple[str, str, str]:
    return table, name, "Measure"


def add_visual(page: Path, name: str, kind: str, box: tuple[int, int, int, int],
               roles: dict | None = None, text: str | list | None = None, fill: str | None = None,
               line: str | None = None, z: int = 1) -> None:
    write_json(page / "visuals" / name / "visual.json", visual(name, kind, *box, roles, text, fill, line, z))


ALT_TEXT = {
    "trend": "Published dispute starts and closures by quarter. These are separate period counts.",
    "decisions": "Published payment decisions by quarter.",
    "bars_0": "Recorded service code lines, ranked by count. Other and missing codes are shown separately.",
    "bars_1": "Service location lines, ranked by count. These are service lines, not disputes.",
    "bars_2": "Line item types ranked by service line count, including batched and single items.",
    "gap_trend": "Median absolute difference between submitted provider and plan offers by quarter, in US dollars.",
    "ratio_trend": "Median selected offer divided by recorded QPA by quarter for eligible Single-item rows.",
    "coverage": "Quarter and measure table of reviewed records, usable records, and the share usable.",
    "provider_trend": "Provider share among decisions with a clear provider or payer selection by quarter.",
    "outcome_table": "Quarter table of provider share among clear provider or payer decisions.",
    "defaults": "Full-period provider share by default status; this reference does not respond to the category slicer.",
    "throughput": "Same-quarter disputes closed divided by disputes started. This is period throughput, not cohort resolution.",
    "category_table": "Quarter and dispute-type table of same-quarter closed-to-started throughput.",
    "duration_checked": "Count of dispute-parent timing records checked for source-field consistency.",
    "duration_conflicts": "Count of dispute parents with conflicting numeric timing values.",
    "initiations": "Published disputes started across 2023 Q1 through 2025 Q4.",
    "closures": "Published disputes closed across 2023 Q1 through 2025 Q4.",
    "determinations": "Published payment determinations across 2023 Q1 through 2025 Q4.",
    "ratio_card": "Published disputes closed divided by disputes started over the whole period.",
    "other_code": "Service lines with an other recorded service code bucket.",
    "missing_code": "Service lines with a missing or marked service code.",
    "period_filter": "Select the reporting quarter for observed service lines.",
    "category_filter": "Select the dispute type shown on this page.",
    "share_card": "Provider share among clear provider or payer decisions for the selected dispute type.",
    "clear_card": "Number of decisions that clearly selected the provider or the payer.",
    "coverage_card": "Share of all decisions that clearly selected the provider or the payer.",
}

# Native panel titles; None hides the title.
TITLES = {
    "trend": "Disputes started vs closed, by quarter",
    "decisions": "Payment decisions, by quarter",
    "bars_0": "Recorded service codes",
    "bars_1": "Service locations",
    "bars_2": "Line item types",
    "gap_trend": "Median absolute offer gap (USD)",
    "ratio_trend": "Median selected offer / QPA",
    "coverage": "Eligible records by quarter",
    "provider_trend": "Provider share of clear decisions, by quarter",
    "outcome_table": "Quarterly values",
    "defaults": "Defaulted disputes (full period)",
    "throughput": "Closed / started, by quarter",
    "category_table": "Closed / started by dispute type",
}

# Card number style: display units, precision, callout colour.
CARDS = {
    "initiations": ("1000000D", "1L", BLUE), "closures": ("1000000D", "1L", NAVY),
    "determinations": ("1000000D", "1L", TEAL), "ratio_card": ("1D", "1L", AMBER),
    "other_code": ("1000000D", "1L", BLUE), "missing_code": ("1D", "0L", CORAL),
    "share_card": ("1D", "1L", TEAL), "clear_card": ("1000000D", "2L", NAVY),
    "coverage_card": ("1D", "1L", BLUE), "duration_checked": ("1000000D", "2L", NAVY),
    "duration_conflicts": ("1D", "0L", TEAL),
}


def container_objects(name: str, description: str) -> dict:
    literal = lambda v: {"expr": {"Literal": {"Value": v}}}
    result = box_style("#FFFFFF", PANEL_LINE)
    result["general"] = [{"properties": {"altText": literal(f"'{description}'")}}]
    title = {"show": literal("true" if TITLES.get(name) else "false")}
    if TITLES.get(name):
        title |= {"text": literal(f"'{TITLES[name]}'"), "fontColor": {"solid": {"color": literal(f"'{NAVY}'")}},
                  "fontSize": literal("14D"), "fontFamily": literal("'Segoe UI Semibold'")}
    result["title"] = [{"properties": title}]
    return result


def finish_accessibility(pages: dict[str, str]) -> None:
    """Write a spatial reading order and stable descriptions for data visuals."""
    for page_id in pages.values():
        paths = list((REPORT / "pages" / page_id / "visuals").glob("*/visual.json"))
        entries = [(path, json.loads(path.read_text(encoding="utf-8"))) for path in paths]
        entries.sort(key=lambda pair: (pair[1]["position"]["y"], pair[1]["position"]["x"], pair[1]["position"]["z"]))
        for order, (path, item) in enumerate(entries):
            item["position"]["tabOrder"] = order
            if item["visual"]["visualType"] != "textbox":
                description = ALT_TEXT.get(item["name"])
                if description is None:
                    raise ValueError(f"Missing alt text for {page_id}/{item['name']}")
                item["visual"]["visualContainerObjects"] = container_objects(item["name"], description)
                if item["visual"]["visualType"] == "card":  # tight padding keeps the label visible
                    item["visual"]["visualContainerObjects"]["padding"] = [{"properties": {
                        side: {"expr": {"Literal": {"Value": value}}}
                        for side, value in (("top", "2D"), ("right", "8D"), ("bottom", "2D"), ("left", "8D"))}}]
            write_json(path, item)


def chrome(page: Path, title: str, subtitle: str, note: str | None) -> None:
    """Header band and note strip shared by every page."""
    add_visual(page, "title", "textbox", (0, 0, 1280, 84),
               text=[(title, 26, "#FFFFFF", "Segoe UI Semibold"), (subtitle, 13, PALE, "Segoe UI")],
               fill=NAVY)
    if note:
        add_visual(page, "caveat", "textbox", (32, 660, 1216, 46), text=[(note, 12, "#5C4300", "Segoe UI")],
                   fill=NOTE_FILL, line="#F0D79A")


def card(page: Path, name: str, measure_ref: tuple, box: tuple[int, int, int, int], accent: str) -> None:
    x, y, w, h = box
    add_visual(page, name, "card", (x, y + 5, w, h - 5), {"Values": [measure_ref]})
    add_visual(page, f"{name}_bar", "textbox", (x, y, w, 5), text=" ", fill=accent, z=2)


def report_pages() -> dict[str, str]:
    theme_path = PROJECT / "HealthcareIDR.Report" / "StaticResources" / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
    theme = json.loads(theme_path.read_text(encoding="utf-8"))
    theme["dataColors"] = [BLUE, NAVY, TEAL, AMBER, CORAL, "#795AA5", "#567D53", "#8794A1"]
    theme["foreground"] = NAVY
    theme["foregroundNeutralSecondary"] = SLATE
    theme["tableAccent"] = TEAL
    theme["hyperlink"] = TEAL
    theme["visitedHyperlink"] = TEAL
    write_json(theme_path, theme)
    pages_root = REPORT / "pages"
    pages_meta = json.loads((pages_root / "pages.json").read_text(encoding="utf-8"))
    first_id = pages_meta["pageOrder"][0]
    pages = [
        (first_id, "Publisher overview"),
        ("service_mix", "Observed service mix"),
        ("reimbursement", "Reimbursement distributions"),
        ("outcomes", "Determination outcomes"),
        ("operations", "Operational performance"),
        ("about", "About the data"),
    ]
    pages_meta["pageOrder"] = [identifier for identifier, _ in pages]
    pages_meta["activePageName"] = first_id
    write_json(pages_root / "pages.json", pages_meta)
    for identifier, title in pages:
        page = pages_root / identifier
        shutil.rmtree(page / "visuals", ignore_errors=True)  # rebuild from a clean slate
        page_color = {"solid": {"color": {"expr": {"Literal": {"Value": f"'{CANVAS}'"}}}}}
        write_json(page / "page.json", {"$schema": SCHEMA + "page/2.1.0/schema.json",
                    "name": identifier, "displayName": title, "displayOption": "FitToPage",
                    "height": 720, "width": 1280,
                    "objects": {"background": [{"properties": {"color": page_color,
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}}}]}})

    # 1 Overview
    overview = pages_root / first_id
    chrome(overview, "Federal dispute activity",
           "Published CMS counts, 2023 Q1 to 2025 Q4. A dispute can appear in more than one quarter.",
           "Publisher totals overlap category scopes. Detailed public records are 41 fewer than published determinations. Populations and reporting dates differ.")
    for i, (key, ref) in enumerate([("initiations", "Disputes started"), ("closures", "Disputes closed"),
                                     ("determinations", "Payment decisions")]):
        card(overview, key, measure("PublisherTotal", ref), (32 + i * 308, 104, 292, 100), [BLUE, NAVY, TEAL][i])
    card(overview, "ratio_card", measure("PublisherTotal", "Closed / started"), (956, 104, 292, 100), AMBER)
    add_visual(overview, "trend", "lineChart", (32, 224, 760, 418),
               {"Category": [col("PublisherTotal", "period")],
                "Y": [measure("PublisherTotal", x) for x in ("Disputes started", "Disputes closed")]})
    add_visual(overview, "decisions", "clusteredColumnChart", (808, 224, 440, 418),
               {"Category": [col("PublisherTotal", "period")],
                "Y": [measure("PublisherTotal", "Payment decisions")]})

    # 2 Service mix
    mix = pages_root / "service_mix"
    chrome(mix, "Services in closed disputes",
           "Service lines in the public files for closed payment decisions. Line counts, not dispute counts.",
           "Bars count service lines, not disputes. The code chart shows recorded codes; other and missing code lines are above. Each chart describes the same lines.")
    add_visual(mix, "period_filter", "slicer", (32, 104, 270, 76), {"Values": [col("ServiceMix", "period")]})
    add_visual(mix, "category_filter", "slicer", (318, 104, 300, 76), {"Values": [col("ServiceMix", "category")]})
    card(mix, "other_code", measure("ServiceMix", "Other recorded code lines"), (634, 104, 300, 76), BLUE)
    card(mix, "missing_code", measure("ServiceMix", "Missing or marked code lines"), (950, 104, 298, 76), CORAL)
    for i, metric in enumerate(["Recorded code lines", "Service location lines", "Line type lines"]):
        add_visual(mix, f"bars_{i}", "barChart", (32 + i * 416, 196, 384, 446),
                   {"Category": [col("ServiceMix", "value_bucket")], "Y": [measure("ServiceMix", metric)]})
    mix_page = mix / "page.json"
    mix_definition = json.loads(mix_page.read_text(encoding="utf-8"))
    mix_targets = ("period_filter", "category_filter", "other_code", "missing_code",
                   "bars_0", "bars_1", "bars_2")
    mix_definition["visualInteractions"] = [
        {"source": source, "target": target, "type": "NoFilter"}
        for source in ("bars_0", "bars_1", "bars_2")
        for target in mix_targets if target != source
    ]
    write_json(mix_page, mix_definition)

    # 3 Reimbursement
    finance = pages_root / "reimbursement"
    chrome(finance, "Payment offer patterns",
           "Single-item public offer records, 2023 Q3 to 2025 Q4. Each point is the middle eligible value.",
           "QPA (qualifying payment amount) is a reported reference and may be a placeholder or unit price. Gaps are not insurer losses; ratios are not overpayment. No additive total exists.")
    add_visual(finance, "gap_trend", "lineChart", (32, 104, 600, 270),
               {"Category": [col("FinancialDistribution", "period")],
                "Y": [measure("FinancialDistribution", "Quarter gap median USD")]})
    add_visual(finance, "ratio_trend", "lineChart", (648, 104, 600, 270),
               {"Category": [col("FinancialDistribution", "period")],
                "Y": [measure("FinancialDistribution", "Quarter prevailing to QPA median")]})
    add_visual(finance, "coverage", "tableEx", (32, 390, 1216, 252),
               {"Values": [col("FinancialCoverage", x) for x in
                           ("period", "metric", "denominator_rows", "eligible_rows", "coverage")]})

    # 4 Outcomes
    outcomes = pages_root / "outcomes"
    chrome(outcomes, "Which offer was selected?",
           "Among decisions that clearly chose one side, the share that chose the provider's offer.",
           "Defaults are included in primary rates. The default table is a fixed full-period reference and ignores the slicer.")
    add_visual(outcomes, "category_filter", "slicer", (32, 104, 260, 86), {"Values": [col("OutcomeRates", "category")]})
    card(outcomes, "share_card", measure("OutcomeRates", "Provider share of clear decisions"), (308, 104, 300, 86), TEAL)
    card(outcomes, "clear_card", measure("OutcomeRates", "Directional parents"), (624, 104, 300, 86), NAVY)
    card(outcomes, "coverage_card", measure("OutcomeRates", "Directional coverage"), (940, 104, 308, 86), BLUE)
    add_visual(outcomes, "provider_trend", "lineChart", (32, 206, 780, 236),
               {"Category": [col("OutcomeRates", "period")],
                "Y": [measure("OutcomeRates", "Provider share of clear decisions")]})
    add_visual(outcomes, "outcome_table", "tableEx", (828, 206, 420, 236),
               {"Values": [col("OutcomeRates", "period"), measure("OutcomeRates", "Provider share of clear decisions")]})
    add_visual(outcomes, "defaults", "tableEx", (32, 458, 780, 188),
               {"Values": [col("DefaultRatesAll", "default_status"), col("DefaultRatesAll", "directional_parents"),
                           col("DefaultRatesAll", "provider_rate")]})
    add_visual(outcomes, "how_to_read", "textbox", (828, 458, 420, 188),
               text=[("How to read", 14, NAVY, "Segoe UI Semibold"),
                     ("Provider share = provider-selected decisions divided by provider plus payer decisions.", 12, SLATE, "Segoe UI"),
                     ("Split and missing/other decisions are outside this share.", 12, SLATE, "Segoe UI")],
               fill="#FFFFFF", line=PANEL_LINE)

    # 5 Operations
    operations = pages_root / "operations"
    obsolete = operations / "visuals" / "duration_table"
    shutil.rmtree(obsolete, ignore_errors=True)
    chrome(operations, "Processing and timing",
           "Published quarterly activity. Disputes closed compared with disputes started in the same quarter.",
           "Closed / started is a same-quarter activity ratio, not the chance an initiated dispute is resolved. A financial priority matrix is unavailable.")
    add_visual(operations, "throughput", "lineChart", (32, 104, 520, 340),
               {"Category": [col("PublisherTotal", "period")], "Y": [measure("PublisherTotal", "Closed / started")]})
    add_visual(operations, "category_table", "tableEx", (568, 104, 680, 340),
               {"Values": [col("PublisherCategory", "period"), col("PublisherCategory", "scope"),
                           measure("PublisherCategory", "Category throughput")]})
    add_visual(operations, "duration_label", "textbox", (32, 460, 1216, 30),
               text=[("Published timing field: data quality check", 15, NAVY, "Segoe UI Semibold")])
    card(operations, "duration_checked", measure("DurationAudit", "Duration records checked"), (32, 500, 300, 130), NAVY)
    card(operations, "duration_conflicts", measure("DurationAudit", "Conflicting durations"), (348, 500, 300, 130), TEAL)
    add_visual(operations, "duration_note", "textbox", (664, 500, 584, 130),
               text=[("Why there is no duration trend", 14, NAVY, "Segoe UI Semibold"),
                     ("Timing starts at assignment before 2025 and at initiation from 2025, so the values cannot form one comparable trend.", 12, SLATE, "Segoe UI")],
               fill="#FFFFFF", line=PANEL_LINE)

    # 6 About
    about = pages_root / "about"
    chrome(about, "About the data", "Sources, populations and limits.", None)
    panels = [
        ("What this is", ["A descriptive view of Federal IDR (independent dispute resolution) activity for out-of-network payment disputes.",
                          "Built from official CMS public files, 2023 Q1 to 2025 Q4, using the portal files listed on 2026-12-09.",
                          "An independent portfolio study, not work for CMS or an insurer."], BLUE),
        ("Three separate populations", ["Publisher counts: CMS summary tables of disputes started, closed and decided.",
                                        "Service lines: public detail rows for closed payment decisions; one dispute can have many lines.",
                                        "Offer records: submitted offers and QPA; no public key links them to service lines."], TEAL),
        ("How to read the numbers", ["Counts are observations by quarter; a dispute may appear in more than one.",
                                     "Provider share = provider-selected divided by clear provider-or-payer decisions.",
                                     "Closed / started is same-quarter throughput, not a resolution rate."], NAVY),
        ("What it does not show", ["Insurer losses, savings or overpayment. QPA is a reference, not a fair price.",
                                   "One pooled duration: the timing definition changed in 2025.",
                                   "Rankings of services, places or organizations by financial impact."], CORAL),
    ]
    for i, (heading, bullets, accent) in enumerate(panels):
        x, y = 32 + (i % 2) * 616, 104 + (i // 2) * 276
        add_visual(about, f"panel_{i}", "textbox", (x, y + 5, 600, 256),
                   text=[(heading, 18, NAVY, "Segoe UI Semibold")] + [("\u2022  " + b, 14, SLATE, "Segoe UI") for b in bullets],
                   fill="#FFFFFF", line=PANEL_LINE)
        add_visual(about, f"panel_{i}_bar", "textbox", (x, y, 600, 5), text=" ", fill=accent, z=2)

    result = {title: identifier for identifier, title in pages}
    finish_accessibility(result)
    from .pbip_polish import polish
    polish(REPORT.parent)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="data/manifests/powerbi_phase9_2026-12-28_v23.json")
    args = parser.parse_args()
    if not (PROJECT / "HealthcareIDR.pbip").exists():
        raise FileNotFoundError("Scaffold the HealthcareIDR PBIP shell first")
    output_manifest = ROOT / args.manifest
    if output_manifest.exists():
        raise FileExistsError(output_manifest)
    sources = checked_sources()
    rows = tmdl_model(sources)
    pages = report_pages()
    artifact_files = sorted(p for p in PROJECT.rglob("*") if p.is_file() and ".pbi" not in p.parts)
    write_json(output_manifest, {
        "rules_version": "phase9-v1", "source_manifests": {
            str(phase): {"path": f"data/manifests/{name}",
                         "sha256": sha256(ROOT / "data" / "manifests" / name)}
            for phase, name in MANIFESTS.items()},
        "source_table_rows": rows, "pages": pages,
        "artifacts_sha256": {p.relative_to(ROOT).as_posix(): sha256(p) for p in artifact_files},
        "status": "PBIP files built; Desktop load and rendered visual verification are separate gates",
    })
    print(json.dumps({"pages": pages, "source_table_rows": rows,
                      "artifact_files": len(artifact_files)}, indent=2))


if __name__ == "__main__":
    main()
