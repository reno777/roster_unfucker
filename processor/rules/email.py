"""
Email address validation and standardization.
Emails are lowercased and checked for common typos.
"""
import re
from ..issue import Issue, IssueType, Severity


def check_email(row_idx: int, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []  # Missing data handled in analyzer

    raw = str(value).strip()

    # ── Double @ ──────────────────────────────────────────────────────────────
    if "@@" in raw:
        fixed = re.sub(r"@+", "@", raw).lower()
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Member Email",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.WARNING,
            description="Email has a double @@ symbol",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))
        return issues  # Lowercase handled by the fix above

    # ── Missing @ entirely ────────────────────────────────────────────────────
    if "@" not in raw:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Member Email",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.ERROR,
            description="Email address is missing the @ symbol",
            detail=f'"{raw}" does not look like a valid email address.',
            member_name=member_name,
        ))
        return issues

    local, _, domain = raw.partition("@")

    # ── Comma instead of period in domain (e.g. gmail,com) ───────────────────
    if "," in domain and "." not in domain:
        fixed = f"{local}@{domain.replace(',', '.')}".lower()
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Member Email",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.WARNING,
            description="Email domain has a comma where a period should be",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))
        return issues

    # ── Missing domain / TLD ──────────────────────────────────────────────────
    if "." not in domain or domain.startswith(".") or domain.endswith("."):
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Member Email",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.ERROR,
            description="Email domain looks incomplete or malformed",
            detail=f'"{raw}" — the part after @ ({domain!r}) does not look right.',
            member_name=member_name,
        ))
        return issues

    # ── Uppercase letters (emails should be all lowercase) ────────────────────
    if raw != raw.lower():
        fixed = raw.lower()
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Member Email",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Email address has uppercase letters (should be all lowercase)",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))

    return issues
