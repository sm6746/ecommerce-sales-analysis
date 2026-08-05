"""
E-Commerce Sales Analysis
src/report_builder.py

Professional Excel report generator using openpyxl.
Produces a multi-sheet FS-style workbook with:
  - Sheet 1: Executive Summary (KPI Scorecard)
  - Sheet 2: Revenue Report    (MoM trend + variance)
  - Sheet 3: Orders Report     (volume, fulfillment, AOV)
  - Sheet 4: Category Report   (revenue share, margin, returns)
  - Sheet 5: Customer Insights (segments, top customers)
  - Embedded charts on relevant sheets
"""

import os
from datetime import date
from typing import Any

import yaml
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.chart.label import DataLabelList


with open("config/config.yaml") as f:
    cfg = yaml.safe_load(f)

COMPANY    = cfg["reporting"]["company_name"]
CURRENCY   = cfg["reporting"]["currency_symbol"]
REPORT_DIR = cfg["paths"]["reports"]
os.makedirs(REPORT_DIR, exist_ok=True)

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ─── Palette ─────────────────────────────────────────────────────────────────

class Colors:
    NAVY        = "1A2B5E"   # Header dark navy
    BLUE        = "2E4A9E"   # Primary accent blue
    LIGHT_BLUE  = "D6E4F7"   # Header background light
    GREEN       = "1A7A4A"   # Positive value
    RED         = "C0392B"   # Negative value
    AMBER       = "D4880A"   # Warning / at-risk
    WHITE       = "FFFFFF"
    LIGHT_GRAY  = "F2F4F8"
    MID_GRAY    = "D9DDE8"
    DARK_TEXT   = "1C1C2E"
    SECTION_BG  = "EBF0FB"   # Section label row background


# ─── Style Helpers ────────────────────────────────────────────────────────────

def _font(bold=False, size=10, color=Colors.DARK_TEXT, italic=False):
    return Font(name="Calibri", bold=bold, size=size, color=color, italic=italic)

def _fill(hex_color: str):
    return PatternFill(fill_type="solid", fgColor=hex_color)

def _align(h="left", v="center", wrap=False):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

def _border(sides="all", style="thin"):
    s = Side(style=style)
    n = Side(border_style=None)
    if sides == "all":
        return Border(left=s, right=s, top=s, bottom=s)
    if sides == "bottom":
        return Border(bottom=s)
    if sides == "outer":
        return Border(left=s, right=s, top=s, bottom=s)
    return Border()


def _set_cell(ws, row: int, col: int, value: Any,
              bold=False, font_size=10, font_color=Colors.DARK_TEXT,
              bg_color=None, align_h="left", align_v="center",
              border=None, wrap=False, italic=False, number_format=None):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font      = _font(bold=bold, size=font_size, color=font_color, italic=italic)
    cell.alignment = _align(h=align_h, v=align_v, wrap=wrap)
    if bg_color:
        cell.fill = _fill(bg_color)
    if border:
        cell.border = border
    if number_format:
        cell.number_format = number_format
    return cell


def _merge(ws, row1, col1, row2, col2, value="", **kwargs):
    ws.merge_cells(
        start_row=row1, start_column=col1,
        end_row=row2,   end_column=col2
    )
    _set_cell(ws, row1, col1, value, **kwargs)


# ─── Report Builder ──────────────────────────────────────────────────────────

