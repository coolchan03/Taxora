"""Form 2210-F (2025), Underpayment of Estimated Tax by Farmers and Fishers, lines 1-16.

Source (irs.gov/pub/irs-prior/f2210f--2025.pdf, read 2026-12-24, pinned in data/irs-2025-pdf-sha256.json,
sha256 d02c73f9...4c5df745ff): line 3 = 1 + 2 (under $1,000: no penalty); line 6 = 3 - 4 (under $1,000:
no penalty); line 7 = line 6 x 0.667 (the form prints "66 2/3% (0.667)"); line 9 = 6 - 8 (under $1,000:
no penalty); line 11 = the smaller of 7 and 10 (line 8 at least line 11: no penalty); line 12 = estimated
payments by January 15, 2026 plus withholding; line 13 = 11 - 12; line 14 = the date line 13 was paid or
April 15, 2026, whichever is earlier; line 15 = days from January 15, 2026; line 16 = 13 x 15 / 365 x 0.07.
Instructions (i2210f--2025.pdf, sha256 6f1af573...76af48d9): line 2 and line 4 take the same Schedule 2
lines and refundable credits as Form 2210; line 8 is Form 1040 line 25d and Schedule 3 line 11; line 10
is 100% of the 2024 tax (no 110% rule for farmers and fishers).
Box A (waiver): the requested waiver comes off the penalty (as on Form 2210). Who qualifies as a farmer
or fisher (two-thirds of gross income) is an entered fact. Amounts are figured to the cent, half up.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
DUE = date(2026, 1, 15)
LAST = date(2026, 4, 15)
THOUSAND = Decimal("1000")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 2210-F {label} cannot be negative.")
    return m


def form2210f(*, tax_after_credits, other_taxes, refundable_credits, withholding, prior_year_tax, payments,
              paid_on=None, waiver_amount=None, qualifies_as_farmer_or_fisher, reviewed):
    """payments: (date, amount) estimated payments; those made by January 15, 2026 go on line 12.
    paid_on: the date the line 13 underpayment was paid (blank: April 15, 2026)."""
    if reviewed is not True:
        raise ValueError("Form 2210-F requires an explicitly reviewed input set.")
    if qualifies_as_farmer_or_fisher is not True:
        raise ValueError("Form 2210-F is only for farmers and fishers (two-thirds of gross income); use Form 2210.")
    r = {}
    r["1"], r["2"] = _a("line 1", tax_after_credits), _a("line 2", other_taxes)
    r["3"] = r["1"] + r["2"]
    r["penalty"] = ZERO
    if r["3"] < THOUSAND:
        return dict(r, reason="line 3 is under $1,000")
    r["4"] = _a("line 4", refundable_credits)
    r["6"] = r["3"] - r["4"]
    if r["6"] < THOUSAND:
        return dict(r, reason="line 6 is under $1,000")
    r["7"] = (r["6"] * Decimal("0.667")).quantize(CENT, ROUND_HALF_UP)
    r["8"] = _a("line 8", withholding)
    r["9"] = r["6"] - r["8"]
    if r["9"] < THOUSAND:
        return dict(r, reason="line 9 is under $1,000")
    r["10"] = _a("line 10", prior_year_tax)
    r["11"] = min(r["7"], r["10"])
    if r["8"] >= r["11"]:
        return dict(r, reason="line 8 is at least line 11")
    early = ZERO
    for d, amt in payments or ():
        if not isinstance(d, date):
            raise ValueError("Form 2210-F payment dates must be dates.")
        if d <= DUE:
            early += _a("payment", amt)
    r["12"] = early + r["8"]
    r["13"] = r["11"] - r["12"]
    if r["13"] <= 0:
        r["13"] = ZERO
        return dict(r, reason="no underpayment")
    paid = LAST if paid_on in (None, "") else paid_on
    if not isinstance(paid, date) or paid <= DUE:
        raise ValueError("Form 2210-F line 14 must be a date after January 15, 2026.")
    r["14"] = min(paid, LAST)
    r["15"] = (r["14"] - DUE).days
    pen = (r["13"] * Decimal(r["15"]) / Decimal(365) * Decimal("0.07")).quantize(CENT, ROUND_HALF_UP)
    if waiver_amount not in (None, ""):
        waived = min(_a("waiver amount", waiver_amount), pen)
        r.update(penalty_before_waiver=pen, waiver=waived)
        pen -= waived
    r["16"] = pen
    r["penalty"] = pen
    return dict(r, reason="penalty figured")
