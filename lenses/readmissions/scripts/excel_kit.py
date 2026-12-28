"""Shared look and building blocks for the Excel workbooks.

xlsxwriter writes sheets, formulas and charts; Excel then adds PivotTables and slicers and
calculates everything, so Excel must be installed to build a workbook.
"""
import re
import tempfile
import time
import warnings
import zipfile
from pathlib import Path

import pandas as pd
import xlsxwriter

FONT = "Segoe UI"
NAVY, BLUE, PALEBLUE = "#0E3D7E", "#257DE0", "#B6D5F8"
INK, MUTED, HAIR, PAGE, WHITE, INPUT = "#191919", "#5B6470", "#E3E8EF", "#F3F6FA", "#FFFFFF", "#FFF8E1"
GREEN, AMBER, RED, GREY = "#0AAC23", "#FBB315", "#DC3C3D", "#98A2B3"
ORANGE, TEAL = "#F47230", "#00B894"
UP, DOWN = "#006C10", "#A32021"
PILLS = {"good": ("#DFF5E3", "#006C10"), "warn": ("#FFF0CC", "#7A5200"), "bad": ("#FBE1E1", "#A32021"), "none": ("#EAEDF1", "#475467"), "info": ("#DCEBFC", "#0E3D7E")}
# commas are written out so numbers look the same whatever the computer's regional settings
INT = '[>=1000000]#\\,###\\,##0;[>=1000]#\\,##0;0'
USD = '[>=1000000]"$"#\\,###\\,##0;[>=1000]"$"#\\,##0;"$"0'
PCT, PCT1, PCT2, DATE = "0%", "0.0%", "0.00%", "mmm d, yyyy"
CARDS = [(1, 2), (4, 5), (7, 8), (10, 11), (13, 14)]
WL, WR = 676, 445  # pixel widths of the left and right chart areas


