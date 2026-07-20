# ============================================================
# utils/excel_handler.py
# ------------------------------------------------------------
# Everything related to reading from / writing to the Excel
# leads file lives here.  The rest of the code never touches
# openpyxl or pandas directly — it just calls these functions.
# ============================================================

import os
from datetime import datetime

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from config.settings import OUTPUT_FILE
from utils.logger import get_logger

log = get_logger()

# Exact column order in the spreadsheet
COLUMNS = [
    "Profile Name",
    "Profile Heading",
    "Type of connection",
    "Number of Followers",
    "Number of Connections",
    "Date of connection req",   # col 6  — left EMPTY intentionally
    "Date of Last Contact",     # col 7  — left EMPTY intentionally
    "Status",                   # col 8  — left EMPTY intentionally
    "Next Follow up date",      # col 9  — left EMPTY intentionally
    "Remarks",                  # col 10 — left EMPTY intentionally
    "Profile Link",
]

# Columns the script must NEVER write data into (1-based indices)
MANUAL_COLUMNS = {6, 7, 8, 9, 10}   # Date of connection req … Remarks


# ── Internal helpers ─────────────────────────────────────────

def _style_header_row(ws) -> None:
    """Apply professional header styling to row 1."""
    header_fill   = PatternFill("solid", start_color="1F4E79")   # dark blue
    header_font   = Font(bold=True, color="FFFFFF", name="Arial", size=11)
    center_align  = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border   = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"),  bottom=Side(style="thin"),
    )

    for cell in ws[1]:
        cell.fill      = header_fill
        cell.font      = header_font
        cell.alignment = center_align
        cell.border    = thin_border

    ws.row_dimensions[1].height = 30


def _set_column_widths(ws) -> None:
    """Set sensible column widths so data is readable without manual resizing."""
    widths = {
        "A": 28,   # Profile Name
        "B": 45,   # Profile Heading
        "C": 22,   # Type of connection
        "D": 20,   # Number of Followers
        "E": 22,   # Number of Connections
        "F": 22,   # Date of connection req
        "G": 20,   # Date of Last Contact
        "H": 18,   # Status
        "I": 20,   # Next Follow up date
        "J": 30,   # Remarks
        "K": 55,   # Profile Link
    }
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width


def _create_new_workbook() -> None:
    """Create a fresh Excel file with headers and formatting."""
    os.makedirs(os.path.dirname(os.path.abspath(OUTPUT_FILE)), exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "LinkedIn Leads"

    ws.append(COLUMNS)
    _style_header_row(ws)
    _set_column_widths(ws)

    # Freeze the header row so it stays visible while scrolling
    ws.freeze_panes = "A2"

    wb.save(OUTPUT_FILE)
    log.info(f"Created new leads file → {OUTPUT_FILE}")


# ── Public API ───────────────────────────────────────────────

def get_existing_urls() -> set:
    """
    Return the set of profile URLs already stored in the Excel file.
    Used for duplicate detection — we never add the same profile twice.
    """
    if not os.path.exists(OUTPUT_FILE):
        _create_new_workbook()
        return set()

    try:
        df = pd.read_excel(OUTPUT_FILE, usecols=["Profile Link"], dtype=str)
        urls = set(df["Profile Link"].dropna().str.strip().tolist())
        log.debug(f"Loaded {len(urls)} existing URLs from Excel.")
        return urls
    except Exception as exc:
        log.warning(f"Could not read existing URLs: {exc}")
        return set()


def _get_last_data_row(ws) -> int:
    """
    Find the last row that actually contains data, ignoring trailing blank rows.
    This fixes the bug where deleted rows leave empty rows in the file and new
    data gets appended after them instead of right after the last real entry.
    """
    last_row = 1  # start at 1 (header row)
    for row in range(ws.max_row, 1, -1):  # scan backwards from bottom
        # Check if ANY cell in this row has a value
        if any(ws.cell(row=row, column=col).value for col in range(1, len(COLUMNS) + 1)):
            last_row = row
            break
    return last_row


def clean_blank_rows(output_file: str = OUTPUT_FILE) -> int:
    """
    Remove all blank rows from the Excel file so there are no gaps.
    Call this once manually if the file already has blank rows.
    Returns the number of blank rows removed.
    """
    if not os.path.exists(output_file):
        log.warning("No file to clean.")
        return 0

    wb = load_workbook(output_file)
    ws = wb.active

    blank_rows = []
    for row in range(2, ws.max_row + 1):  # skip header row 1
        if not any(ws.cell(row=row, column=col).value for col in range(1, len(COLUMNS) + 1)):
            blank_rows.append(row)

    # Delete in reverse order so row indices stay valid
    for row in reversed(blank_rows):
        ws.delete_rows(row)

    wb.save(output_file)
    log.info(f"Cleaned {len(blank_rows)} blank row(s) from {output_file}")
    return len(blank_rows)


def save_leads(leads: list[dict]) -> int:
    """
    Append a list of lead dicts to the Excel file.

    Each dict must have keys matching COLUMNS (missing keys → empty cell).
    Columns in MANUAL_COLUMNS are always written as empty strings.

    Returns the number of rows actually written.
    """
    if not leads:
        log.info("No new leads to save.")
        return 0

    if not os.path.exists(OUTPUT_FILE):
        _create_new_workbook()

    wb = load_workbook(OUTPUT_FILE)
    ws = wb.active

    # Find the real last row with data — ignores blank rows left by deletions
    next_row = _get_last_data_row(ws) + 1

    rows_written = 0
    data_font      = Font(name="Arial", size=10)
    data_alignment = Alignment(vertical="center", wrap_text=False)
    link_font      = Font(name="Arial", size=10, color="0563C1", underline="single")

    for lead in leads:
        row_data = []
        for col_index, col_name in enumerate(COLUMNS, start=1):
            if col_index in MANUAL_COLUMNS:
                row_data.append("")          # intentionally blank
            else:
                row_data.append(lead.get(col_name, ""))

        # Write to the correct next row instead of using ws.append()
        # ws.append() uses max_row which includes blank rows — this is the root cause bug
        for col_index, value in enumerate(row_data, start=1):
            ws.cell(row=next_row, column=col_index).value = value

        # Style every cell in the new row
        for col_index in range(1, len(COLUMNS) + 1):
            cell = ws.cell(row=next_row, column=col_index)
            cell.font      = link_font if col_index == 11 else data_font
            cell.alignment = data_alignment

        next_row += 1
        rows_written += 1

    wb.save(OUTPUT_FILE)
    log.info(f"Saved {rows_written} new lead(s) → {OUTPUT_FILE}")
    return rows_written
