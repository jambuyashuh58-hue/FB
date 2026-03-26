"""
excel_export.py — Format scraped leads into a professional, branded .xlsx file.
"""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

import config


# ─────────────────────────────────────────────
#  STYLE CONSTANTS
# ─────────────────────────────────────────────

DARK_BLUE    = "1A237E"
MID_BLUE     = "283593"
ACCENT_BLUE  = "1565C0"
LIGHT_BLUE   = "E3F2FD"
HEADER_WHITE = "FFFFFF"
ROW_ALT      = "F5F9FF"
ROW_WHITE    = "FFFFFF"
GREEN        = "2E7D32"
ORANGE       = "E65100"
GREY_BORDER  = "CFD8DC"
TEXT_DARK    = "1A1A2E"

thin_border = Border(
    left=Side(style="thin", color=GREY_BORDER),
    right=Side(style="thin", color=GREY_BORDER),
    top=Side(style="thin", color=GREY_BORDER),
    bottom=Side(style="thin", color=GREY_BORDER),
)

def header_font():
    return Font(name="Arial", bold=True, color=HEADER_WHITE, size=11)

def body_font(bold=False):
    return Font(name="Arial", bold=bold, color=TEXT_DARK, size=10)

def center():
    return Alignment(horizontal="center", vertical="center", wrap_text=True)

def left():
    return Alignment(horizontal="left", vertical="center", wrap_text=True)


# ─────────────────────────────────────────────
#  COLUMN DEFINITIONS
# ─────────────────────────────────────────────

COLUMNS = [
    {"key": "niche",       "header": "Niche",        "width": 14},
    {"key": "keyword",     "header": "Keyword",      "width": 14},
    {"key": "title",       "header": "Listing Title","width": 38},
    {"key": "price",       "header": "Price",        "width": 12},
    {"key": "condition",   "header": "Condition",    "width": 12},
    {"key": "location",    "header": "Location",     "width": 18},
    {"key": "posted_at",   "header": "Posted At",    "width": 18},
    {"key": "description", "header": "Description",  "width": 50},
    {"key": "seller",      "header": "Seller Name",  "width": 20},
    {"key": "url",         "header": "Listing URL",  "width": 40},
    {"key": "scraped_at",  "header": "Scraped At",   "width": 18},
]


# ─────────────────────────────────────────────
#  COVER SHEET
# ─────────────────────────────────────────────

def add_cover_sheet(wb: Workbook, leads: list[dict], run_date: str):
    ws = wb.create_sheet("📋 Summary", 0)
    ws.sheet_view.showGridLines = False

    # Title block
    ws.merge_cells("A1:K1")
    ws["A1"] = "FB MARKETPLACE LEADS — DAILY REPORT"
    ws["A1"].font = Font(name="Arial", bold=True, size=18, color=HEADER_WHITE)
    ws["A1"].fill = PatternFill("solid", fgColor=DARK_BLUE)
    ws["A1"].alignment = center()
    ws.row_dimensions[1].height = 42

    ws.merge_cells("A2:K2")
    ws["A2"] = f"Generated: {run_date}  |  Total Leads: {len(leads)}"
    ws["A2"].font = Font(name="Arial", size=11, color=HEADER_WHITE)
    ws["A2"].fill = PatternFill("solid", fgColor=MID_BLUE)
    ws["A2"].alignment = center()
    ws.row_dimensions[2].height = 24

    # Blank row
    ws.row_dimensions[3].height = 16

    # Stats by niche
    niche_counts = {}
    for lead in leads:
        n = lead.get("niche", "Unknown")
        niche_counts[n] = niche_counts.get(n, 0) + 1

    stat_headers = ["Niche", "Lead Count", "% of Total"]
    header_row = 4
    for col_i, h in enumerate(stat_headers, start=1):
        cell = ws.cell(row=header_row, column=col_i, value=h)
        cell.font = header_font()
        cell.fill = PatternFill("solid", fgColor=ACCENT_BLUE)
        cell.alignment = center()
        cell.border = thin_border
        ws.column_dimensions[get_column_letter(col_i)].width = 22

    total = len(leads)
    for r_i, (niche, count) in enumerate(sorted(niche_counts.items()), start=header_row + 1):
        ws.cell(row=r_i, column=1, value=niche).font  = body_font()
        ws.cell(row=r_i, column=2, value=count).font  = body_font(bold=True)
        pct_cell = ws.cell(row=r_i, column=3, value=f"=B{r_i}/B{header_row + len(niche_counts) + 2}")
        pct_cell.number_format = "0.0%"
        for c in range(1, 4):
            cell = ws.cell(row=r_i, column=c)
            cell.alignment = center()
            cell.border = thin_border
            cell.fill = PatternFill("solid", fgColor=ROW_ALT if r_i % 2 == 0 else ROW_WHITE)

    # Total row
    total_row = header_row + len(niche_counts) + 1
    ws.merge_cells(f"A{total_row}:A{total_row}")
    ws.cell(row=total_row, column=1, value="TOTAL").font = body_font(bold=True)
    ws.cell(row=total_row, column=2, value=f"=SUM(B{header_row+1}:B{total_row-1})").font = body_font(bold=True)
    ws.cell(row=total_row, column=3, value="100.0%").font = body_font(bold=True)
    for c in range(1, 4):
        cell = ws.cell(row=total_row, column=c)
        cell.alignment = center()
        cell.border = thin_border
        cell.fill = PatternFill("solid", fgColor=LIGHT_BLUE)

    # Footer note
    note_row = total_row + 2
    ws.merge_cells(f"A{note_row}:K{note_row}")
    ws[f"A{note_row}"] = (
        "ℹ️  See the 'All Leads' sheet for full data. "
        "Filter by Niche or Keyword to find deals in your target category."
    )
    ws[f"A{note_row}"].font = Font(name="Arial", size=9, italic=True, color="607D8B")
    ws[f"A{note_row}"].alignment = left()


