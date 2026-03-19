"""
Name field validation: First Name, Last Name, Road Name.
Checks for whitespace, casing, and likely first/last swap.
"""
import re
from ..issue import Issue, IssueType, Severity

# Names that are overwhelmingly used as first names.
# If one of these shows up in the Last Name column, it may be swapped.
_COMMON_FIRST_NAMES = {
    "aaron", "adam", "alex", "andrew", "anthony", "austin",
    "benjamin", "brandon", "brian", "bruce", "bryan",
    "carlos", "charles", "christopher", "daniel", "david", "dennis",
    "donald", "douglas", "dylan", "edward", "eric", "ethan",
    "felipe", "frank", "gary", "george", "gregory",
    "harold", "henry", "jacob", "james", "jason", "jeffrey",
    "jerry", "john", "jonathan", "joseph", "joshua", "justin",
    "kenneth", "kevin", "kyle", "larry", "logan",
    "mark", "matt", "matthew", "michael", "nathan", "nicholas",
    "noah", "patrick", "paul", "peter", "philip",
    "raymond", "richard", "robert", "ronald", "ryan",
    "samuel", "scott", "sean", "stanley", "stephen", "steven",
    "thomas", "timothy", "tyler", "victor", "walter",
    "william", "zachary",
    # Common female first names
    "amanda", "amy", "ashley", "barbara", "betty",
    "carol", "carolyn", "catherine", "deborah", "donna",
    "dorothy", "elizabeth", "emily", "helen", "jennifer",
    "jessica", "karen", "kathleen", "linda", "lisa",
    "margaret", "mary", "melissa", "michelle", "nancy",
    "patricia", "ruth", "sandra", "sarah", "sharon",
    "stephanie", "susan",
}

_SUFFIX_RE = re.compile(r"\b(jr|sr|ii|iii|iv)\b", re.IGNORECASE)


def _title(s: str) -> str:
    """Title-case a name, preserving suffixes like Jr, Sr, II, III."""
    words = s.split()
    result = []
    for w in words:
        if w.upper() in ("II", "III", "IV", "JR", "SR"):
            result.append(w.upper() if w.upper() in ("II", "III", "IV") else w.capitalize())
        else:
            result.append(w.capitalize())
    return " ".join(result)


def check_name(row_idx: int, col_name: str, value, member_name: str = "") -> list:
    issues = []

    if value is None or str(value).strip() == "":
        return []

    raw = str(value)
    stripped = raw.strip()

    # ── Leading / trailing whitespace ─────────────────────────────────────────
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
        raw = stripped  # work with stripped value for further checks

    # ── All caps (e.g. "CHATTER") ─────────────────────────────────────────────
    if raw == raw.upper() and raw.isalpha():
        fixed = _title(raw)
        issues.append(Issue(
            row_idx=row_idx,
            col_name=col_name,
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description=f"{col_name} is in all capitals",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))
        return issues

    # ── Lowercase first letter (e.g. "bill") ─────────────────────────────────
    if raw and raw[0].islower():
        fixed = _title(raw)
        issues.append(Issue(
            row_idx=row_idx,
            col_name=col_name,
            original_value=value,
            issue_type=IssueType.AUTO_FIX,
            severity=Severity.INFO,
            description=f"{col_name} starts with a lowercase letter",
            detail=f'"{raw}"  →  "{fixed}"',
            suggestion=fixed,
            member_name=member_name,
        ))

    return issues


def check_name_swap(row_idx: int, first_name, last_name, member_name: str = "") -> list:
    """Flag likely first/last name swap."""
    issues = []

    if not first_name or not last_name:
        return []

    first = str(first_name).strip()
    last  = str(last_name).strip()

    # "Jr" / "Sr" in the First Name field is a strong signal of a swap
    if _SUFFIX_RE.search(first) and not _SUFFIX_RE.search(last):
        issues.append(Issue(
            row_idx=row_idx,
            col_name="First Name / Last Name",
            original_value=f'First="{first}", Last="{last}"',
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="First Name contains a suffix (Jr/Sr) — first and last name may be swapped",
            detail=(
                f'First Name is "{first}" and Last Name is "{last}". '
                "Suffixes like Jr and Sr typically belong with the last name."
            ),
            member_name=member_name,
        ))
        return issues

    # Last name matches a very common first name
    if last.lower() in _COMMON_FIRST_NAMES and first.lower() not in _COMMON_FIRST_NAMES:
        issues.append(Issue(
            row_idx=row_idx,
            col_name="First Name / Last Name",
            original_value=f'First="{first}", Last="{last}"',
            issue_type=IssueType.NEEDS_REVIEW,
            severity=Severity.WARNING,
            description="First and Last name may be entered in the wrong columns",
            detail=(
                f'Last Name is "{last}" which is typically a first name, '
                f'and First Name is "{first}". Please verify which is which.'
            ),
            member_name=member_name,
        ))

    return issues
