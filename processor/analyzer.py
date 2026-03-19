"""
Analyzer: loads the workbook, runs all rules against every row,
and returns a flat list of Issue objects plus the raw data for the writer.
"""
import openpyxl
from datetime import datetime

from .issue import Issue, IssueType, Severity
from .rules.phone   import check_phone
from .rules.email   import check_email
from .rules.names   import check_name, check_name_swap
from .rules.address import check_address, check_city, check_zip
from .rules.general import (
    check_state, check_position, check_status, check_active_column,
)


# Columns that contain position/title text
_POSITION_COLS = (
    "Chapter Position",
    "State Position",
    "Region Position",
    "National Position",
)

# Columns that should always have a value for an active member
_REQUIRED_ACTIVE = ("Phone", "Member Email", "Date Joined")


def _member_label(row: dict) -> str:
    first = str(row.get("First Name") or "").strip()
    last  = str(row.get("Last Name")  or "").strip()
    road  = str(row.get("Road Name")  or "").strip()
    name  = f"{first} {last}".strip() or "Unknown"
    if road:
        name += f" ({road})"
    return name


def analyze(filepath: str) -> tuple[list, list, list]:
    """
    Returns:
        headers  — list of column header strings (may contain None)
        rows     — list of dicts {header: value} for every data row
        issues   — flat list of Issue objects
    """
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active

    headers = [cell.value for cell in ws[1]]
    rows = []
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True):
        rows.append(dict(zip(headers, row)))

    issues: list[Issue] = []

    # ── Structural / column-level checks ─────────────────────────────────────
    for idx, h in enumerate(headers):
        if h is None:
            issues.append(Issue(
                row_idx=-1,
                col_name=f"Column {idx + 1} (no header)",
                original_value=None,
                issue_type=IssueType.NEEDS_REVIEW,
                severity=Severity.WARNING,
                description="A column has no header label",
                detail=(
                    f"Column {idx + 1} (letter {chr(64 + idx + 1)}) has no header. "
                    "It appears to be empty — it may be safe to delete."
                ),
                member_name="[All Rows]",
            ))

    # ── Per-row checks ────────────────────────────────────────────────────────
    for i, row in enumerate(rows):
        label = _member_label(row)
        status = str(row.get("Status") or "").strip()

        # Phone
        issues += check_phone(i, row.get("Phone"), label)

        # Email
        issues += check_email(i, row.get("Member Email"), label)

        # Missing email (not flagged by email rules since value is None)
        if not row.get("Member Email"):
            issues.append(Issue(
                row_idx=i,
                col_name="Member Email",
                original_value=None,
                issue_type=IssueType.MISSING_DATA,
                severity=Severity.WARNING,
                description="No email address on file",
                detail="Member Email is blank.",
                member_name=label,
            ))

        # Missing phone
        if not row.get("Phone"):
            issues.append(Issue(
                row_idx=i,
                col_name="Phone",
                original_value=None,
                issue_type=IssueType.MISSING_DATA,
                severity=Severity.WARNING,
                description="No phone number on file",
                detail="Phone is blank.",
                member_name=label,
            ))

        # Names
        for col in ("First Name", "Last Name", "Road Name"):
            issues += check_name(i, col, row.get(col), label)

        # First / Last name swap
        issues += check_name_swap(i, row.get("First Name"), row.get("Last Name"), label)

        # Positions
        for col in _POSITION_COLS:
            issues += check_position(i, col, row.get(col), label)

        # Address
        issues += check_address(i, row.get("ADDRESS"), label)
        issues += check_city(i, row.get("CITY"), label)
        issues += check_zip(i, row.get("ZIP"), label)

        # Missing address block — only warn for non-Pearly-Gates members
        if status.lower() != "pearly gates":
            addr = row.get("ADDRESS")
            if not addr:
                issues.append(Issue(
                    row_idx=i,
                    col_name="ADDRESS",
                    original_value=None,
                    issue_type=IssueType.MISSING_DATA,
                    severity=Severity.INFO,
                    description="No mailing address on file",
                    detail="ADDRESS, CITY, STATE2, and ZIP are all blank.",
                    member_name=label,
                ))

        # State columns
        for col in ("State", "STATE2"):
            issues += check_state(i, col, row.get(col), label)

        # Status column
        if row.get("Status"):
            issues += check_status(i, row.get("Status"), label)

        # Date Joined — flag if missing for active/retired members
        if status.lower() in ("active", "retired") and not row.get("Date Joined"):
            issues.append(Issue(
                row_idx=i,
                col_name="Date Joined",
                original_value=None,
                issue_type=IssueType.MISSING_DATA,
                severity=Severity.WARNING,
                description="No join date on file for an Active or Retired member",
                detail="Date Joined is blank.",
                member_name=label,
            ))

        # "Active" column (col U) — legacy / misused column
        issues += check_active_column(
            i,
            row.get("Active"),
            row.get("Status"),
            row.get("Type"),
            label,
        )

    return headers, rows, issues
