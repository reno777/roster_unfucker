"""
Writer: generates a new .xlsx file with accepted fixes applied and
issues colour-coded with in-cell comments explaining each flag.
"""
import os
import shutil
from datetime import datetime

import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

from .issue import Issue, IssueType, Severity

# ── Colour palette ────────────────────────────────────────────────────────────
FILL_FIXED    = PatternFill("solid", fgColor="C6EFCE")  # light green  — auto-fixed
FILL_REJECTED = PatternFill("solid", fgColor="FFEB9C")  # light yellow — rejected fix
FILL_REVIEW   = PatternFill("solid", fgColor="FFCC99")  # light orange — needs review
FILL_MISSING  = PatternFill("solid", fgColor="FFC7CE")  # light red    — missing data
FILL_HEADER   = PatternFill("solid", fgColor="1F497D")  # dark blue    — header row

FONT_HEADER   = Font(color="FFFFFF", bold=True)


def _comment(text: str) -> Comment:
    c = Comment(text, "Roster Tool")
    c.width  = 300
    c.height = 80
    return c


def _col_index(headers: list, col_name: str) -> int | None:
    """Return 1-based column index for a header name, or None."""
    for i, h in enumerate(headers):
        if h == col_name:
            return i + 1
    return None


def write_output(
    source_path: str,
    headers:     list,
    rows:        list,
    issues:      list[Issue],
) -> str:
    """
    Build the output filepath, copy the original, apply fixes & highlights,
    add a Legend sheet, and return the output path.
    """
    base, ext = os.path.splitext(source_path)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path  = f"{base}_UPDATED_{timestamp}{ext}"

    # Start from a clean copy of the original
    shutil.copy2(source_path, out_path)

    wb = openpyxl.load_workbook(out_path)
    ws = wb.active

    # ── Style the header row ──────────────────────────────────────────────────
    for cell in ws[1]:
        cell.fill = FILL_HEADER
        cell.font = FONT_HEADER

    # ── Build a lookup: (row_idx, col_name) → Issue ───────────────────────────
    # Multiple issues can exist for the same cell; collect them all
    cell_issues: dict[tuple, list[Issue]] = {}
    for iss in issues:
        key = (iss.row_idx, iss.col_name)
        cell_issues.setdefault(key, []).append(iss)

    # Row-level issues (like name swap) span two columns; we attach to col "First Name"
    # The col_name "First Name / Last Name" is handled specially below.

    # ── Apply accepted AUTO_FIX changes to the rows data ─────────────────────
    for iss in issues:
        if iss.issue_type == IssueType.AUTO_FIX and iss.accepted is True:
            if 0 <= iss.row_idx < len(rows):
                if isinstance(iss.suggestion, dict):
                    # Multi-cell fix (e.g. name swap touches First Name + Last Name)
                    for col, val in iss.suggestion.items():
                        rows[iss.row_idx][col] = val
                else:
                    rows[iss.row_idx][iss.col_name] = iss.suggestion

    # ── Write all data cells ──────────────────────────────────────────────────
    for r_idx, row in enumerate(rows):
        xlsx_row = r_idx + 2  # +1 for header, +1 for 1-based

        for col_name, value in row.items():
            c_idx = _col_index(headers, col_name)
            if c_idx is None:
                continue

            cell = ws.cell(row=xlsx_row, column=c_idx)

            # Format dates nicely
            if isinstance(value, datetime):
                cell.value = value.strftime("%m/%d/%Y")
            else:
                cell.value = value

    # ── Apply highlights and comments ─────────────────────────────────────────
    for (r_idx, col_name), iss_list in cell_issues.items():
        if r_idx < 0:
            continue  # Structural issues — handled in legend

        xlsx_row = r_idx + 2

        # For "First Name / Last Name" swap issues, highlight First Name cell
        actual_col = col_name
        if col_name == "First Name / Last Name":
            actual_col = "First Name"

        c_idx = _col_index(headers, actual_col)
        if c_idx is None:
            continue

        cell = ws.cell(row=xlsx_row, column=c_idx)

        # Pick the worst fill colour across all issues for this cell
        fill   = None
        notes  = []

        for iss in iss_list:
            notes.append(f"• {iss.description}\n  {iss.detail}")

            if iss.issue_type == IssueType.AUTO_FIX:
                if iss.accepted is True:
                    fill = fill or FILL_FIXED
                else:
                    fill = FILL_REJECTED  # rejected overrides fixed
            elif iss.issue_type == IssueType.NEEDS_REVIEW:
                fill = FILL_REVIEW
            elif iss.issue_type == IssueType.MISSING_DATA:
                fill = fill or FILL_MISSING

        if fill:
            cell.fill = fill
        if notes:
            cell.comment = _comment("\n\n".join(notes))

    # ── Legend sheet ──────────────────────────────────────────────────────────
    if "Legend" in wb.sheetnames:
        del wb["Legend"]

    lg = wb.create_sheet("Legend")
    lg.sheet_properties.tabColor = "1F497D"

    legend_rows = [
        ("Colour",          "Meaning",                                   "Action needed?"),
        ("Green cell",      "Formatting was corrected automatically",     "No — already fixed"),
        ("Yellow cell",     "A fix was suggested but you said NO",        "Yes — review the comment"),
        ("Orange cell",     "Something looks wrong that we can't fix",    "Yes — review the comment"),
        ("Red / Pink cell", "Data is missing entirely",                   "Yes — fill it in"),
    ]

    fills = [FILL_HEADER, FILL_FIXED, FILL_REJECTED, FILL_REVIEW, FILL_MISSING]

    for row_num, (colour, meaning, action) in enumerate(legend_rows, start=1):
        lg.cell(row=row_num, column=1, value=colour).fill = fills[row_num - 1]
        lg.cell(row=row_num, column=2, value=meaning)
        lg.cell(row=row_num, column=3, value=action)
        if row_num == 1:
            for c in range(1, 4):
                lg.cell(row=1, column=c).font = FONT_HEADER

    lg.column_dimensions["A"].width = 18
    lg.column_dimensions["B"].width = 48
    lg.column_dimensions["C"].width = 28

    # ── Add structural issues as notes in Legend ──────────────────────────────
    structural = [i for i in issues if i.row_idx < 0]
    if structural:
        lg.cell(row=7, column=1, value="Structural Issues").font = Font(bold=True)
        for offset, iss in enumerate(structural, start=8):
            lg.cell(row=offset, column=1, value=iss.col_name)
            lg.cell(row=offset, column=2, value=iss.description)
            lg.cell(row=offset, column=3, value=iss.detail)

    wb.save(out_path)
    return out_path
