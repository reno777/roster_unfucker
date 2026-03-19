"""
General field checks: state abbreviations, positions, known-value columns,
and structural column issues.
"""
import re
from ..issue import Issue, IssueType, Severity

# Full state name → abbreviation map (US states only for now)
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

# Expected values for certain columns (case-insensitive check)
_VALID_STATUS  = {"active", "retired", "prospect", "pearly gates"}
_VALID_TYPE    = {"usmc", "corpsman", "usn", "usa", "usaf", "uscg", "associate"}


def check_state(row_idx: int, col_name: str, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value).strip()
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
    """Strip leading/trailing spaces from position/title fields."""
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value)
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
            description="Status value is not one of the standard options",
            detail=(
                f'"{raw}" is not a recognized status. '
                f"Expected one of: {', '.join(sorted(_VALID_STATUS, key=str.lower))}."
            ),
            member_name=member_name,
        ))

    return issues


def check_active_column(row_idx: int, value, status_value, type_value, member_name: str = "") -> list:
    """
    Column U is labelled 'Active' but contains a mix of status overrides
    and type values.  Flag anything that looks like it belongs in Type instead.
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
            description='The "Active" column contains a member Type value instead of a status',
            detail=(
                f'"{raw}" looks like it belongs in the "Type" column '
                f'(which already shows "{type_value}"). '
                "This column's purpose is unclear — it may be a legacy field."
            ),
            member_name=member_name,
        ))

    return issues
