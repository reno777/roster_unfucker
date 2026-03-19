"""
Analyzer: loads the workbook, runs all validation rules against every row,
and returns the raw data plus a flat list of Issue objects for the GUI and writer.

Flow:
  1. Load .xlsx → headers list + rows list-of-dicts
  2. Structural checks (column headers)
  3. Per-row checks via individual rule modules
  4. Return (headers, rows, issues)
"""
import openpyxl
from datetime import datetime

from .issue import Issue, IssueType, Severity
from .rules.phone   import check_phone
from .rules.email   import check_email
from .rules.names   import check_name, check_name_swap
from .rules.address import check_address, check_city, check_zip
from .rules.general import (
    check_state,
    check_position,
    check_status,
    check_type,
    check_date_joined,
    check_region,
    check_chapter_name,
    check_active_column,
)

# ── Constants ─────────────────────────────────────────────────────────────────

# All four position columns get the same whitespace check
_POSITION_COLS = (
    "Chapter Position",
    "State Position",
    "Region Position",
    "National Position",
)

# Statuses where a deceased member is recorded — skip contact-info warnings
_DECEASED_STATUSES = {"pearly gates"}

# Statuses where missing contact info / join date is worth flagging.
# Prospects are intentionally excluded — they haven't officially joined yet.
_CONTACT_REQUIRED_STATUSES = {"active", "retired", "retired (medical)"}


def _member_label(row: dict) -> str:
    """Build a human-readable display name for an issue: 'First Last (Road)'."""
    first = str(row.get("First Name") or "").strip()
    last  = str(row.get("Last Name")  or "").strip()
    road  = str(row.get("Road Name")  or "").strip()
    name  = f"{first} {last}".strip() or "Unknown"
    if road:
        name += f" ({road})"
    return name


def analyze(filepath: str) -> tuple[list, list, list]:
    """
    Load *filepath* and run all checks.

    Returns
    -------
    headers : list
        Column header strings from row 1 (may contain None for blank headers).
    rows : list[dict]
        One dict per data row, keyed by header string.
    issues : list[Issue]
        All detected issues, in row order.
    """
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active

    # Row 1 is the header; everything else is data
    headers = [cell.value for cell in ws[1]]
    rows    = [
        dict(zip(headers, row))
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True)
    ]

    issues: list[Issue] = []

    # ── 1. Structural checks (column-level, not tied to a specific row) ───────
    for idx, h in enumerate(headers):
        if h is None:
            col_letter = chr(64 + idx + 1) if idx < 26 else f"col {idx+1}"
            issues.append(Issue(
                row_idx=-1,
                col_name=f"Column {idx + 1} (no header)",
                original_value=None,
                issue_type=IssueType.NEEDS_REVIEW,
                severity=Severity.WARNING,
                description="A column exists with no header label",
                detail=(
                    f"Column {col_letter} has no header. "
                    "It appears to be empty and may be safe to delete."
                ),
                member_name="[Whole Spreadsheet]",
            ))

    # ── 2. Per-row checks ─────────────────────────────────────────────────────
    for i, row in enumerate(rows):
        label  = _member_label(row)
        status = str(row.get("Status") or "").strip().lower()

        # Skip rows that appear completely empty
        if not any(v for v in row.values() if v is not None):
            continue

        # ── Contact info ──────────────────────────────────────────────────────
        issues += check_phone(i, row.get("Phone"), label)
        issues += check_email(i, row.get("Member Email"), label)

        # Only flag missing contact info for members who aren't deceased
        if status not in _DECEASED_STATUSES:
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

        # ── Name fields ───────────────────────────────────────────────────────
        for col in ("First Name", "Last Name", "Road Name"):
            issues += check_name(i, col, row.get(col), label)

        # Check for likely first/last swap
        issues += check_name_swap(i, row.get("First Name"), row.get("Last Name"), label)

        # ── Position / title fields ───────────────────────────────────────────
        for col in _POSITION_COLS:
            issues += check_position(i, col, row.get(col), label)

        # ── Address block ─────────────────────────────────────────────────────
        issues += check_address(i, row.get("ADDRESS"), label)
        issues += check_city(i, row.get("CITY"), label)
        issues += check_zip(i, row.get("ZIP"), label)

        # Missing address — skip for deceased members
        if status not in _DECEASED_STATUSES and not row.get("ADDRESS"):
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

        # ── State / region ────────────────────────────────────────────────────
        for col in ("State", "STATE2"):
            issues += check_state(i, col, row.get(col), label)
        issues += check_region(i, row.get("Region"), label)

        # ── Chapter name whitespace ───────────────────────────────────────────
        issues += check_chapter_name(i, row.get("Chapter Name"), label)

        # ── Status column ─────────────────────────────────────────────────────
        if row.get("Status"):
            issues += check_status(i, row.get("Status"), label)

        # ── Type column (branch of service) ──────────────────────────────────
        if row.get("Type"):
            issues += check_type(i, row.get("Type"), label)

        # ── Date Joined ───────────────────────────────────────────────────────
        if row.get("Date Joined"):
            issues += check_date_joined(i, row.get("Date Joined"), label)
        elif status in _CONTACT_REQUIRED_STATUSES:
            # Missing join date for an active/retired member
            issues.append(Issue(
                row_idx=i,
                col_name="Date Joined",
                original_value=None,
                issue_type=IssueType.MISSING_DATA,
                severity=Severity.WARNING,
                description="No join date on file for an Active/Retired member",
                detail="Date Joined is blank.",
                member_name=label,
            ))

        # ── Legacy "Active" column (col U) ────────────────────────────────────
        issues += check_active_column(
            i,
            row.get("Active"),
            row.get("Status"),
            row.get("Type"),
            label,
        )

    return headers, rows, issues