# ─────────────────────────────────────────────
#  MAIN LEADS SHEET
# ─────────────────────────────────────────────

def add_leads_sheet(wb: Workbook, leads: list[dict]):
    ws = wb.create_sheet("📦 All Leads")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"

    # ── Header row ──
    for col_i, col_def in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_i, value=col_def["header"])
        cell.font  = header_font()
        cell.fill  = PatternFill("solid", fgColor=DARK_BLUE)
        cell.alignment = center()
        cell.border = thin_border
        ws.column_dimensions[get_column_letter(col_i)].width = col_def["width"]
    ws.row_dimensions[1].height = 28

    # ── Data rows ──
    for r_i, lead in enumerate(leads, start=2):
        fill_color = ROW_ALT if r_i % 2 == 0 else ROW_WHITE
        for col_i, col_def in enumerate(COLUMNS, start=1):
            value = lead.get(col_def["key"], "")
            cell  = ws.cell(row=r_i, column=col_i, value=value)
            cell.font      = body_font()
            cell.alignment = left() if col_def["key"] in ("title", "description", "url") else center()
            cell.border    = thin_border
            cell.fill      = PatternFill("solid", fgColor=fill_color)

            # Colour-code price column
            if col_def["key"] == "price" and value:
                cell.font = Font(name="Arial", bold=True, color=GREEN, size=10)

            # Colour-code URL as clickable hyperlink style
            if col_def["key"] == "url" and value:
                cell.font      = Font(name="Arial", color=ACCENT_BLUE, underline="single", size=9)
                cell.hyperlink = value

        ws.row_dimensions[r_i].height = 60 if leads[r_i - 2].get("description") else 30

    # ── Excel Table (enables sorting/filtering) ──
    if leads:
        last_col = get_column_letter(len(COLUMNS))
        last_row = len(leads) + 1
        tbl = Table(
            displayName="LeadsTable",
            ref=f"A1:{last_col}{last_row}",
        )
        tbl.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        ws.add_table(tbl)


# ─────────────────────────────────────────────
#  PER-NICHE SHEETS
# ─────────────────────────────────────────────

def add_niche_sheets(wb: Workbook, leads: list[dict]):
    """One tab per niche with filtered leads."""
    niche_map: dict[str, list] = {}
    for lead in leads:
        n = lead.get("niche", "Other")
        niche_map.setdefault(n, []).append(lead)

    niche_icons = {"Electronics": "📱", "Furniture": "🛋️", "Cars": "🚗", "default": "📦"}

    for niche, niche_leads in niche_map.items():
        icon = niche_icons.get(niche, niche_icons["default"])
        ws = wb.create_sheet(f"{icon} {niche}")
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = "A2"

        # Header
        for col_i, col_def in enumerate(COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_i, value=col_def["header"])
            cell.font   = header_font()
            cell.fill   = PatternFill("solid", fgColor=ACCENT_BLUE)
            cell.alignment = center()
            cell.border = thin_border
            ws.column_dimensions[get_column_letter(col_i)].width = col_def["width"]
        ws.row_dimensions[1].height = 28

        for r_i, lead in enumerate(niche_leads, start=2):
            fill_color = ROW_ALT if r_i % 2 == 0 else ROW_WHITE
            for col_i, col_def in enumerate(COLUMNS, start=1):
                value = lead.get(col_def["key"], "")
                cell  = ws.cell(row=r_i, column=col_i, value=value)
                cell.font      = body_font()
                cell.alignment = left() if col_def["key"] in ("title", "description", "url") else center()
                cell.border    = thin_border
                cell.fill      = PatternFill("solid", fgColor=fill_color)
                if col_def["key"] == "price" and value:
                    cell.font = Font(name="Arial", bold=True, color=GREEN, size=10)
                if col_def["key"] == "url" and value:
                    cell.font      = Font(name="Arial", color=ACCENT_BLUE, underline="single", size=9)
                    cell.hyperlink = value
            ws.row_dimensions[r_i].height = 50


# ─────────────────────────────────────────────
#  MASTER EXPORT FUNCTION
# ─────────────────────────────────────────────

def export_to_excel(leads: list[dict]) -> Path:
    """Build the .xlsx file and return its path."""
    Path(config.OUTPUT_DIR).mkdir(exist_ok=True)
    run_date = datetime.now().strftime("%Y-%m-%d")
    filename = Path(config.OUTPUT_DIR) / f"fb_leads_{run_date}.xlsx"

    wb = Workbook()
    # Remove default sheet
    del wb[wb.sheetnames[0]]

    add_cover_sheet(wb, leads, datetime.now().strftime("%Y-%m-%d %H:%M"))
    add_leads_sheet(wb, leads)
    add_niche_sheets(wb, leads)

    wb.save(filename)
    print(f"[EXCEL] Saved → {filename}  ({len(leads)} leads, {len(wb.sheetnames)} sheets)")
    return filename