class Book:
    def __init__(self, path, title):
        self.wb = xlsxwriter.Workbook(path, {"use_future_functions": True, "nan_inf_to_errors": False})
        self.wb.set_properties({"title": title})
        self.wb.set_calc_mode("auto")
        self._f = {}

    def f(self, **k):
        key = tuple(sorted(k.items()))
        if key not in self._f:
            self._f[key] = self.wb.add_format({"font_name": FONT, "font_size": 10, "font_color": INK, "valign": "vcenter", **k})
        return self._f[key]

    def sheet(self, name, color=None, hidden=False):
        w = self.wb.add_worksheet(name)
        w.hide_gridlines(2)
        w.set_default_row(18)
        if color:
            w.set_tab_color(color)
        if hidden:
            w.hide()
        return w

    def band(self, w, title, sub):
        """Navy title band. A sub that starts with = is a formula."""
        f = self.f
        for r, h in enumerate((34, 22)):
            w.set_row(r, h, f(bg_color=NAVY))
        w.write_string(0, 1, title, f(bold=True, font_size=18, font_color=WHITE, bg_color=NAVY, valign="bottom"))
        (w.write_formula if sub.startswith("=") else w.write_string)(1, 1, sub, f(font_size=11, font_color="#DCE9FA", bg_color=NAVY, valign="top"))
        w.set_row(2, 12)

    # ---- dashboard page: five cards across -------------------------------------------------
    def page(self, w, last_row):
        bg = self.f(bg_color=PAGE)
        w.set_column(0, 0, 2.5, bg); w.set_column(15, 15, 2.5, bg); w.set_column(16, 40, 9, bg)
        for a, b in CARDS:
            w.set_column(a, b, 14.5, bg)
        for c in (3, 6, 9, 12):
            w.set_column(c, c, 1.7, bg)
        w.hide_row_col_headers(); w.set_landscape(); w.set_paper(1); w.fit_to_pages(1, 1); w.print_area(0, 0, last_row, 15)
        w.center_horizontally(); w.set_margins(.3, .3, .3, .3)
        w.set_row(3, 26); w.set_row(4, 36); w.set_row(5, 26); w.set_row(6, 12)

    def picker(self, w, label, value, source, name, wide=False, note=None):
        """Yellow drop-down in the title band."""
        f = self.f
        a = "H1:O1" if wide else "N1:O1"
        pf = f(bold=True, font_size=12 if wide else 11, bg_color=INPUT, indent=1)
        w.merge_range(a, "", pf)
        (w.write_formula if str(value).startswith("=") else w.write)(a.split(":")[0], value, pf)
        if label:
            w.write("F1" if wide else "L1", label, f(font_color="#DCE9FA", bg_color=NAVY, align="right", indent=1))
        w.data_validation(a.split(":")[0], {"validate": "list", "source": source, "error_message": "Pick a value from the list."})
        self.wb.define_name(name, f"='{w.get_name()}'!${a[0]}$1")

    def card(self, w, k, label, value, nf, sub, accent, subnf="General", size=22, signed=None):
        """One KPI. signed='up' colours a rise green and a fall red; 'down' does the reverse."""
        f, (a, b) = self.f, CARDS[k]
        w.merge_range(3, a, 3, b, label, f(bg_color=WHITE, font_color=MUTED, top=5, top_color=accent, indent=1, valign="bottom"))
        vf = f(bg_color=WHITE, bold=True, font_size=size, num_format=nf, align="left", indent=1)
        w.merge_range(4, a, 4, b, "", vf)
        self.put(w, 4, a, value, vf)
        sf = f(bg_color=WHITE, font_color=MUTED, num_format=subnf, align="left", indent=1, valign="top")
        w.merge_range(5, a, 5, b, "", sf)
        self.put(w, 5, a, sub, sf)
        if signed:
            c = f"${chr(65 + a)}$6"
            for op, col in ((">", UP if signed == "up" else DOWN), ("<", DOWN if signed == "up" else UP)):
                w.conditional_format(5, a, 5, b, {"type": "formula", "criteria": f"=AND(ISNUMBER({c}),{c}{op}0)", "format": self.wb.add_format({"font_color": col, "bold": True})})

    @staticmethod
    def put(w, r, c, v, fm):
        """Write a value or a formula. A formula that starts with @= is written as a dynamic array."""
        if isinstance(v, str) and v.startswith("@="):
            w.write_dynamic_array_formula(r, c, r, c, v[1:], fm)
        elif isinstance(v, str) and v.startswith("="):
            w.write_formula(r, c, v, fm)
        elif v is None or (isinstance(v, float) and v != v):
            w.write_blank(r, c, None, fm)
        elif isinstance(v, pd.Timestamp):
            w.write_datetime(r, c, v.to_pydatetime(), fm)
        elif isinstance(v, str):
            w.write_string(r, c, v, fm)
        else:
            w.write(r, c, v, fm)

    def panel(self, w, row, title, heads, rows, link=None, height=24, bold_first=3):
        """White table across the left area (columns B to I). heads: [(first col, last col, text, right?)];
        rows: list of rows, each a list of (formula, number format, bold)."""
        f = self.f
        w.set_row(row, 28); w.set_row(row + 1, 24)
        for c in range(1, 9):
            w.write_blank(row, c, None, f(bg_color=WHITE)); w.write_blank(row + 1, c, None, f(bg_color=WHITE, bottom=1, bottom_color=GREY))
        w.write(row, 1, title, f(bold=True, font_size=12, indent=1, bg_color=WHITE))
        if link:
            w.write_url(row, 8, f"internal:'{link[0]}'!A1", f(font_color=BLUE, underline=1, align="right", indent=1, bg_color=WHITE), link[1])
        for a, b, t, right in heads:
            w.write(row + 1, a, t, f(bg_color=WHITE, font_color=MUTED, bottom=1, bottom_color=GREY, indent=1, font_size=9, align="right" if right else "left"))
        for i, vals in enumerate(rows):
            r = row + 2 + i
            w.set_row(r, height)
            k = dict(bg_color=WHITE, bottom=1, bottom_color=HAIR, indent=1)
            for c in range(1, 9):
                w.write_blank(r, c, None, f(**k))
            for (a, b, _, right), (v, nf, bold) in zip(heads, vals):
                fm = f(num_format=nf, bold=bold or (a == 1 and i < bold_first), align="right" if right else "left", **k)
                if b > a:
                    w.merge_range(r, a, r, b, "", fm)
                self.put(w, r, a, v, fm)

    # ---- data and list sheets ---------------------------------------------------------------
    def table(self, w, name, df, cols, row=0, height=36, first=0, plain=False):
        """Excel table. cols: [(column in df or None, header, width, format, right?, formula)]; formula columns get grey headers unless plain."""
        f, n = self.f, len(df)
        spec = []
        for j, (key, head, width, nf, right, formula) in enumerate(cols):
            c = first + j
            al = "right" if right else "left"
            w.set_column(c, c, width)
            fm = f(num_format=nf, align=al, indent=1)
            hf = f(bold=True, font_color=WHITE, bg_color=MUTED if formula and not plain else NAVY, text_wrap=True, align=al, indent=1, valign="top")
            d = {"header": head, "header_format": hf, "format": fm}
            if formula:
                d["formula"] = formula
            else:
                for i, v in enumerate(df[key].tolist()):
                    self.put(w, row + 1 + i, c, None if v is pd.NA or v is None or v != v else v, fm)
            spec.append(d)
        w.add_table(row, first, row + n, first + len(cols) - 1, {"name": name, "style": "Table Style Light 1", "banded_rows": False, "columns": spec})
        w.set_row(row, height)
        return n

    def hairlines(self, w, rng, first):
        w.conditional_format(rng, {"type": "formula", "criteria": f'={first}<>""', "format": self.wb.add_format({"bottom": 1, "bottom_color": HAIR})})

    def pills(self, w, rng, first, kinds):
        for text, kind in kinds.items():
            bg, fg = PILLS[kind]
            w.conditional_format(rng, {"type": "formula", "criteria": f'={first}="{text}"', "format": self.wb.add_format({"bg_color": bg, "font_color": fg, "bold": True})})

    def databar(self, w, rng, color=PALEBLUE, top=None):
        w.conditional_format(rng, {"type": "data_bar", "bar_color": color, "bar_solid": True, "bar_border_color": color, "min_type": "num", "min_value": 0, **({"max_type": "num", "max_value": top} if top else {})})

    def listing(self, w, title, sub, cols, n, spill, first_key_col=2, pills=None, bars=()):
        """Ranked list that fills itself from one spilled formula. cols: [(header, width, format, right?)]."""
        f = self.f
        self.band(w, title, sub)
        w.set_column(0, 0, 2.5); w.set_column(1, 1, 6); w.set_row(3, 36)
        head = lambda right: f(bold=True, font_color=WHITE, bg_color=NAVY, text_wrap=True, indent=1, align="right" if right else "left")
        w.write(3, 1, "#", head(True))
        for j, (h, wd, nf, right) in enumerate(cols):
            w.set_column(2 + j, 2 + j, wd); w.write(3, 2 + j, h, head(right))
        w.set_column(2 + len(cols), 2 + len(cols), 2.5)
        for r in range(4, 4 + n):
            w.set_row(r, 22)
            w.write_formula(r, 1, f'=IF(OR(C{r + 1}="",ISTEXT(D{r + 1})*(D{r + 1}="")),"",{r - 3})', f(num_format="0", align="right", indent=1, font_color=MUTED))
            for j, (h, wd, nf, right) in enumerate(cols):
                w.write_blank(r, 2 + j, None, f(num_format=nf, align="right" if right else "left", indent=1, bold=j == 0))
        w.write_dynamic_array_formula(4, 2, 4, 2, spill, f(indent=1, bold=True, num_format=cols[0][2]))
        last = chr(66 + len(cols))
        self.hairlines(w, f"B5:{last}{4 + n}", "$C5")
        for col, kinds in (pills or {}).items():
            self.pills(w, f"{col}5:{col}{4 + n}", f"${col}5", kinds)
        for b in bars:
            self.databar(w, f"{b}5:{b}{4 + n}")
        w.freeze_panes(4, 3); w.set_landscape(); w.fit_to_pages(1, 0); w.repeat_rows(3); w.hide_row_col_headers()

    # ---- charts -----------------------------------------------------------------------------
    @staticmethod
    def axis(**k):
        return {"num_font": {"name": FONT, "size": 9, "color": MUTED}, "line": {"color": HAIR}, "major_tick_mark": "none", "minor_tick_mark": "none", **k}

    def _finish(self, ch, title, w, h, legend):
        ch.set_title({"name": title, "name_font": {"name": FONT, "size": 12, "bold": True, "color": INK}, "overlay": False, "layout": {"x": 0.018, "y": 0.035}})
        ch.set_legend({"position": "top", "font": {"name": FONT, "size": 9, "color": MUTED}} if legend else {"none": True})
        ch.set_chartarea({"border": {"none": True}, "fill": {"color": WHITE}}); ch.set_plotarea({"fill": {"none": True}})
        ch.set_size({"width": w, "height": h})

    def line(self, w, cell, title, cats, series, nf, size, every=1, lo=0, hi=None, date=None, alt=None):
        """series: [(name, values range, colour, strong?)]"""
        ch = self.wb.add_chart({"type": "line"})
        for name, vals, color, strong in series:
            ch.add_series({"name": name, "categories": cats, "values": vals, "line": {"color": color, "width": 2.75 if strong else 1.75},
                           **({"marker": {"type": "circle", "size": 5, "fill": {"color": color}, "border": {"color": WHITE}}} if strong else {})})
        ch.set_x_axis(self.axis(interval_unit=every, text_axis=True, label_position="low", **({"num_format": date} if date else {})))
        ch.set_y_axis(self.axis(num_format=nf, major_gridlines={"visible": True, "line": {"color": HAIR, "width": .75}}, **({"min": lo} if lo is not None else {}), **({"max": hi} if hi else {})) | {"line": {"none": True}})
        self._finish(ch, title, *size, len(series) > 1)
        ch.show_na_as_empty_cell()
        w.insert_chart(cell, ch, {"object_position": 1, "description": alt or title})

    def bars(self, w, cell, title, cats, series, nf, size, colors=None, gap=45, left=.27, label_size=10, column=False, hi=None, alt=None, lo=0, neg=None):
        """series: [(name, values range, colour)]; colors: one colour per bar for a single series; neg: colour of bars below zero."""
        ch = self.wb.add_chart({"type": "column" if column else "bar"})
        lab = {"value": True, "num_format": nf, "font": {"name": FONT, "size": label_size, "bold": True, "color": INK}}
        for name, vals, color in series:
            ch.add_series({"name": name, "categories": cats, "values": vals, "gap": gap, **({"overlap": -5} if len(series) > 1 else {}), "fill": {"color": color}, "data_labels": lab, **({"invert_if_negative": True, "invert_if_negative_color": neg} if neg else {}),
                           **({"points": [{"fill": {"color": c}} for c in colors]} if colors else {})})
        catx = self.axis(**({} if column else {"reverse": True}), label_position="low") | {"line": {"color": HAIR} if column else {"none": True}, "num_font": {"name": FONT, "size": 10, "color": INK}}
        val = {"visible": False, "major_gridlines": {"visible": False}, **({"min": lo} if lo is not None else {}), **({"max": hi} if hi else {})}
        (ch.set_x_axis if column else ch.set_y_axis)(catx)
        (ch.set_y_axis if column else ch.set_x_axis)(val)
        self._finish(ch, title, *size, len(series) > 1)
        top = 70 / size[1] if len(series) > 1 else 48 / size[1]
        ch.set_plotarea({"layout": {"x": .04, "y": top, "width": .92, "height": .68}} if column else {"layout": {"x": left, "y": top, "width": .98 - left - .17, "height": .95 - top}})
        w.insert_chart(cell, ch, {"object_position": 1, "description": alt or title})

    def scatter(self, w, cell, title, groups, xname, yname, xnf, ynf, size, alt=None, xr=(None, None), yr=(None, None)):
        """groups: [(name, x range, y range, colour)]"""
        ch = self.wb.add_chart({"type": "scatter"})
        for name, x, y, color in groups:
            ch.add_series({"name": name, "categories": x, "values": y, "marker": {"type": "circle", "size": 7, "fill": {"color": color, "transparency": 15}, "border": {"color": WHITE}}})
        nm = {"name": FONT, "size": 9, "bold": False, "color": MUTED}
        grid = {"visible": True, "line": {"color": HAIR, "width": .75}}
        rng = lambda r: {**({"min": r[0]} if r[0] is not None else {}), **({"max": r[1]} if r[1] is not None else {})}
        ch.set_x_axis(self.axis(name=xname, name_font=nm, num_format=xnf, major_gridlines={"visible": False}, **rng(xr)))
        ch.set_y_axis(self.axis(name=yname, name_font=nm, num_format=ynf, major_gridlines=grid, **rng(yr)) | {"line": {"none": True}})
        self._finish(ch, title, *size, len(groups) > 1)
        w.insert_chart(cell, ch, {"object_position": 1, "description": alt or title})

    # ---- explore sheet (filled in by Excel) and notes -----------------------------------------
    def explore(self, w, title, sub, widths):
        self.band(w, title, sub)
        for c, wd in widths.items():
            w.set_column(c, c, wd)
        for k in range(3, 12):
            w.set_row(k, 13)
        w.hide_row_col_headers(); w.set_landscape(); w.fit_to_pages(1, 1)

    def notes(self, w, title, sub, sections, start=3, widths=(2.5, 30, 95)):
        """Definitions and limits: sections = [(heading, [(term, meaning)])]."""
        f = self.f
        if title:
            self.band(w, title, sub)
        for c, wd in enumerate(widths):
            w.set_column(c, c, wd)
        r = start
        for head, rows in sections:
            w.set_row(r, 26); w.write(r, 1, head, f(bold=True, font_size=12)); r += 1
            for a, b in rows:
                w.set_row(r, 20 if len(b) < widths[2] * 1.25 else 36)
                w.write(r, 1, a, f(bold=True, indent=1, bottom=1, bottom_color=HAIR)); w.write(r, 2, b, f(indent=1, text_wrap=True, bottom=1, bottom_color=HAIR)); r += 1
            r += 1
        w.set_landscape(); w.fit_to_pages(1, 0)
        return r


