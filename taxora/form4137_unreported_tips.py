"""Form 4137 (2025), Social Security and Medicare Tax on Unreported Tip Income: lines 1-13, one person.

Sources (pinned): f4137--2025.pdf (Created 3/27/25), data/irs-v1c-sources-sha256.json.
  2 = sum of 1(c); 3 = sum of 1(d); 4 = 2 - 3 (to Form 1040 line 1c); 6 = 4 - 5; 7 = $176,100; 9 = 7 - 8, not below 0;
  10 = smaller of 6 or 9 (for government tips taxed only at 1.45%, the 1.45% tips are subtracted from 6 for this comparison only);
  11 = 10 x 0.062; 12 = 6 x 0.0145; 13 = 11 + 12 (Schedule 2 line 5).
Refused (ValueError): more than five employers; tips reported above tips received on a row; a negative amount; line 5 above line 4; 1.45% tips
above line 6; an unreviewed input. Entered, not computed: line 5 (tips under $20 in a month), line 8 (W-2 boxes 3 and 7 and RRTA, capped at $176,100).
Not built: the 50% penalty for unreported tips, Form 1040-SS Part I routing, and Additional Medicare Tax (Form 8959).

tax_year=2026: f4137--2026.pdf (sha256 9bd93a18...). Line 7 is $184,500 and line 13 goes to Schedule 2 line 16a.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

MAX_WAGE_BASE = Decimal("176100")
WAGE_BASE = {2025: MAX_WAGE_BASE, 2026: Decimal("184500")}
SS_RATE = Decimal("0.062")
MEDICARE_RATE = Decimal("0.0145")
ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 4137', 'n/a', f"Form 4137 {label} cannot be negative.", f"Form 4137 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def unreported_tips(employers, *, tips_under_20="0", social_security_wages="0", government_tips_145_only="0", reviewed=False, tax_year=2025):
    if tax_year not in WAGE_BASE:
        raise refuse('Form 4137', 'n/a', "Form 4137 is built for 2025 and 2026.", "Form 4137 is built for 2025 and 2026.")
    wage_base = WAGE_BASE[tax_year]
    if not reviewed:
        raise refuse('Form 4137', 'n/a', "Form 4137 input must be reviewed.", "Form 4137 input must be reviewed.")
    if not 1 <= len(employers) <= 5:
        raise refuse('Form 4137', '1', "Form 4137 line 1 takes one to five employers; more need an attached statement.", "Form 4137 line 1 takes one to five employers; more need an attached statement.")
    l2 = l3 = ZERO
    for e in employers:
        rec, rep = _a("tips received", e["received"]), _a("tips reported", e["reported"])
        if rep > rec:
            raise refuse('Form 4137', 'n/a', "Form 4137 tips reported to the employer cannot exceed tips received.", "Form 4137 tips reported to the employer cannot exceed tips received.")
        l2 += rec
        l3 += rep
    l4 = l2 - l3
    l5 = _a("line 5", tips_under_20)
    if l5 > l4:
        raise refuse('Form 4137', '5', "Form 4137 line 5 cannot exceed line 4.", "Form 4137 line 5 cannot exceed line 4.")
    l6 = l4 - l5
    l8 = _a("line 8", social_security_wages)
    l9 = max(wage_base - l8, ZERO)
    gov = _a("1.45% tips", government_tips_145_only)
    if gov > l6:
        raise refuse('Form 4137', '6', "Form 4137 1.45% tips cannot exceed line 6.", "Form 4137 1.45% tips cannot exceed line 6.")
    l10 = min(l6 - gov, l9)
    l11 = _r(l10 * SS_RATE)
    l12 = _r(l6 * MEDICARE_RATE)
    return {"line2": l2, "line3": l3, "line4": l4, "line5": l5, "line6": l6, "line7": wage_base, "line8": l8,
            "line9": l9, "line10": l10, "line11": l11, "line12": l12, "line13": l11 + l12,
            "form_1040_line_1c": l4, ("schedule_2_line_16a" if tax_year == 2026 else "schedule_2_line_5"): l11 + l12}
