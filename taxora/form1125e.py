"""Form 1125-E (Rev. October 2016), Compensation of Officers, for Form 1120 page 1 line 12.

Sources: f1125e.pdf (Rev. 10-2016, sha256 7d3295ba7039b4b0e84786f75f481dd1ca98df10c0695fade6fdaacc6817e729)
and its instructions (Rev. 10-2018, sha256 8a0d1031aaa6229e8528657a9fcef3b4f8dc03d84f9c4a7abd6d82b344d45854),
both the current revisions on IRS.gov for 2025 returns.
  - Line 1: columns (a)-(f) for every officer; column (f) is the officer's total deductible pay.
  - Line 2: total of column (f). Line 3: officer pay claimed on Form 1125-A or elsewhere.
  - Line 4: line 2 less line 3, entered on Form 1120 page 1 line 12.
  - Who must file: total receipts (Form 1120 line 1a plus lines 4-10) of $500,000 or more and a
    deduction for officer pay. Below that, line 12 is entered without the form.
The section 162(m) $1 million limit, golden parachute (280G) and TARP limits are the caller's to
apply before column (f) ("total deductible compensation"); they are not figured here.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
FILING_THRESHOLD = Decimal("500000.00")
OFFICER_KEYS = {"name", "ssn", "percent_time", "percent_common", "percent_preferred", "compensation"}


class Form1125EError(DiagnosticError):
    default_form = 'Form 1125-E'
    default_fix = 'Correct the officer percentage or input named in the message, then recalculate.'
    pass


def _percent(value, label):
    try:
        p = Decimal(str(value))
    except Exception:
        raise Form1125EError(f"{label} must be a percentage.") from None
    if type(value) not in (str, int) or not p.is_finite() or not ZERO <= p <= 100:
        raise Form1125EError(f"{label} must be a percentage from 0 to 100.")
    return p


def compute(raw) -> dict:
    if type(raw) is not dict or set(raw) != {"officers", "claimed_elsewhere"}:
        raise Form1125EError("form_1125e needs officers and claimed_elsewhere.")
    officers = raw["officers"]
    if type(officers) is not list or not officers:
        raise Form1125EError("Form 1125-E line 1 needs at least one officer.")
    rows, total = [], ZERO
    for i, row in enumerate(officers, 1):
        if type(row) is not dict or set(row) != OFFICER_KEYS:
            raise Form1125EError(f"Officer {i} needs {', '.join(sorted(OFFICER_KEYS))}.")
        if type(row["name"]) is not str or not row["name"].strip():
            raise Form1125EError(f"Officer {i} needs a name (column (a)).")
        if type(row["ssn"]) is not str or not row["ssn"].strip():
            raise Form1125EError(f"Officer {i} needs column (b) (the SSN or its last four digits).")
        pay = money(row["compensation"])
        if pay < 0:
            raise Form1125EError(f"Officer {i} column (f) cannot be negative.")
        rows.append({"a": row["name"], "b": row["ssn"],
                     "c": _percent(row["percent_time"], f"Officer {i} column (c)"),
                     "d": _percent(row["percent_common"], f"Officer {i} column (d)"),
                     "e": _percent(row["percent_preferred"], f"Officer {i} column (e)"),
                     "f": pay})
        total += pay
    line3 = money(raw["claimed_elsewhere"])
    if line3 < 0 or line3 > total:
        raise Form1125EError("Form 1125-E line 3 must be from zero to the line 2 total.")
    return {"1": rows, "2": total, "3": line3, "4": total - line3}


# Form 1120-S use (2025 i1120s line 7): the same $500,000 test, with total receipts figured
# from the Form 1120-S lines.
THRESHOLD = FILING_THRESHOLD


def total_receipts_1120s(*, page1_1a, page1_4, page1_5, schedule_k, form8825=ZERO):
    """Total receipts for the $500,000 test (2025 i1120s line 7): page 1 lines 1a, 4 and 5 as
    entered; income on Schedule K lines 3a, 4, 5a and 6; income or net gain (positive amounts
    only) on lines 7, 8a, 9 and 10; and the Form 8825 lines 2, 21 and 22a income given."""
    total = money(str(page1_1a)) + money(str(page1_4)) + money(str(page1_5))
    for line in ("3a", "4", "5a", "6"):
        total += money(str(schedule_k.get(line, "0")))
    for line in ("7", "8a", "9", "10"):
        total += max(ZERO, money(str(schedule_k.get(line, "0"))))
    return total + money(str(form8825))
