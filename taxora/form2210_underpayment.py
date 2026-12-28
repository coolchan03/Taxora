"""Form 2210 (2025), Underpayment of Estimated Tax: Part I (lines 1-9), Part III Section A (lines 10-18) and Section B (the
penalty worksheet, lines 1a-14), regular method with withholding treated as paid in equal amounts on the due dates.

Sources (pinned): f2210--2025 and i2210 (Instructions for Form 2210 (2025): Table 2 chart of total days, penalty worksheet, Example 3),
data/irs-v1-sources-sha256.json. The rate is 7% (0.07) in all four rate periods (04/16/25-06/30/25, 07/01/25-09/30/25,
10/01/25-12/31/25, 01/01/26-04/15/26); due dates 04/15/25, 06/15/25, 09/15/25, 01/15/26.
  line 4 = 1 + 2 - 3 (under $1,000: no penalty); line 5 = 90% of 4; line 7 = 4 - 6 (under $1,000: no penalty); line 9 = smaller of
  5 and the entered line 8 (prior-year safe harbor); line 9 not more than line 6: no penalty.
  line 10 = 25% of line 9 each column; line 11 = payments in the column's window (withholding spread equally: line 6 / 4 per column);
  lines 12-18 follow the form column by column (12 = prior 18; 13 = 11 + 12; 14 = prior 16 + 17; 15 = 13 - 14 not below zero; col (a)
  15 = 11; 16 = 14 - 13 when 15 is zero; 17 = 10 - 15 when 10 is at least 15, else 18 = 15 - 10).
  penalty: each payment is applied to the earliest unpaid column whose due date is before the payment date; for each applied piece and
  each rate period, penalty = piece x days / 365 x 0.07 (days run from the later of the due date and the period start to the earlier of
  the payment date and the period end, as in Table 2); each line 4/7/10/13 amount is rounded to the cent (half up).
Refused (ValueError): boxes B, C and D of Part II (partial waiver, annualized income Schedule AI, actual-date withholding); fiscal-year
filers; Form 1041; negative amounts; estimated payments dated outside 04/01/2025-04/15/2026; an unreviewed input.
Box A (full waiver) returns a zero penalty with the flag set; box E is carried as a flag (page 1 only).
Entered, not computed: lines 1-3, 6, 8 (and the payment list).
Not built: Schedule AI, waiver amount, 1040-NR rules, farmers and fishermen rules, the 2024-return exception worksheet for line 8.
"""
from datetime import date
from decimal import Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATE = Decimal("0.07")
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
END = date(2026, 4, 15)
PERIODS = ((date(2025, 4, 15), date(2025, 6, 30)), (date(2025, 6, 30), date(2025, 9, 30)),
           (date(2025, 9, 30), date(2025, 12, 31)), (date(2025, 12, 31), END))


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 2210', 'n/a', f"Form 2210 {label} cannot be negative.", f"Form 2210 {label} cannot be negative.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def _days(start, end, lo, hi):
    s, e = max(start, lo), min(end, hi)
    return max(0, (e - s).days)


def underpayment(*, tax_after_credits, other_taxes, other_payments, withholding, prior_year_amount_line8, payments,
                 box_a=False, box_b=False, box_c=False, box_d=False, box_e=False, fiscal_year=False, form_1041=False,
                 reviewed):
    """payments: list of (date, amount) estimated payments (withholding excluded)."""
    if reviewed is not True:
        raise refuse('Form 2210', 'n/a', "Form 2210 requires an explicitly reviewed input set.", "Form 2210 requires an explicitly reviewed input set.")
    if box_b or box_c or box_d:
        raise refuse('Form 2210', 'n/a', "Form 2210 boxes B, C and D (partial waiver, Schedule AI, actual-date withholding) are not built.", "Form 2210 boxes B, C and D (partial waiver, Schedule AI, actual-date withholding) are not built.")
    if fiscal_year or form_1041:
        raise refuse('Form 2210', 'n/a', "Form 2210 fiscal-year and Form 1041 filers are not built.", "Form 2210 fiscal-year and Form 1041 filers are not built.")
    l4 = _a("line 1", tax_after_credits) + _a("line 2", other_taxes) - _a("line 3", other_payments)
    r = {"line4": l4, "box_a": box_a, "box_e": box_e}
    thousand = Decimal(1000)
    l6 = _a("line 6", withholding)
    if l4 < thousand or l4 - l6 < thousand:
        r.update(line7=l4 - l6, penalty=ZERO, reason="line 4 or line 7 is under $1,000")
        return r
    l5 = _c(l4 * Decimal("0.90"))
    l9 = min(l5, _a("line 8", prior_year_amount_line8))
    r.update(line5=l5, line6=l6, line7=l4 - l6, line9=l9)
    if l9 <= l6:
        r.update(penalty=ZERO, reason="line 9 is not more than line 6")
        return r
    if box_a:
        r.update(penalty=ZERO, reason="box A: full waiver requested")
        return r
    pays = []
    for d, amt in payments:
        if not isinstance(d, date) or d < date(2025, 4, 1) or d > END:
            raise refuse('Form 2210', 'n/a', "Form 2210 payments must be dated between 04/01/2025 and 04/15/2026.", "Form 2210 payments must be dated between 04/01/2025 and 04/15/2026.")
        pays.append((d, _a("payment", amt)))
    pays.sort(key=lambda p: p[0])
    inst = _c(l9 * Decimal("0.25"))
    w = _c(l6 / 4)
    cols = []
    prev18 = prev16_17 = ZERO
    lo = date(2025, 4, 1)
    for i, due in enumerate(DUE):
        l11 = sum((a for d, a in pays if lo < d <= due), ZERO) if i else sum((a for d, a in pays if d <= due), ZERO)
        l11 += w
        l13 = l11 + prev18
        l15 = l11 if i == 0 else max(ZERO, l13 - prev16_17)
        l16 = (prev16_17 - l13) if (i and l15 == 0) else ZERO
        l17 = inst - l15 if inst >= l15 else ZERO
        l18 = l15 - inst if l15 > inst else ZERO
        cols.append({"line10": inst, "line11": l11, "line15": l15, "line16": max(ZERO, l16), "line17": l17, "line18": l18})
        prev18, prev16_17, lo = l18, max(ZERO, l16) + l17, due
    # penalty worksheet: apply each payment to the earliest column (due before payment date) with unpaid underpayment
    owed = [c["line17"] for c in cols]
    pieces = []  # (column, amount, paid_date)
    for d, amt in pays:
        left = amt
        for j, due in enumerate(DUE):
            if left <= 0:
                break
            if due < d and owed[j] > 0:
                take = min(left, owed[j])
                owed[j] -= take
                left -= take
                pieces.append((j, take, d))
    for j in range(4):
        if owed[j] > 0:
            pieces.append((j, owed[j], END))
    penalty = ZERO
    for j, amt, paid in pieces:
        for ps, pe in PERIODS:
            n = _days(DUE[j], paid, ps, pe)
            if n:
                penalty += _c(amt * Decimal(n) / Decimal(365) * RATE)
    r.update(columns=cols, penalty=penalty, reason="penalty figured")
    return r
