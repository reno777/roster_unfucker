"""
Phone number validation and standardization.
Target format: (XXX) XXX-XXXX
"""
import re
from ..issue import Issue, IssueType, Severity


def _digits_only(s: str) -> str:
    return re.sub(r"\D", "", s)


def _format_10(digits: str) -> str:
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"


def check_phone(row_idx: int, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []  # Missing data handled in analyzer

    raw = str(value).strip()

    # Multiple phones in one cell: "(H)" / "(C)" / "(W)" labels
    if re.search(r"\(H\)|\(C\)|\(W\)", raw, re.IGNORECASE):
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Phone",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="Multiple phone numbers crammed into one cell",
            detail=(
                f'"{raw}" contains (H)ome / (C)ell labels. '
                "Each number should be in its own column or the preferred number kept here."
            ),
            member_name=member_name,
        ))
        return issues  # Can't auto-fix; don't pile on more issues

    digits = _digits_only(raw)

    # Strip leading country code 1
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]

    if len(digits) != 10:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Phone",
            original_value=value,
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.ERROR,
            description=f"Phone number has {len(digits)} digits instead of 10",
            detail=f'"{raw}" — expected 10 digits, got {len(digits)}.',
            member_name=member_name,
        ))
        return issues

    formatted = _format_10(digits)

    if raw != formatted:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="Phone",
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description="Phone number is not in standard format",
            detail=f'"{raw}"  →  "{formatted}"',
            suggestion=formatted,
            member_name=member_name,
        ))

    return issues
