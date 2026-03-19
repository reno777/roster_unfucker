"""
Address field validation and standardization.
"""
import re
from ..issue import Issue, IssueType, Severity


def check_address(row_idx: int, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value)
    stripped = raw.strip()

    # ── Leading / trailing whitespace ─────────────────────────────────────────
    if raw != stripped:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="ADDRESS",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Address has extra spaces at the start or end",
            detail=f'"{raw}"  →  "{stripped}"',
            suggestion=stripped,
            member_name=member_name,
        ))
        raw = stripped

    # ── Missing space between house number and street name ────────────────────
    # Matches e.g. "3581Lazy Forest Trail" or "8168Cinder Hill Rd"
    no_space = re.match(r"^(\d+)([A-Za-z].*)$", raw)
    if no_space:
        fixed = f"{no_space.group(1)} {no_space.group(2)}"
        issues.append(Issue(
            row_idx=row_idx,
            col_name="ADDRESS",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Address is missing a space between the house number and street name",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))
        return issues  # Don't also flag "no house number" for same address

    # ── No house number (address doesn't start with a digit) ─────────────────
    if raw and not raw[0].isdigit():
        issues.append(Issue(
            row_idx=row_idx,
            col_name="ADDRESS",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="Address appears to be missing a house number",
            detail=f'"{raw}" — this looks like just a street name with no house number.',
            member_name=member_name,
        ))

    return issues


def check_city(row_idx: int, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value)
    stripped = raw.strip()

    if raw != stripped:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="CITY",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="City has extra spaces at the start or end",
            detail=f'"{raw}"  →  "{stripped}"',
            suggestion=stripped,
            member_name=member_name,
        ))

    return issues


def check_zip(row_idx: int, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value).strip()
    digits = re.sub(r"\D", "", raw)

    # ZIP+4 (e.g. 48074-1234) is fine; 5-digit is standard
    if len(digits) not in (5, 9):
        issues.append(Issue(
            row_idx=row_idx,
            col_name="ZIP",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description=f"ZIP code has {len(digits)} digits instead of 5",
            detail=f'"{raw}" — a US ZIP code should be 5 digits (or 9 for ZIP+4).',
            member_name=member_name,
        ))

    return issues
