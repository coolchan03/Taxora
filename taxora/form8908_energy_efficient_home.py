"""Form 8908 (Rev. 12-2025), Energy Efficient Home Credit: questions A-E and Part I lines 1a-8.

Sources (pinned): f8908, data/irs-v1b-sources-sha256.json.
  1b = 1a x $2,500; 2b = 2a x $5,000; 3b = 3a x $2,500; 4b = 4a x $5,000; 5b = 5a x $500; 6b = 6a x $1,000;
  line 8 = 1b+2b+3b+4b+5b+6b + line 7 (partnership/S corporation credit, entered).
  Questions A, B and C must all be Yes or the credit cannot be claimed; line E (certified home count) must equal 1a+2a+3a+4a+5a+6a.
Refused (ValueError): any answer other than Yes to A/B/C when homes are claimed; a line E that does not tie; negative or
non-integer counts; a negative line 7; an unreviewed input.
Not built: the Part II certifier table beyond its total (column (c) total is entered as line E), instruction rules deciding which
homes qualify.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATES = {"1": 2500, "2": 5000, "3": 2500, "4": 5000, "5": 500, "6": 1000}


def _count(label, v):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise refuse('Form 8908', 'n/a', f"Form 8908 {label} must be a non-negative whole number.", f"Form 8908 {label} must be a non-negative whole number.")
    return v


def energy_efficient_home_credit(*, homes, certified_homes_line_e, answer_a, answer_b, answer_c,
                                 flow_through_credit="0", reviewed=False):
    if not reviewed:
        raise refuse('Form 8908', 'n/a', "Form 8908 input must be reviewed.", "Form 8908 input must be reviewed.")
    counts = {k: _count(f"line {k}a", homes.get(k, 0)) for k in RATES}
    unknown = set(homes) - set(RATES)
    if unknown:
        raise refuse('Form 8908', 'n/a', f"Form 8908 unknown home lines: {sorted(unknown)}", f"Form 8908 unknown home lines: {sorted(unknown)}")
    total_homes = sum(counts.values())
    l7 = money(flow_through_credit if isinstance(flow_through_credit, str) else str(flow_through_credit))
    if l7 < 0:
        raise refuse('Form 8908', '7', "Form 8908 line 7 cannot be negative.", "Form 8908 line 7 cannot be negative.")
    if total_homes > 0 and not (answer_a is True and answer_b is True and answer_c is True):
        raise refuse('Form 8908', 'n/a', "Form 8908: questions A, B and C must all be Yes to claim the credit.", "Form 8908: questions A, B and C must all be Yes to claim the credit.")
    if _count("line E", certified_homes_line_e) != total_homes:
        raise refuse('Form 8908', '1a', "Form 8908 line E must equal the sum of lines 1a through 6a.", "Form 8908 line E must equal the sum of lines 1a through 6a.")
    out = {}
    total = ZERO
    for k, rate in RATES.items():
        amount = Decimal(counts[k] * rate).quantize(Decimal("0.01"))
        out[f"line{k}b"] = amount
        total += amount
    out["line7"] = l7
    out["line8"] = total + l7
    out["form3800_line1p"] = out["line8"]
    return out