# ---------- Excel automation: PivotTables, slicers, calculation ----------
def rgb(h):
    return int(h[5:7] + h[3:5] + h[1:3], 16)


def patient(fn, tries=90):
    """Excel refuses calls while it is busy; wait and try again."""
    import pywintypes
    for _ in range(tries):
        try:
            return fn()
        except (pywintypes.com_error, AttributeError) as e:
            if getattr(e, "hresult", -2147418111) not in (-2147418111, -2147417846):
                raise
            time.sleep(1)
    raise RuntimeError("Excel stayed busy")


FN = {"sum": -4157, "count": -4112, "avg": -4106, "max": -4136, "min": -4139}


def finish(src: Path, out: Path, sheet=None, source=None, pivots=(), slicers=(), chart=None, titles=None, home="Dashboard"):
    """pivots: [dict(cell, name, row, values=[(field, caption, fn, format)], col, top, total)]
    slicers: dict(from, to, fields=[(field, columns, share, button height, optional order)]); chart: dict(pivot, box=(first cell, last cell), title, kind, format, colors)"""
    import win32com.client
    x = win32com.client.DispatchEx("Excel.Application")
    try:
        patient(lambda: setattr(x, "DisplayAlerts", False))
        wb = patient(lambda: x.Workbooks.Open(str(src)))
        patient(lambda: x.CalculateFull())
        while patient(lambda: x.CalculationState) != 0:
            time.sleep(.3)
        for i, h in {5: BLUE, 6: ORANGE, 7: TEAL, 8: "#F2A600", 9: "#6A4CE2", 10: NAVY}.items():
            wb.Theme.ThemeColorScheme.Colors(i).RGB = rgb(h)
        made = {}
        if sheet:
            ws = wb.Worksheets(sheet)
            pc = wb.PivotCaches().Create(1, source)
            pc.RefreshOnFileOpen = False
            for d in pivots:
                p = pc.CreatePivotTable(ws.Range(d["cell"]), d["name"])
                p.ManualUpdate, p.HasAutoFormat = True, False
                p.RowAxisLayout(1)
                p.PivotFields(d["row"]).Orientation = 1
                if d.get("col"):
                    p.PivotFields(d["col"]).Orientation = 2
                taken = {q.Name for q in p.PivotFields()}
                vals = [(a, b + " " if b in taken else b, c, n) for a, b, c, n in d["values"]]  # a caption cannot repeat a field name
                for fld, cap, fn, nf in vals:
                    p.AddDataField(p.PivotFields(fld), cap, FN[fn]).NumberFormat = nf
                p.ManualUpdate = False
                if d.get("order"):
                    for i, item in enumerate(d["order"], 1):
                        try:
                            p.PivotFields(d["row"]).PivotItems(item).Position = i
                        except Exception:  # an item can be absent from the data
                            pass
                if d.get("col_order"):
                    for i, item in enumerate(d["col_order"], 1):
                        try:
                            p.PivotFields(d["col"]).PivotItems(item).Position = i
                        except Exception:
                            pass
                if d.get("top"):
                    p.PivotFields(d["row"]).AutoSort(2, vals[0][1])
                    p.PivotFields(d["row"]).PivotFilters.Add2(1, p.DataFields(1), d["top"])
                p.TableStyle2 = "PivotStyleLight16"
                p.GrandTotalName = d.get("total", "Total")
                p.ColumnGrand, p.RowGrand = d.get("grand", True), d.get("row_total", True)
                p.DisplayNullString, p.NullString = True, ""
                p.ShowDrillIndicators = False
                if d.get("col"):
                    p.CompactLayoutColumnHeader = d["col"]
                t = p.TableRange1
                t.Font.Name, t.Font.Size, t.RowHeight = FONT, 10, 20
                for c in range(2, t.Columns.Count + 1):
                    for r in ((1, 2) if d.get("col") else (1,)):
                        t.Cells(r, c).HorizontalAlignment = -4152
                made[d["name"]] = p
            for cell, text in (titles or {}).items():
                r = ws.Range(cell)
                r.Value, r.Font.Name, r.Font.Size, r.Font.Bold, r.RowHeight = text, FONT, 12, True, 26
            if slicers:
                a, b = slicers["from"], slicers["to"]
                top, left = ws.Range(a).Top, ws.Range(a).Left
                right = ws.Range(b).Left + ws.Range(b).Width
                fields = slicers["fields"]
                gap = 12
                unit = (right - left - gap * (len(fields) - 1)) / sum(q[2] for q in fields)
                first = list(made.values())[0]
                for fld, ncol, share, tall, *_ in fields:
                    sc = wb.SlicerCaches.Add2(first, fld)
                    s = sc.Slicers.Add(ws)
                    s.Name, s.Caption, s.NumberOfColumns = "sl" + re.sub(r"\W", "", fld), fld, ncol
                    s.Top, s.Left, s.Width, s.Height = top, left, unit * share, 108
                    s.Style, s.RowHeight = "SlicerStyleLight1", tall
                    sc.CrossFilterType = 2
                    for p in list(made.values())[1:]:
                        sc.PivotTables.AddPivotTable(p)
                    left += unit * share + gap
                    if fld in slicers.get("start", {}):  # open with one choice made
                        for q in sc.SlicerItems:
                            q.Selected = q.Name == slicers["start"][fld]
            if chart:
                a, b = (ws.Range(q) for q in chart["box"])
                sh = ws.Shapes.AddChart2(-1, chart.get("kind", 51), a.Left, a.Top, b.Left + b.Width - a.Left, b.Top + b.Height - a.Top)
                sh.Name, sh.AlternativeText = chart["title"], chart["title"]
                c = sh.Chart
                c.SetSourceData(made[chart["pivot"]].TableRange1)
                c.ChartType = chart.get("kind", 51)
                c.ShowAllFieldButtons = False
                c.HasTitle = True
                c.ChartTitle.Text = chart["title"]
                c.ChartArea.Font.Name = FONT
                c.ChartTitle.Font.Size, c.ChartTitle.Font.Bold, c.ChartTitle.Font.Color = 12, True, rgb(INK)
                c.ChartTitle.Left = 0
                c.ChartArea.Format.Line.Visible = False
                n = c.SeriesCollection().Count
                c.HasLegend = n > 1
                if n > 1:
                    c.Legend.Position = -4160
                c.ChartGroups(1).GapWidth = 60
                if chart.get("kind", 51) in (51, 57) and n > 1:
                    c.ChartGroups(1).Overlap = -5
                for i, h in enumerate(chart["colors"][:n], 1):
                    c.SeriesCollection(i).Format.Fill.ForeColor.RGB = rgb(h)
                v = c.Axes(2)
                v.MajorGridlines.Format.Line.ForeColor.RGB = rgb(HAIR)
                v.TickLabels.NumberFormat = chart["format"].replace('"$"', "[$$-409]")  # a plain $ would follow the computer's currency
                v.Format.Line.Visible = False
                if chart.get("kind") in (57, 58, 59):
                    c.Axes(1).ReversePlotOrder = True
        for w in wb.Worksheets:
            if w.Visible == -1:
                w.Activate()
                x.ActiveWindow.ScrollRow = x.ActiveWindow.ScrollColumn = 1
                w.Range("A1").Select()
        wb.Worksheets(home).Activate()
        patient(lambda: wb.SaveAs(str(out), 51))
        wb.Close(False)
    finally:
        patient(lambda: x.Quit())


