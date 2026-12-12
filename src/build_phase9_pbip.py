"""Build the Phase 9 local PBIP model and report from accepted aggregate exports.

The project shell is created with Microsoft's powerbi-report-author scaffold CLI.
This module fills that shell without copying raw or row-level source data into Git.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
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
NAVY = "#17324D"
TEAL = "#087E8B"
BLUE = "#2D8CBE"
AMBER = "#D99828"
SLATE = "#506679"
CANVAS = "#F4F7FA"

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
           text: str | None = None) -> dict:
    result = {"$schema": SCHEMA + "visualContainer/2.9.0/schema.json", "name": name,
              "position": {"x": x, "y": y, "z": 1, "height": h, "width": w, "tabOrder": 0},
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
    if visual_type == "card":
        millions = name in {"initiations", "closures", "determinations", "other_code", "duration_checked"}
        result["visual"]["objects"] = {"labels": [{"properties": {
            "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D" if millions else "1D"}}},
            "labelPrecision": {"expr": {"Literal": {"Value": "1L" if millions else "0L"}}},
        }}]}
    chart_colors = {"bars_0": TEAL, "bars_1": BLUE, "bars_2": NAVY,
                    "gap_trend": TEAL, "ratio_trend": AMBER,
                    "provider_trend": TEAL, "throughput": NAVY}
    if name in chart_colors:
        result["visual"]["objects"] = {"dataPoint": [{"properties": {
            "defaultColor": {"solid": {"color": {"expr": {
                "Literal": {"Value": f"'{chart_colors[name]}'"}}}}}}}]}
    if text is not None:
        if name == "title":
            size, color, family = "28px", NAVY, "Segoe UI Semibold"
        elif name.endswith("label") or name.startswith("label_") or name in ("gap_label", "ratio_label", "coverage_label", "defaults_label", "duration_label"):
            size, color, family = "15px", NAVY, "Segoe UI Semibold"
        elif name == "caveat":
            size, color, family = "11px", SLATE, "Segoe UI"
        else:
            size, color, family = "13px", SLATE, "Segoe UI"
        result["visual"]["objects"] = {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": text, "textStyle": {
                "fontFamily": family, "fontSize": size, "color": color}}]}]}}]}
    return result


def col(table: str, name: str) -> tuple[str, str, str]:
    return table, name, "Column"


def measure(table: str, name: str) -> tuple[str, str, str]:
    return table, name, "Measure"


def add_visual(page: Path, name: str, kind: str, box: tuple[int, int, int, int],
               roles: dict | None = None, text: str | None = None) -> None:
    write_json(page / "visuals" / name / "visual.json", visual(name, kind, *box, roles, text))


def report_pages() -> dict[str, str]:
    theme_path = PROJECT / "HealthcareIDR.Report" / "StaticResources" / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
    theme = json.loads(theme_path.read_text(encoding="utf-8"))
    theme["dataColors"] = [TEAL, NAVY, AMBER, BLUE, "#795AA5", "#B6634A", "#567D53", "#8794A1"]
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
    ]
    pages_meta["pageOrder"] = [identifier for identifier, _ in pages]
    pages_meta["activePageName"] = first_id
    write_json(pages_root / "pages.json", pages_meta)
    for identifier, title in pages:
        page = pages_root / identifier
        page_color = {"solid": {"color": {"expr": {"Literal": {"Value": f"'{CANVAS}'"}}}}}
        write_json(page / "page.json", {"$schema": SCHEMA + "page/2.1.0/schema.json",
                    "name": identifier, "displayName": title, "displayOption": "FitToPage",
                    "height": 720, "width": 1280,
                    "objects": {"background": [{"properties": {"color": page_color,
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}}}]}})
        heading = {
            "Publisher overview": "Federal dispute activity",
            "Observed service mix": "Services in closed disputes",
            "Reimbursement distributions": "Payment offer patterns",
            "Determination outcomes": "Which offer was selected?",
            "Operational performance": "Processing and timing",
        }[title]
        add_visual(page, "title", "textbox", (32, 10, 1216, 60), text=heading)

    overview = pages_root / first_id
    add_visual(overview, "intro", "textbox", (32, 76, 1216, 40),
               text="Published quarterly counts, 2023 Q1-2025 Q4. A dispute may appear in more than one period.")
    for i, (label, name) in enumerate([("initiations", "Disputes started"), ("closures", "Disputes closed"),
                                        ("determinations", "Payment decisions")]):
        add_visual(overview, label, "card", (32 + i * 412, 128, 384, 116),
                   {"Values": [measure("PublisherTotal", name)]})
    add_visual(overview, "trend", "lineChart", (32, 278, 1216, 314),
               {"Category": [col("PublisherTotal", "period")],
                "Y": [measure("PublisherTotal", x) for x in ("Disputes started", "Disputes closed", "Payment decisions")]})
    add_visual(overview, "caveat", "textbox", (32, 610, 1216, 88),
               text="Publisher total overlaps category scopes. PUF parent observations are 41 below published determinations. Separate populations and reporting dates apply.")

    mix = pages_root / "service_mix"
    add_visual(mix, "intro", "textbox", (32, 76, 1216, 40),
               text="Service lines in the public files for closed payment decisions. These are line counts, not dispute counts.")
    add_visual(mix, "period_filter", "slicer", (32, 122, 270, 86),
               {"Values": [col("ServiceMix", "period")]})
    add_visual(mix, "category_filter", "slicer", (320, 122, 300, 86),
               {"Values": [col("ServiceMix", "category")]})
    add_visual(mix, "other_code", "card", (658, 116, 274, 100),
               {"Values": [measure("ServiceMix", "Other recorded code lines")]})
    add_visual(mix, "missing_code", "card", (946, 116, 302, 100),
               {"Values": [measure("ServiceMix", "Missing or marked code lines")]})
    for i, (label, metric) in enumerate([("Recorded service codes", "Recorded code lines"),
                                          ("Service locations", "Service location lines"),
                                          ("Line item types", "Line type lines")]):
        x = 32 + i * 412
        add_visual(mix, f"label_{i}", "textbox", (x, 222, 384, 40), text=label)
        add_visual(mix, f"bars_{i}", "barChart", (x, 264, 384, 354),
                   {"Category": [col("ServiceMix", "value_bucket")],
                    "Y": [measure("ServiceMix", metric)]})
    add_visual(mix, "caveat", "textbox", (32, 632, 1216, 66),
               text="Bars count service lines, not disputes. The code chart shows recorded codes; other and missing code lines are above. Each dimension describes the same lines.")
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

    finance = pages_root / "reimbursement"
    add_visual(finance, "intro", "textbox", (32, 76, 1216, 40),
               text="Single-item public offer records, 2023 Q3-2025 Q4. Each point is the middle eligible value; QPA is the reported payment reference.")
    add_visual(finance, "gap_label", "textbox", (32, 126, 590, 40), text="Median absolute submitted-offer gap (USD)")
    add_visual(finance, "gap_trend", "lineChart", (32, 168, 590, 254),
               {"Category": [col("FinancialDistribution", "period")],
                "Y": [measure("FinancialDistribution", "Quarter gap median USD")]})
    add_visual(finance, "ratio_label", "textbox", (658, 126, 590, 40), text="Median selected offer / recorded QPA")
    add_visual(finance, "ratio_trend", "lineChart", (658, 168, 590, 254),
               {"Category": [col("FinancialDistribution", "period")],
                "Y": [measure("FinancialDistribution", "Quarter prevailing to QPA median")]})
    add_visual(finance, "coverage_label", "textbox", (32, 432, 1216, 40), text="How many records were eligible each quarter")
    add_visual(finance, "coverage", "tableEx", (32, 476, 1216, 154),
               {"Values": [col("FinancialCoverage", x) for x in
                           ("period", "metric", "denominator_rows", "eligible_rows", "coverage")]})
    add_visual(finance, "caveat", "textbox", (32, 634, 1216, 64),
               text="QPA values may be placeholders or unit prices. Gaps are not insurer losses; ratios are not overpayment. No service/geography join or additive total exists.")

    outcomes = pages_root / "outcomes"
    add_visual(outcomes, "intro", "textbox", (32, 76, 1216, 40),
               text="Among decisions that clearly selected one side, this shows the provider share by quarter.")
    add_visual(outcomes, "category_filter", "slicer", (32, 122, 300, 82),
               {"Values": [col("OutcomeRates", "category")]})
    add_visual(outcomes, "provider_trend", "lineChart", (32, 216, 780, 276),
               {"Category": [col("OutcomeRates", "period")],
                "Y": [measure("OutcomeRates", "Provider share of clear decisions")]})
    add_visual(outcomes, "outcome_table", "tableEx", (840, 216, 408, 276),
               {"Values": [col("OutcomeRates", "period"),
                           measure("OutcomeRates", "Provider share of clear decisions")]})
    add_visual(outcomes, "defaults_label", "textbox", (32, 496, 780, 40),
               text="Defaulted disputes: full-period reference")
    add_visual(outcomes, "defaults", "tableEx", (32, 540, 780, 160),
               {"Values": [col("DefaultRatesAll", "default_status"),
                           col("DefaultRatesAll", "directional_parents"),
                           col("DefaultRatesAll", "provider_rate")]})
    add_visual(outcomes, "caveat", "textbox", (840, 532, 408, 156),
               text="Split and missing/other parents remain outside the directional denominator. Defaults are included in primary rates. The default table is a fixed full-window reference.")

    operations = pages_root / "operations"
    obsolete_duration_table = operations / "visuals" / "duration_table" / "visual.json"
    if obsolete_duration_table.exists():
        obsolete_duration_table.unlink()
        obsolete_duration_table.parent.rmdir()
    add_visual(operations, "intro", "textbox", (32, 76, 1216, 40),
               text="Published activity by quarter. The ratio compares disputes closed with disputes started in the same quarter.")
    add_visual(operations, "throughput", "lineChart", (32, 128, 520, 326),
               {"Category": [col("PublisherTotal", "period")],
                "Y": [measure("PublisherTotal", "Closed / started")]})
    add_visual(operations, "category_table", "tableEx", (570, 128, 678, 326),
               {"Values": [col("PublisherCategory", "period"), col("PublisherCategory", "scope"),
                           measure("PublisherCategory", "Category throughput")]})
    add_visual(operations, "duration_label", "textbox", (32, 470, 1216, 40),
               text="Published timing field: data quality check")
    add_visual(operations, "duration_checked", "card", (32, 514, 384, 118),
               {"Values": [measure("DurationAudit", "Duration records checked")]})
    add_visual(operations, "duration_conflicts", "card", (444, 514, 384, 118),
               {"Values": [measure("DurationAudit", "Conflicting durations")]})
    add_visual(operations, "duration_note", "textbox", (856, 520, 392, 108),
               text="Timing starts at assignment before 2025 and at initiation from 2025. These values cannot form one comparable trend.")
    add_visual(operations, "caveat", "textbox", (32, 642, 1216, 56),
               text="Closed / started is a same-quarter activity ratio, not the chance an initiated dispute is resolved. A financial priority matrix is unavailable.")
    return {title: identifier for identifier, title in pages}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="data/manifests/powerbi_phase9_2026-12-12_v18.json")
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
