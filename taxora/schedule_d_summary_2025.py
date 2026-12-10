"""Schedule D (Form 1040) 2025, rough draft of the summary Parts (lines 7, 15, 16, 21).

Printed captions checked against f1040sd--2025.pdf. Line 16 = lines 7 + 15. If line 16 is a loss,
line 21 is the smaller loss (in absolute terms) of line 16 or $3,000 ($1,500 MFS), which goes to
Form 1040 line 7a. Refused rather than guessed: both lines 15 and 16 are gains (Part III and the Tax
Worksheet are not built), and any nonzero line 18 or 19 (28% and unrecaptured section 1250 worksheets).
Rough draft; no OpenTaxSolver check for the summary here (OTS has no Schedule D routine in the
extracted package).
"""
from decimal import Decimal

from taxora.money import money


class ScheduleDError(ValueError):
    pass


def _signed(raw, label):
    try:
        return money(raw)
    except ValueError as exc:
        raise ScheduleDError(f"Schedule D {label}: {exc}") from None


def summary(*, line7, line15, filing_status="single", line18="0.00", line19="0.00"):
    if filing_status not in ("single", "hoh", "qss", "mfj", "mfs"):
        raise ScheduleDError("Unsupported filing status for Schedule D.")
    l7 = _signed(line7, "line 7 net short-term")
    l15 = _signed(line15, "line 15 net long-term")
    l18 = _signed(line18, "line 18")
    l19 = _signed(line19, "line 19")
    if l18 != 0 or l19 != 0:
        raise ScheduleDError("Schedule D line 18 or 19 is nonzero: 28% or 1250 worksheet not built.")
    l16 = l7 + l15
    if l15 > 0 and l16 > 0:
        raise ScheduleDError("Lines 15 and 16 both gains: Schedule D Tax Worksheet not built.")
    limit = Decimal("1500") if filing_status == "mfs" else Decimal("3000")
    l21 = Decimal("0")
    if l16 < 0:
        l21 = max(l16, -limit)
    return {"7": f"{l7:.2f}", "15": f"{l15:.2f}", "16": f"{l16:.2f}", "21": f"{l21:.2f}",
            "form1040_line7a": f"{l21:.2f}", "carryover_needed": l16 < -limit,
            "schema": "taxora/schedule-d-summary-draft/2025", "rough_draft": True, "can_file": False}
