"""Utah 2025 Form TC-40W Part 1, Utah Withholding Tax Schedule (W-2 and 1099 rows).

Official pinned sources (references/state-local/US-UT/2025/, SHA-256 in data/ut-2025-sources-sha256.json;
files.tax.utah.gov): tc-40w.pdf and tc-40inst.pdf pages 29-30 (TC-40W instructions).

Part 1 has room for four employer or payer blocks. Each row records the payer federal EIN (line 1), the Utah
withholding account number (line 2: 14 characters, first eleven numeric and the last three WTH, no hyphens), the
payer name and address (line 3, not printed by this module), whether the form is a 1099 (line 4), the employee
Social Security number (line 5), Utah wages or income (line 6) and Utah withholding (line 7). The printed example
rounds each row to whole dollars (32,519.85 -> 32,520 and 767.99 -> 768). The total of line 7 enters TC-40 line 33
when the only withholding is income tax withholding, or page 3 Part 5 line 1 for mineral production or pass-through
entity withholding.

Refused: unreviewed input, no rows, more than four rows, unknown row keys, a kind other than W-2 or 1099, a bad
EIN, a Utah withholding account number that is not 11 digits plus WTH, a bad SSN, and negative amounts.
Not built: Part 2 (TC-675R mineral production withholding) and Part 3 (pass-through entity withholding).
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import Box, rows as table_rows
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
_EIN = re.compile(r"\d{2}-?\d{7}\Z")
_UTAH_ID = re.compile(r"\d{11}WTH\Z")
_SSN = re.compile(r"\d{3}-?\d{2}-?\d{4}\Z")
_KEYS = frozenset({"kind", "ein", "utah_id", "ssn", "wages", "withholding", "payer"})
VERIFICATION = "Official pinned 2025 Utah Form TC-40W and TC-40 instructions pages 29-30 (files.tax.utah.gov)."
SOURCES = ("https://files.tax.utah.gov/tax/forms/current/tc-40w.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40inst.pdf")
ENTRY_TABLES = {"rows": table_rows(
    Box("kind", "Payer form: W-2 or 1099", "text", True),
    Box("ein", "Line 1: payer federal EIN", "text", True),
    Box("utah_id", "Line 2: Utah withholding account number (11 digits + WTH)", "text", True),
    Box("payer", "Line 3: payer name and address", "text", False),
    Box("ssn", "Line 5: employee Social Security number", "text", True),
    Box("wages", "Line 6: Utah wages or income", "text", True),
    Box("withholding", "Line 7: Utah withholding", "text", True), limit=4)}
ENTRY_CAPTIONS = {"rows": "Part 1: W-2 and 1099 rows with Utah withholding", "reviewed": "I reviewed these entries"}


def _whole(label, value):
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse("Utah Form TC-40W", label, f"Utah TC-40W {label} must be finite.", "Enter a finite amount.")
        out = value.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    else:
        out = money(value).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    if out < 0:
        raise refuse("Utah Form TC-40W", label, f"Utah TC-40W {label} cannot be negative.", "Enter zero or a positive amount.")
    return ZERO if out == 0 else out


def compute_tc40w(*, rows, reviewed=False):
    """Form TC-40W Part 1 rows and the total of line 7 (whole dollars)."""
    require_state_package("UT")
    if not reviewed:
        raise refuse("Utah Form TC-40W", "n/a", "Utah TC-40W input must be reviewed.", "Review the withholding rows first.")
    if not isinstance(rows, (list, tuple)) or not rows:
        raise refuse("Utah Form TC-40W", "Part 1", "Utah TC-40W Part 1 needs at least one W-2 or 1099 row.",
                     "Enter each payer row from the W-2 or 1099.")
    if len(rows) > 4:
        raise refuse("Utah Form TC-40W", "Part 1", "Utah TC-40W Part 1 holds four payer rows.",
                     "Use additional TC-40W copies for more than four rows.")
    result, total = {}, ZERO
    for index, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) - _KEYS:
            raise refuse("Utah Form TC-40W", "Part 1", "Utah TC-40W has an unknown row field.",
                         "Use kind, ein, utah_id, ssn, wages, withholding and the optional payer.")
        kind = str(row.get("kind") or "").strip().upper()
        if kind not in ("W-2", "1099"):
            raise refuse("Utah Form TC-40W", "line 4", "Utah TC-40W row kind must be W-2 or 1099.", "Type W-2 or 1099.")
        ein = str(row.get("ein") or "").strip()
        if not _EIN.fullmatch(ein):
            raise refuse("Utah Form TC-40W", "line 1", f"Row {index}: the payer EIN must have nine digits.", "Use the EIN from W-2 box b or the 1099.")
        utah_id = str(row.get("utah_id") or "").strip()
        if not _UTAH_ID.fullmatch(utah_id):
            raise refuse("Utah Form TC-40W", "line 2",
                         f"Row {index}: the Utah withholding account number must be 11 digits followed by WTH, without hyphens.",
                         "Use the 14-character number from W-2 box 15 or the 1099.")
        ssn = str(row.get("ssn") or "").strip()
        if not _SSN.fullmatch(ssn):
            raise refuse("Utah Form TC-40W", "line 5", f"Row {index}: the employee Social Security number must have nine digits.",
                         "Use the SSN from W-2 box a or the 1099.")
        wages = _whole("line 6 wages", row.get("wages") or "0")
        withheld = _whole("line 7 withholding", row.get("withholding") or "0")
        result[f"{index}_6"], result[f"{index}_7"] = wages, withheld
        total += withheld
    result["total"] = total
    result["verification"], result["sources"] = VERIFICATION, SOURCES
    return result