def order_slicer(xml: str, names: list, order: list) -> str:
    """Put slicer buttons in a set order; Excel itself only offers A to Z."""
    m = re.search(r"(<items [^>]*>)(.*?)(</items>)", xml, re.S)
    tags = re.findall(r"<i [^>]*/>", m.group(2))
    rank = lambda tag: (lambda n: order.index(n) if n in order else len(order))(names[int(re.search(r'x="(\d+)"', tag).group(1))])
    return xml[:m.start(2)] + "".join(sorted(tags, key=rank)) + xml[m.end(2):]


def tidy_copy(src: Path, out: Path, orders: dict):
    """Copy the workbook without the folder path Excel stores inside it, and with slicer buttons in order."""
    from html import unescape
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        items = {}
        for n in a.namelist():
            if orders and "pivotCacheDefinition" in n and n.endswith(".xml"):
                for name, body in re.findall(r'<cacheField name="([^"]*)"[^>]*>(.*?)</cacheField>', a.read(n).decode("utf-8"), re.S):
                    items[unescape(name)] = [unescape(v) for v in re.findall(r'<s v="([^"]*)"', body)]
        for i in a.infolist():
            data = a.read(i)
            if i.filename == "xl/workbook.xml":
                data = re.sub(rb"<mc:AlternateContent(?:(?!</mc:AlternateContent>).)*absPath.*?</mc:AlternateContent>", b"", data, flags=re.S)
            if i.filename.startswith("xl/slicerCaches/"):
                x = data.decode("utf-8")
                f = unescape(re.search(r'sourceName="([^"]*)"', x).group(1))
                if f in orders:
                    data = order_slicer(x, items[f], orders[f]).encode("utf-8")
            b.writestr(i, data)


def build(out: Path, write, **excel):
    """write(path) makes the plain workbook; Excel then finishes it."""
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        a, b = Path(d) / "plain.xlsx", Path(d) / "final.xlsx"
        write(a)
        finish(a, b, **excel)
        tidy_copy(b, out, {f[0]: f[4] for f in (excel.get("slicers") or {}).get("fields", []) if len(f) > 4})
    print("wrote", out, f"{out.stat().st_size / 1e6:.1f} MB")


def errors(path):
    """Cells that show an Excel error, sheet by sheet."""
    import openpyxl
    warnings.filterwarnings("ignore", module="openpyxl")
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    return [(w.title, c.coordinate, c.value) for w in wb for r in w.iter_rows() for c in r if isinstance(c.value, str) and re.match(r"#(N/A|REF|VALUE|NAME|DIV|NUM|SPILL|CALC|NULL)", c.value)]