class ReportBuilder:
    """Builds the full FS-style Excel workbook from KPI results."""

    def __init__(self, kpis: dict):
        self.kpis   = kpis
        self.wb     = Workbook()
        self.wb.remove(self.wb.active)   # Remove default empty sheet
        self.report_date = date.today().strftime("%B %d, %Y")

    # ──────────────────── SHEET HEADER ────────────────────────────────────────

    def _write_header(self, ws, title: str, subtitle: str, ncols: int = 12):
        ws.row_dimensions[1].height = 10
        ws.row_dimensions[2].height = 36
        ws.row_dimensions[3].height = 22
        ws.row_dimensions[4].height = 18
        ws.row_dimensions[5].height = 10

        # Top border stripe
        for c in range(1, ncols + 1):
            ws.cell(row=1, column=c).fill = _fill(Colors.NAVY)

        # Title row (merged)
        ws.merge_cells(start_row=2, start_column=1,
                       end_row=2,   end_column=ncols)
        cell = ws.cell(row=2, column=1, value=f"  {COMPANY}  —  {title}")
        cell.font      = Font(name="Calibri", bold=True, size=18, color=Colors.WHITE)
        cell.fill      = _fill(Colors.NAVY)
        cell.alignment = Alignment(horizontal="left", vertical="center")

        # Subtitle
        ws.merge_cells(start_row=3, start_column=1,
                       end_row=3,   end_column=ncols)
        cell = ws.cell(row=3, column=1, value=f"  {subtitle}")
        cell.font      = Font(name="Calibri", size=11, color="AABDD6", italic=True)
        cell.fill      = _fill(Colors.NAVY)
        cell.alignment = Alignment(horizontal="left", vertical="center")

        # Report date
        ws.merge_cells(start_row=4, start_column=1,
                       end_row=4,   end_column=ncols)
        cell = ws.cell(row=4, column=1, value=f"  Generated: {self.report_date}  |  Fiscal Year 2024")
        cell.font      = Font(name="Calibri", size=9, color="8899BB")
        cell.fill      = _fill(Colors.NAVY)
        cell.alignment = Alignment(horizontal="left", vertical="center")

        # Spacer
        for c in range(1, ncols + 1):
            ws.cell(row=5, column=c).fill = _fill(Colors.BLUE)

        return 6   # next available row

    def _section_label(self, ws, row: int, label: str, ncols: int = 12) -> int:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
        ws.row_dimensions[row].height = 20
        cell = ws.cell(row=row, column=1, value=f"  {label.upper()}")
        cell.font      = Font(name="Calibri", bold=True, size=9, color=Colors.NAVY)
        cell.fill      = _fill(Colors.SECTION_BG)
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border    = _border("bottom")
        return row + 1

    def _col_headers(self, ws, row: int, headers: list, start_col: int = 1) -> int:
        ws.row_dimensions[row].height = 18
        for i, h in enumerate(headers):
            _set_cell(ws, row, start_col + i, h,
                      bold=True, font_size=9, font_color=Colors.WHITE,
                      bg_color=Colors.BLUE, align_h="center",
                      border=_border("all"))
        return row + 1

    def _fmt_currency(self, v) -> str:
        try:
            return f"{CURRENCY}{float(v):,.0f}"
        except Exception:
            return str(v)

    def _fmt_pct(self, v) -> str:
        try:
            return f"{float(v):.1f}%"
        except Exception:
            return str(v)

    def _pct_color(self, v) -> str:
        try:
            return Colors.GREEN if float(v) >= 0 else Colors.RED
        except Exception:
            return Colors.DARK_TEXT

    # ──────────────────── EXECUTIVE SUMMARY ──────────────────────────────────

    def _build_executive_summary(self):
        ws = self.wb.create_sheet("Executive Summary")
        ws.sheet_view.showGridLines = False
        ws.column_dimensions["A"].width = 3

        # Column widths
        widths = [3, 24, 18, 18, 18, 18, 3, 20, 16, 16, 3]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        row = self._write_header(ws, "Executive Summary",
                                 "Annual KPI Scorecard — Financial Statement View",
                                 ncols=11)

        summ = self.kpis["summary"]
        q_df = self.kpis["quarterly_revenue"]
        cat  = self.kpis["category_summary"]
        mon  = self.kpis["monthly_revenue"]

        # ── KPI SCORECARD CARDS ───────────────────────────────────────────────
        row = self._section_label(ws, row, "Key Performance Indicators", ncols=11)
        row += 1

        kpi_cards = [
            ("Total Revenue",     self._fmt_currency(summ["total_revenue"]),
             f"Target: {self._fmt_currency(summ['revenue_target'])}",
             Colors.GREEN if summ["total_revenue"] >= summ["revenue_target"] else Colors.RED),
            ("Total Orders",      f"{summ['total_orders']:,}",
             "Completed orders only", Colors.BLUE),
            ("Avg. Order Value",  self._fmt_currency(summ["avg_order_value"]),
             f"Target: {CURRENCY}{cfg['kpis']['aov_target']:,}", Colors.BLUE),
            ("Gross Profit",      self._fmt_currency(summ["total_profit"]),
             f"GP Margin: {summ['gp_margin_pct']:.1f}%",
             Colors.GREEN if summ["gp_margin_pct"] >= 30 else Colors.AMBER),
            ("Target Attainment", f"{summ['target_attainment']:.1f}%",
             f"vs ${summ['revenue_target']/1e6:.1f}M Annual Target",
             Colors.GREEN if summ["target_attainment"] >= 100 else Colors.AMBER),
        ]

        col_positions = [2, 4, 6, 8, 10]
        for (label, value, sub, color), col in zip(kpi_cards, col_positions):
            # Card top
            ws.merge_cells(start_row=row,     start_column=col,
                           end_row=row,       end_column=col + 1)
            ws.merge_cells(start_row=row + 1, start_column=col,
                           end_row=row + 1,   end_column=col + 1)
            ws.merge_cells(start_row=row + 2, start_column=col,
                           end_row=row + 2,   end_column=col + 1)
            ws.merge_cells(start_row=row + 3, start_column=col,
                           end_row=row + 3,   end_column=col + 1)

            ws.row_dimensions[row].height     = 8
            ws.row_dimensions[row + 1].height = 24
            ws.row_dimensions[row + 2].height = 30
            ws.row_dimensions[row + 3].height = 18

            _set_cell(ws, row,     col, "", bg_color=color)
            _set_cell(ws, row + 1, col, label, bold=True, font_size=9,
                      font_color=Colors.DARK_TEXT, bg_color=Colors.LIGHT_GRAY,
                      align_h="center")
            _set_cell(ws, row + 2, col, value, bold=True, font_size=18,
                      font_color=color, bg_color=Colors.WHITE, align_h="center")
            _set_cell(ws, row + 3, col, sub, font_size=8, italic=True,
                      font_color="888888", bg_color=Colors.WHITE, align_h="center")

        row += 5

        # ── INCOME STATEMENT STYLE P&L ─────────────────────────────────────
        row += 1
        row = self._section_label(ws, row, "Profit & Loss Summary — FY 2024", ncols=11)

        headers = ["", "Metric", "FY 2024 Actual", "Target", "Variance", "Attainment %"]
        row = self._col_headers(ws, row, headers, start_col=2)

        if not mon.empty:
            total_rev    = mon["gross_revenue"].sum()
            total_net    = mon["net_revenue"].sum()
            total_profit = mon["gross_profit"].sum()
        else:
            total_rev = total_net = total_profit = 0

        pnl_rows = [
            ("REVENUE",              None,        None,        None,  True,  Colors.SECTION_BG),
            ("  Gross Revenue",      total_rev,   1_800_000,   None,  False, None),
            ("  Net Revenue",        total_net,   1_650_000,   None,  False, None),
            ("",                     None,        None,        None,  False, None),
            ("COST OF GOODS",        None,        None,        None,  True,  Colors.SECTION_BG),
            ("  Cost of Sales",      total_rev - total_profit, 990_000, None, False, None),
            ("",                     None,        None,        None,  False, None),
            ("GROSS PROFIT",         total_profit, 810_000,   None,  True,  Colors.LIGHT_BLUE),
        ]

        for (label, actual, target, _, is_header, bg) in pnl_rows:
            ws.row_dimensions[row].height = 18 if is_header else 16
            bg_use = bg if bg else Colors.WHITE
            _set_cell(ws, row, 2, "", bg_color=bg_use)
            _set_cell(ws, row, 3, label, bold=is_header, font_size=10,
                      bg_color=bg_use, font_color=Colors.NAVY if is_header else Colors.DARK_TEXT)
            if actual is not None:
                _set_cell(ws, row, 4, actual, align_h="right", bg_color=bg_use,
                          number_format='$#,##0')
                _set_cell(ws, row, 5, target, align_h="right", bg_color=bg_use,
                          number_format='$#,##0')
                variance = actual - target
                v_color  = Colors.GREEN if variance >= 0 else Colors.RED
                _set_cell(ws, row, 6, variance, align_h="right", bg_color=bg_use,
                          font_color=v_color, bold=is_header, number_format='$#,##0')
                att_pct = actual / target * 100 if target else 0
                _set_cell(ws, row, 7, f"{att_pct:.1f}%", align_h="right",
                          bg_color=bg_use, font_color=v_color, bold=is_header)
            else:
                for c in range(4, 8):
                    _set_cell(ws, row, c, "", bg_color=bg_use)
            row += 1

        # ── QUARTERLY BREAKDOWN ────────────────────────────────────────────
        row += 2
        row = self._section_label(ws, row, "Quarterly Performance", ncols=11)
        hdrs = ["", "Quarter", "Gross Revenue", "Gross Profit", "GP Margin %", "Orders"]
        row  = self._col_headers(ws, row, hdrs, start_col=2)

        if not q_df.empty:
            for _, qr in q_df.iterrows():
                ws.row_dimensions[row].height = 16
                _set_cell(ws, row, 2, "")
                _set_cell(ws, row, 3, f"{qr.get('year','')} {qr.get('quarter','')}",
                          bold=True, align_h="center")
                _set_cell(ws, row, 4, qr.get("gross_revenue", 0),
                          align_h="right", number_format='$#,##0')
                _set_cell(ws, row, 5, qr.get("gross_profit", 0),
                          align_h="right", number_format='$#,##0')
                margin = qr.get("gp_margin_pct", 0)
                _set_cell(ws, row, 6, f"{margin:.1f}%", align_h="right",
                          font_color=Colors.GREEN if margin >= 30 else Colors.AMBER)
                _set_cell(ws, row, 7, int(qr.get("total_orders", 0)),
                          align_h="right")

                # Alternate row shading
                if row % 2 == 0:
                    for c in range(2, 8):
                        ws.cell(row=row, column=c).fill = _fill(Colors.LIGHT_GRAY)
                row += 1

    # ──────────────────── REVENUE REPORT ─────────────────────────────────────

    def _build_revenue_report(self):
        ws = self.wb.create_sheet("Revenue Report")
        ws.sheet_view.showGridLines = False

        col_widths = [3, 12, 16, 16, 16, 14, 14, 14, 14, 3]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        row = self._write_header(ws, "Revenue Report",
                                 "Month-over-Month Revenue, Variance & Target Analysis",
                                 ncols=9)
        row = self._section_label(ws, row, "Monthly Revenue Trend", ncols=9)

        headers = ["", "Period", "Gross Revenue", "Net Revenue", "Gross Profit",
                   "GP Margin %", "MoM Variance", "MoM %", "vs Target"]
        row = self._col_headers(ws, row, headers, start_col=1)

        df = self.kpis["monthly_revenue"]
        data_start_row = row

        if not df.empty:
            for _, r in df.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                _set_cell(ws, row, 1, "", bg_color=bg)
                period = str(r.get("period", ""))
                try:
                    m = int(period.split("-")[1])
                    display_period = f"{MONTH_NAMES[m-1]} {period[:4]}"
                except Exception:
                    display_period = period
                _set_cell(ws, row, 2, display_period, bold=True, bg_color=bg)
                _set_cell(ws, row, 3, r.get("gross_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 4, r.get("net_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 5, r.get("gross_profit", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                gpm = r.get("gp_margin_pct", 0)
                _set_cell(ws, row, 6, f"{gpm:.1f}%", align_h="right", bg_color=bg,
                          font_color=Colors.GREEN if gpm >= 30 else Colors.AMBER)
                mom_v = r.get("mom_variance", None)
                mom_p = r.get("mom_pct", None)
                if pd.isna(mom_v) or mom_v is None:
                    _set_cell(ws, row, 7, "—", align_h="center", bg_color=bg)
                    _set_cell(ws, row, 8, "—", align_h="center", bg_color=bg)
                else:
                    vc = Colors.GREEN if float(mom_v) >= 0 else Colors.RED
                    _set_cell(ws, row, 7, float(mom_v), align_h="right",
                              bg_color=bg, font_color=vc, number_format='+$#,##0;-$#,##0')
                    _set_cell(ws, row, 8,
                              f"{'▲' if float(mom_p) >= 0 else '▼'} {abs(float(mom_p)):.1f}%",
                              align_h="center", bg_color=bg, font_color=vc)
                vs_tgt = r.get("vs_target", 0)
                tc = Colors.GREEN if float(vs_tgt) >= 0 else Colors.RED
                _set_cell(ws, row, 9, float(vs_tgt), align_h="right",
                          bg_color=bg, font_color=tc, number_format='+$#,##0;-$#,##0')
                row += 1

        # ── Total Row ─────────────────────────────────────────────────────
        ws.row_dimensions[row].height = 20
        totals = {
            "gross_revenue": df["gross_revenue"].sum() if not df.empty else 0,
            "net_revenue":   df["net_revenue"].sum()   if not df.empty else 0,
            "gross_profit":  df["gross_profit"].sum()  if not df.empty else 0,
        }
        _set_cell(ws, row, 1, "", bg_color=Colors.NAVY)
        _set_cell(ws, row, 2, "FULL YEAR TOTAL", bold=True,
                  bg_color=Colors.NAVY, font_color=Colors.WHITE)
        _set_cell(ws, row, 3, totals["gross_revenue"], bold=True, align_h="right",
                  bg_color=Colors.NAVY, font_color=Colors.WHITE, number_format='$#,##0')
        _set_cell(ws, row, 4, totals["net_revenue"], bold=True, align_h="right",
                  bg_color=Colors.NAVY, font_color=Colors.WHITE, number_format='$#,##0')
        _set_cell(ws, row, 5, totals["gross_profit"], bold=True, align_h="right",
                  bg_color=Colors.NAVY, font_color=Colors.WHITE, number_format='$#,##0')
        for c in range(6, 10):
            _set_cell(ws, row, c, "", bg_color=Colors.NAVY)
        row += 2

        # ── Revenue Chart ──────────────────────────────────────────────────
        if not df.empty:
            chart_row = data_start_row
            n = len(df)

            chart = LineChart()
            chart.title       = "Monthly Revenue Trend — FY 2024"
            chart.style       = 10
            chart.y_axis.title = "Revenue (USD)"
            chart.x_axis.title = "Month"
            chart.width        = 24
            chart.height       = 14

            rev_ref = Reference(ws, min_col=3, min_row=chart_row - 1,
                                max_row=chart_row + n - 1)
            chart.add_data(rev_ref, titles_from_data=True)

            profit_ref = Reference(ws, min_col=5, min_row=chart_row - 1,
                                   max_row=chart_row + n - 1)
            chart.add_data(profit_ref, titles_from_data=True)

            ws.add_chart(chart, f"B{row}")

    # ──────────────────── ORDERS REPORT ──────────────────────────────────────

    def _build_orders_report(self):
        ws = self.wb.create_sheet("Orders Report")
        ws.sheet_view.showGridLines = False

        col_widths = [3, 12, 13, 12, 12, 12, 14, 14, 14, 3]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        row = self._write_header(ws, "Orders Report",
                                 "Monthly Order Volume, Fulfillment & Returns Analysis",
                                 ncols=9)
        row = self._section_label(ws, row, "Monthly Orders Summary", ncols=9)

        headers = ["", "Period", "Total Orders", "Completed", "Cancelled",
                   "Returned", "Fulfillment %", "Cancellation %", "Return %"]
        row = self._col_headers(ws, row, headers, start_col=1)

        df = self.kpis["monthly_orders"]
        if not df.empty:
            for _, r in df.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                period = str(r.get("period", ""))
                try:
                    m = int(period.split("-")[1])
                    display_period = f"{MONTH_NAMES[m-1]} {period[:4]}"
                except Exception:
                    display_period = period

                ff = float(r.get("fulfillment_rate", 0))
                cr = float(r.get("cancellation_rate", 0))
                rr = float(r.get("return_rate", 0))

                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, display_period, bold=True, bg_color=bg)
                _set_cell(ws, row, 3, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 4, int(r.get("completed", 0)),
                          align_h="center", bg_color=bg,
                          font_color=Colors.GREEN)
                _set_cell(ws, row, 5, int(r.get("cancelled", 0)),
                          align_h="center", bg_color=bg,
                          font_color=Colors.RED if r.get("cancelled", 0) > 0 else Colors.DARK_TEXT)
                _set_cell(ws, row, 6, int(r.get("returned", 0)),
                          align_h="center", bg_color=bg,
                          font_color=Colors.AMBER if r.get("returned", 0) > 0 else Colors.DARK_TEXT)
                _set_cell(ws, row, 7, f"{ff:.1f}%", align_h="center", bg_color=bg,
                          font_color=Colors.GREEN if ff >= 80 else Colors.RED, bold=True)
                _set_cell(ws, row, 8, f"{cr:.1f}%", align_h="center", bg_color=bg,
                          font_color=Colors.AMBER if cr >= 5 else Colors.DARK_TEXT)
                _set_cell(ws, row, 9, f"{rr:.1f}%", align_h="center", bg_color=bg,
                          font_color=Colors.RED if rr >= 8 else Colors.DARK_TEXT)
                row += 1

        row += 2
        # ── Regional Breakdown ─────────────────────────────────────────────
        row = self._section_label(ws, row, "Revenue by Shipping Region", ncols=9)
        hdrs = ["", "Region", "Total Orders", "Total Revenue", "Avg Order Value", ""]
        row  = self._col_headers(ws, row, hdrs, start_col=1)

        rdf = self.kpis["orders_by_region"]
        if not rdf.empty:
            for _, r in rdf.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, r.get("shipping_region", ""), bold=True, bg_color=bg)
                _set_cell(ws, row, 3, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 4, r.get("total_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 5, r.get("avg_order_value", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 6, "", bg_color=bg)
                row += 1

    # ──────────────────── CATEGORY REPORT ─────────────────────────────────────

    def _build_category_report(self):
        ws = self.wb.create_sheet("Category Performance")
        ws.sheet_view.showGridLines = False

        col_widths = [3, 20, 13, 12, 16, 14, 14, 13, 3]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        row = self._write_header(ws, "Category Performance",
                                 "Revenue Share, Margin & Return Analysis by Product Category",
                                 ncols=8)
        row = self._section_label(ws, row, "Category Revenue Breakdown", ncols=8)

        headers = ["", "Category", "Orders", "Units Sold",
                   "Gross Revenue", "Gross Profit", "GP Margin %",
                   "Revenue Share %"]
        row = self._col_headers(ws, row, headers, start_col=1)

        df = self.kpis["category_summary"]
        chart_data_start = row

        if not df.empty:
            for _, r in df.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                gpm   = float(r.get("gp_margin_pct", 0))
                share = float(r.get("revenue_share_pct", 0))

                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, r.get("category", ""), bold=True, bg_color=bg)
                _set_cell(ws, row, 3, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 4, int(r.get("units_sold", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 5, r.get("gross_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 6, r.get("gross_profit", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 7, f"{gpm:.1f}%", align_h="center", bg_color=bg,
                          font_color=Colors.GREEN if gpm >= 35 else Colors.AMBER, bold=True)
                _set_cell(ws, row, 8, f"{share:.1f}%", align_h="center", bg_color=bg)
                row += 1

        # Total row
        if not df.empty:
            _set_cell(ws, row, 1, "", bg_color=Colors.NAVY)
            _set_cell(ws, row, 2, "TOTAL", bold=True, bg_color=Colors.NAVY,
                      font_color=Colors.WHITE)
            _set_cell(ws, row, 3, int(df["total_orders"].sum()), align_h="center",
                      bg_color=Colors.NAVY, font_color=Colors.WHITE, bold=True)
            _set_cell(ws, row, 4, int(df["units_sold"].sum()), align_h="center",
                      bg_color=Colors.NAVY, font_color=Colors.WHITE, bold=True)
            _set_cell(ws, row, 5, df["gross_revenue"].sum(), align_h="right",
                      bg_color=Colors.NAVY, font_color=Colors.WHITE, bold=True,
                      number_format='$#,##0')
            _set_cell(ws, row, 6, df["gross_profit"].sum(), align_h="right",
                      bg_color=Colors.NAVY, font_color=Colors.WHITE, bold=True,
                      number_format='$#,##0')
            for c in [7, 8]:
                _set_cell(ws, row, c, "", bg_color=Colors.NAVY)
            row += 2

        # ── Bar Chart: Revenue by Category ─────────────────────────────────
        if not df.empty:
            chart = BarChart()
            chart.type        = "col"
            chart.title       = "Revenue by Category"
            chart.y_axis.title = "Revenue (USD)"
            chart.x_axis.title = "Category"
            chart.width        = 22
            chart.height       = 14
            chart.style        = 10

            n = len(df)
            data_ref = Reference(ws, min_col=5, min_row=chart_data_start - 1,
                                 max_row=chart_data_start + n - 1)
            cats_ref = Reference(ws, min_col=2, min_row=chart_data_start,
                                 max_row=chart_data_start + n - 1)
            chart.add_data(data_ref, titles_from_data=True)
            chart.set_categories(cats_ref)
            ws.add_chart(chart, f"B{row}")

        row += 20
        # ── Return Rate Table ──────────────────────────────────────────────
        row = self._section_label(ws, row, "Return Rate by Category", ncols=8)
        hdrs = ["", "Category", "Total Orders", "Returned Units",
                "Total Refunds", "Return Rate %", "", ""]
        row = self._col_headers(ws, row, hdrs, start_col=1)

        rdf = self.kpis["category_returns"]
        threshold = cfg["kpis"]["return_rate_threshold"] * 100

        if not rdf.empty:
            for _, r in rdf.iterrows():
                ws.row_dimensions[row].height = 16
                bg  = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                rr  = float(r.get("return_rate_pct", 0))
                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, r.get("category", ""), bold=True, bg_color=bg)
                _set_cell(ws, row, 3, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 4, int(r.get("returned_units", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 5, r.get("total_refunds", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 6, f"{rr:.1f}%", align_h="center", bg_color=bg,
                          font_color=Colors.RED if rr > threshold else Colors.GREEN,
                          bold=True)
                for c in [7, 8]:
                    _set_cell(ws, row, c, "", bg_color=bg)
                row += 1

        # ── Top Products ────────────────────────────────────────────────────
        row += 2
        row = self._section_label(ws, row, "Top 10 Products by Revenue", ncols=8)
        hdrs = ["", "Product", "Category", "Units Sold", "Total Revenue",
                "Revenue Share %", "", ""]
        row = self._col_headers(ws, row, hdrs, start_col=1)

        pdf = self.kpis["top_products"]
        if not pdf.empty:
            for _, r in pdf.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, r.get("product_name", ""), bg_color=bg, wrap=True)
                _set_cell(ws, row, 3, r.get("category", ""), bg_color=bg,
                          font_color=Colors.BLUE)
                _set_cell(ws, row, 4, int(r.get("units_sold", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 5, r.get("total_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 6, f"{float(r.get('revenue_share_pct',0)):.2f}%",
                          align_h="center", bg_color=bg, font_color=Colors.BLUE)
                for c in [7, 8]:
                    _set_cell(ws, row, c, "", bg_color=bg)
                row += 1

    # ──────────────────── CUSTOMER INSIGHTS ──────────────────────────────────

    def _build_customer_insights(self):
        ws = self.wb.create_sheet("Customer Insights")
        ws.sheet_view.showGridLines = False

        col_widths = [3, 22, 12, 14, 14, 14, 14, 13, 3]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        row = self._write_header(ws, "Customer Insights",
                                 "Segment Analysis, Lifetime Value & New vs Returning Customers",
                                 ncols=8)

        # ── Segment Summary ────────────────────────────────────────────────
        row = self._section_label(ws, row, "Customer Segment Performance", ncols=8)
        hdrs = ["", "Segment", "Customers", "Total Orders",
                "Total Revenue", "Avg Order Value", "Revenue Share %", ""]
        row = self._col_headers(ws, row, hdrs, start_col=1)

        seg = self.kpis["segment_summary"]
        seg_colors = {"VIP": Colors.AMBER, "B2B": Colors.BLUE, "B2C": Colors.GREEN}

        if not seg.empty:
            for _, r in seg.iterrows():
                ws.row_dimensions[row].height = 18
                bg  = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                seg_name = str(r.get("segment", ""))
                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, seg_name, bold=True, bg_color=bg,
                          font_color=seg_colors.get(seg_name, Colors.DARK_TEXT))
                _set_cell(ws, row, 3, int(r.get("customer_count", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 4, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 5, r.get("total_revenue", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 6, r.get("avg_order_value", 0),
                          align_h="right", bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 7, f"{float(r.get('revenue_share_pct',0)):.1f}%",
                          align_h="center", bg_color=bg, bold=True)
                _set_cell(ws, row, 8, "", bg_color=bg)
                row += 1

        # ── New vs Returning ───────────────────────────────────────────────
        row += 2
        row = self._section_label(ws, row, "New vs Returning Customer Revenue (Monthly)", ncols=8)
        hdrs = ["", "Period", "New Revenue", "Returning Revenue",
                "New Customers", "Returning Customers", "Returning %", ""]
        row = self._col_headers(ws, row, hdrs, start_col=1)

        nvr = self.kpis["new_vs_returning"]
        if not nvr.empty:
            for _, r in nvr.iterrows():
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                period = str(r.get("period", ""))
                try:
                    m = int(period.split("-")[1])
                    dp = f"{MONTH_NAMES[m-1]} {period[:4]}"
                except Exception:
                    dp = period

                new_r = float(r.get("new_revenue", 0))
                ret_r = float(r.get("returning_revenue", 0))
                total = new_r + ret_r
                ret_pct = (ret_r / total * 100) if total > 0 else 0

                _set_cell(ws, row, 1, "", bg_color=bg)
                _set_cell(ws, row, 2, dp, bold=True, bg_color=bg)
                _set_cell(ws, row, 3, new_r, align_h="right", bg_color=bg,
                          number_format='$#,##0')
                _set_cell(ws, row, 4, ret_r, align_h="right", bg_color=bg,
                          number_format='$#,##0', font_color=Colors.BLUE)
                _set_cell(ws, row, 5, int(r.get("new_customers", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 6, int(r.get("returning_customers", 0)),
                          align_h="center", bg_color=bg, font_color=Colors.BLUE)
                _set_cell(ws, row, 7, f"{ret_pct:.1f}%", align_h="center",
                          bg_color=bg,
                          font_color=Colors.GREEN if ret_pct >= 40 else Colors.AMBER)
                _set_cell(ws, row, 8, "", bg_color=bg)
                row += 1

        # ── Top Customers ──────────────────────────────────────────────────
        row += 2
        row = self._section_label(ws, row, "Top 15 Customers by Lifetime Value", ncols=8)
        hdrs = ["", "Customer", "Segment", "Location",
                "Orders", "Lifetime Value", "Avg Order Value", "Last Order"]
        row = self._col_headers(ws, row, hdrs, start_col=1)

        tc = self.kpis["top_customers"]
        if not tc.empty:
            for rank, (_, r) in enumerate(tc.iterrows(), 1):
                ws.row_dimensions[row].height = 16
                bg = Colors.LIGHT_GRAY if row % 2 == 0 else Colors.WHITE
                seg_name = str(r.get("segment", ""))
                _set_cell(ws, row, 1, str(rank), align_h="center", bold=True,
                          bg_color=bg, font_color=Colors.BLUE)
                _set_cell(ws, row, 2, r.get("full_name", ""), bg_color=bg)
                _set_cell(ws, row, 3, seg_name, align_h="center", bg_color=bg,
                          font_color=seg_colors.get(seg_name, Colors.DARK_TEXT),
                          bold=True)
                _set_cell(ws, row, 4, r.get("location", ""), bg_color=bg, font_size=9)
                _set_cell(ws, row, 5, int(r.get("total_orders", 0)),
                          align_h="center", bg_color=bg)
                _set_cell(ws, row, 6, r.get("lifetime_value", 0), align_h="right",
                          bg_color=bg, number_format='$#,##0', bold=True,
                          font_color=Colors.NAVY)
                _set_cell(ws, row, 7, r.get("avg_order_value", 0), align_h="right",
                          bg_color=bg, number_format='$#,##0')
                _set_cell(ws, row, 8, str(r.get("last_order", "")), align_h="center",
                          bg_color=bg, font_size=9)
                row += 1

    # ──────────────────── SAVE ────────────────────────────────────────────────

    def build(self) -> str:
        """Build all report sheets and save the workbook."""
        print("[REPORT] Building Excel report...")
        self._build_executive_summary()
        print("  [OK] Executive Summary")
        self._build_revenue_report()
        print("  [OK] Revenue Report")
        self._build_orders_report()
        print("  [OK] Orders Report")
        self._build_category_report()
        print("  [OK] Category Performance")
        self._build_customer_insights()
        print("  [OK] Customer Insights")

        filename = f"{REPORT_DIR}/{cfg['reporting']['report_prefix']}_{date.today().strftime('%Y%m%d')}.xlsx"
        self.wb.save(filename)
        print(f"\n[OK] Report saved -> {filename}")
        return filename
