"""Form 8919 (2025), Uncollected Social Security and Medicare Tax on Wages: lines 1-13, one person.

Sources (pinned): f8919--2025.pdf (Created 10/22/25), data/irs-v1c-sources-sha256.json.
  6 = sum of column (f), to Form 1040 line 1g; 7 = $176,100; 8 = W-2 boxes 3 and 7, RRTA compensation (each capped at $176,100) and Form 4137 line 10;
  9 = 7 - 8, not below 0; 10 = smaller of 6 or 9; 11 = 10 x 0.062; 12 = 6 x 0.0145; 13 = 11 + 12 (Schedule 2 line 6).
Reason codes A (SS-8 determination), C (other IRS correspondence), G (SS-8 filed, no reply) and H (W-2 and 1099 from the firm).
Refused (ValueError): more than five firms; an unrecognized reason code; code A or C without the determination date; code H without the 1099 box checked
or code G/A/C with it unexplained is allowed; negative wages; an unreviewed input.
Not built: Form SS-8 itself and the additional-statement pages for more than five firms.

tax_year=2026: f8919--2026.pdf (sha256 b7bfa1eb...). Line 7 is $184,500 and line 13 goes to Schedule 2 line 16b.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

MAX_WAGE_BASE = Decimal("176100")
WAGE_BASE = {2025: MAX_WAGE_BASE, 2026: Decimal("184500")}
ZERO = Decimal("0.00")
CODES = ("A", "C", "G", "H")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8919', 'n/a', f"Form 8919 {label} cannot be negative.", f"Form 8919 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def uncollected_tax(firms, *, other_ss_wages="0", form4137_line10="0", reviewed=False, tax_year=2025):
    if tax_year not in WAGE_BASE:
        raise refuse('Form 8919', 'n/a', "Form 8919 is built for 2025 and 2026.", "Form 8919 is built for 2025 and 2026.")
    wage_base = WAGE_BASE[tax_year]
    if not reviewed:
        raise refuse('Form 8919', 'n/a', "Form 8919 input must be reviewed.", "Form 8919 input must be reviewed.")
    if not 1 <= len(firms) <= 5:
        raise refuse('Form 8919', 'n/a', "Form 8919 takes one to five firms; more need additional forms.", "Form 8919 takes one to five firms; more need additional forms.")
    l6 = ZERO
    for f in firms:
        code = f.get("reason_code")
        if code not in CODES:
            raise refuse('Form 8919', 'n/a', "Form 8919 reason code must be A, C, G or H.", "Form 8919 reason code must be A, C, G or H.")
        if code in ("A", "C") and not re.fullmatch(r"\d{2}/\d{2}/\d{4}", str(f.get("determination_date", ""))):
            raise refuse('Form 8919', 'n/a', "Form 8919 reason code A or C needs the determination date as MM/DD/YYYY.", "Form 8919 reason code A or C needs the determination date as MM/DD/YYYY.")
        if code == "H" and not f.get("form_1099_received"):
            raise refuse('Form 8919', 'n/a', "Form 8919 reason code H requires the Form 1099 box to be checked.", "Form 8919 reason code H requires the Form 1099 box to be checked.")
        l6 += _a("column (f)", f["wages"])
    l8 = _a("other social security wages", other_ss_wages) + _a("Form 4137 line 10", form4137_line10)
    l9 = max(wage_base - l8, ZERO)
    l10 = min(l6, l9)
    l11 = _r(l10 * Decimal("0.062"))
    l12 = _r(l6 * Decimal("0.0145"))
    return {"line6": l6, "line7": wage_base, "line8": l8, "line9": l9, "line10": l10, "line11": l11,
            "line12": l12, "line13": l11 + l12, "form_1040_line_1g": l6, ("schedule_2_line_16b" if tax_year == 2026 else "schedule_2_line_6"): l11 + l12}
