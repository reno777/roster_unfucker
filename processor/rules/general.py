"""
General field checks: state abbreviations, position whitespace, status/type
validation, date validity, and structural column issues.
"""
import re
from datetime import date, datetime
from ..issue import Issue, IssueType, Severity

# ── State name → 2-letter abbreviation ───────────────────────────────────────
_STATE_ABBREV = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT",
    "delaware": "DE", "florida": "FL", "georgia": "GA", "hawaii": "HI",
    "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA",
    "kansas": "KS", "kentucky": "KY", "louisiana": "LA", "maine": "ME",
    "maryland": "MD", "massachusetts": "MA", "michigan": "MI",
    "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
    "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM",
    "new york": "NY", "north carolina": "NC", "north dakota": "ND",
    "ohio": "OH", "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA",
    "rhode island": "RI", "south carolina": "SC", "south dakota": "SD",
    "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT",
    "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
}

# ── Known-good values for controlled columns ──────────────────────────────────
# Status: all recognized values (case-insensitive)
_VALID_STATUS = {
    "active",
    "retired",
    "retired (medical)",   # common variant — not a false positive
    "prospect",
    "pearly gates",        # deceased member
}

# Member type / branch of service
_VALID_TYPE = {
    "usmc",       # United States Marine Corps
    "corpsman",   # Navy Corpsman attached to Marines
    "usn",        # United States Navy
    "usa",        # United States Army
    "usaf",       # United States Air Force
    "uscg",       # United States Coast Guard
    "associate",  # Non-veteran associate member
}

# Earliest plausible join date (LMCI was founded in 1985)
_MIN_JOIN_YEAR = 1985
# Warn if join date is after today
_TODAY = date.today()


def check_state(row_idx: int, col_name: str, value, member_name: str = "") -> list:
    """Flag fully-spelled state names and suggest the 2-letter abbreviation."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw    = str(value).strip()
    abbrev = _STATE_ABBREV.get(raw.lower())

    if abbrev:
        issues.append(Issue(
            row_idx=row_idx,
            col_name=col_name,
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description=f"{col_name} is spelled out — should be the 2-letter abbreviation",
            detail=f'"{raw}"  →  "{abbrev}"',
            suggestion=abbrev,
            member_name=member_name,
        ))

    return issues


def check_position(row_idx: int, col_name: str, value, member_name: str = "") -> list:
    """Strip leading/trailing whitespace from position/title fields."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw     = str(value)
    stripped = raw.strip()

    if raw != stripped:
        issues.append(Issue(
            row_idx=row_idx,
            col_name=col_name,
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description=f"{col_name} has extra spaces at the start or end",
            detail=f'"{raw}"  →  "{stripped}"',
            suggestion=stripped,
            member_name=member_name,
        ))

    return issues


def check_status(row_idx: int, value, member_name: str = "") -> list:
    """Ensure Status is one of the recognized values."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value).strip()

    if raw.lower() not in _VALID_STATUS:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Status",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="Status value is not one of the recognized options",
            detail=(
                f'"{raw}" is not a recognized status. '
                f"Expected one of: {', '.join(sorted(_VALID_STATUS, key=str.lower))}."
            ),
            member_name=member_name,
        ))

    return issues


def check_type(row_idx: int, value, member_name: str = "") -> list:
    """Ensure Type (branch of service) is one of the recognized values."""
    issues = []

    if value is None or str(value).strip() == "":
        # Missing type is flagged in analyzer; skip here
        return []

    raw = str(value).strip()

    if raw.lower() not in _VALID_TYPE:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Type",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="Member Type (branch of service) is not a recognized value",
            detail=(
                f'"{raw}" is not a recognized type. '
                f"Expected one of: {', '.join(v.upper() for v in sorted(_VALID_TYPE))}."
            ),
            member_name=member_name,
        ))

    return issues


def check_date_joined(row_idx: int, value, member_name: str = "") -> list:
    """Flag join dates that are in the future, implausibly old, or contain extra text."""
    issues = []

    if value is None:
        return []  # Missing dates handled separately in analyzer

    # openpyxl returns datetime objects for properly-formatted date cells.
    # If it returns a string, the cell likely has extra text mixed in with the date.
    if isinstance(value, str):
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Date Joined",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.ERROR,
            description="Date Joined cell contains text, not a plain date",
            detail=(
                f'"{value}" — this cell has extra information beyond a date. '
                "It should contain only the join date (e.g. 04/26/2025)."
            ),
            member_name=member_name,
        ))
        return issues

    if isinstance(value, datetime):
        d = value.date()
    elif isinstance(value, date):
        d = value
    else:
        return []  # Unrecognized type — skip

    if d > _TODAY:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Date Joined",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.ERROR,
            description="Date Joined is in the future",
            detail=f'{d.strftime("%m/%d/%Y")} is after today ({_TODAY.strftime("%m/%d/%Y")}).',
            member_name=member_name,
        ))
    elif d.year < _MIN_JOIN_YEAR:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Date Joined",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description=f"Date Joined is before {_MIN_JOIN_YEAR} — may be incorrect",
            detail=f'{d.strftime("%m/%d/%Y")} — the organization was founded in {_MIN_JOIN_YEAR}.',
            member_name=member_name,
        ))

    return issues


def check_region(row_idx: int, value, member_name: str = "") -> list:
    """Strip whitespace from Region field; normalize common spelling variants."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw     = str(value)
    stripped = raw.strip()

    # ── Leading/trailing whitespace ───────────────────────────────────────────
    if raw != stripped:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Region",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Region has extra spaces at the start or end",
            detail=f'"{raw}"  →  "{stripped}"',
            suggestion=stripped,
            member_name=member_name,
        ))

    return issues


def check_chapter_name(row_idx: int, value, member_name: str = "") -> list:
    """Strip whitespace from Chapter Name field."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw     = str(value)
    stripped = raw.strip()

    if raw != stripped:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Chapter Name",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Chapter Name has extra spaces at the start or end",
            detail=f'"{raw}"  →  "{stripped}"',
            suggestion=stripped,
            member_name=member_name,
        ))

    return issues


def check_active_column(row_idx: int, value, status_value, type_value, member_name: str = "") -> list:
    """
    Column U is labelled 'Active' but is used inconsistently — sometimes as
    an extra status field, sometimes with Type values (USMC, CORPSMAN, etc.).
    Flag entries where the value looks like it belongs in the Type column.
    """
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value).strip()

    if raw.upper() in {v.upper() for v in _VALID_TYPE}:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Active (col U)",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description='"Active" column contains a member Type value — likely a data-entry error',
            detail=(
                f'"{raw}" looks like it belongs in the "Type" column '
                f'(which already shows "{type_value}"). '
                "This column's purpose is unclear — it may be a legacy field."
            ),
            member_name=member_name,
        ))

    return issues
