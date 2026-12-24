"""Schedule C (Form 990) 2025 Part III-B: dues notices and the section 6033(e) proxy tax.

Sources (pinned): f990sc--2025.pdf Part III-B lines 1-5; i990sc--2025.pdf Part III-B (line 4 "If the
organization didn't send notices to its members, enter -0-"; line 5 and the workpapers for
Organizations A, B and C); i990t--2025.pdf Part II line 3 ("Figure the proxy tax by multiplying the
aggregate amount not included in the notices described earlier by 21%. No deductions are allowed").

2c = 2a + 2b. Line 5 = the smaller of (line 1 - line 3 - line 4) and (line 2c - line 3 - line 4), not
below zero. The excess of line 2c over line 1, plus the line 4 amount the organization agreed to
carry over, goes to next year's line 2b. Proxy tax (Form 990-T Part II line 3) = 21% of line 5.

Refused: an unreviewed input set, negative amounts, a line 4 carryover without notices, a line 4
more than the excess of line 2c over line 3, line 3 more than line 2c.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
PROXY_RATE = Decimal("0.21")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Schedule C (Form 990) Part III-B {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO:
        raise ValueError(f"Schedule C (Form 990) Part III-B {label} can't be negative.")
    return amount


def part3b(*, line1, line2a, line2b, line3, line4, notices_sent, reviewed):
    """line1 dues; 2a current-year and 2b carried-over section 162(e) expenditures; 3 nondeductible
    dues reported in the section 6033(e)(1)(A) notices; 4 the excess the organization agrees to
    carry over; notices_sent: whether dues notices went to members."""
    if reviewed is not True:
        raise ValueError("Schedule C (Form 990) Part III-B requires an explicitly reviewed input set.")
    if type(notices_sent) is not bool:
        raise ValueError("Schedule C (Form 990) Part III-B notices_sent must be true or false.")
    l1, l2a, l2b, l3, l4 = (_amt(f"line {k}", v) for k, v in
                            (("1", line1), ("2a", line2a), ("2b", line2b), ("3", line3), ("4", line4)))
    l2c = l2a + l2b
    if l3 > l2c:
        raise ValueError("Schedule C (Form 990) Part III-B line 3 (dues reported as nondeductible) can't be more "
                         "than the expenditures on line 2c.")
    if not notices_sent and (l3 or l4):
        raise ValueError("Schedule C (Form 990) Part III-B: without dues notices, lines 3 and 4 are 0 (i990sc 2025, "
                         "line 4).")
    if l4 > l2c - l3:
        raise ValueError("Schedule C (Form 990) Part III-B line 4 is a portion of the excess of line 2c over line 3.")
    l5 = max(min(l1 - l3 - l4, l2c - l3 - l4), ZERO)
    carry = max(l2c - l1, ZERO) + l4
    return {"1": l1, "2a": l2a, "2b": l2b, "2c": l2c, "3": l3, "4": l4, "5": l5,
            "carryover_to_next_year_2b": carry,
            "proxy_tax": (l5 * PROXY_RATE).quantize(CENT, rounding=ROUND_HALF_UP)}
