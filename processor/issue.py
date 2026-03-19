from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class IssueType(Enum):
    AUTO_FIX     = "auto_fix"      # Script can fix it — user prompted to accept/reject
    NEEDS_REVIEW = "needs_review"  # Needs human attention, cannot auto-fix
    MISSING_DATA = "missing_data"  # Field is blank / absent


class Severity(Enum):
    INFO    = "info"     # Cosmetic / formatting only
    WARNING = "warning"  # Possible data error
    ERROR   = "error"    # Definitely wrong or critical data missing


@dataclass
class Issue:
    row_idx:        int           # 0-indexed data row (row 0 = first member)
    col_name:       str           # Column header name (e.g. "Phone")
    original_value: Any           # Raw value from the spreadsheet
    issue_type:     IssueType
    severity:       Severity
    description:    str           # Plain English summary: "Phone is not formatted"
    detail:         str           # Specific info: '"8109564154" → "(810) 956-4154"'
    suggestion:     Optional[Any] = None  # Corrected value (AUTO_FIX only)
    accepted:       Optional[bool] = None # None=undecided, True=accepted, False=rejected
    member_name:    str = ""      # Display label, e.g. "Charles Viers (Big Mac)"
