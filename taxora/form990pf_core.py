"""Form 990-PF (2025) Part V excise tax on investment income, Part IX minimum investment return, Part X
distributable amount and Part XI qualifying distributions.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990pf--2025.pdf.
  Part V: 1b = 1.39% (0.0139) of Part I line 27b for domestic foundations (exempt foreign organizations: 4% of
    Part I line 12 column (b)); line 1 is N/A (0) for an exempt operating foundation described in section
    4940(d)(2); 3 = 1 + 2; 5 = max(3 - 4, 0); 7 = 6a + 6b + 6c + 6d; 9 = 5 + 8 - 7 when positive;
    10 = 7 - (5 + 8) when positive.
  Part IX: 1d = 1a + 1b + 1c; 3 = 1d - 2 (line 1e reduction as entered, already inside 1a and 1c); 4 = 1.5%
    of line 3 ("for greater amount, see instructions": any other amount is refused); 5 = 3 - 4;
    6 = 5% of line 5.
  Part X: 2c = 2a + 2b; 3 = 1 - 2c; 5 = 3 + 4; 7 = 5 - 6 (not below zero).
  Part XI: 4 = 1a + 1b + 2 + 3a + 3b.
Part I line 27b (net investment income), line 12 column (b), Part V lines 2, 4 and 8, Part IX lines 1a-1c, 1e
and 2, Part X lines 2b, 4 and 6 and Part XI lines 1a-3b are caller inputs, with 2a taken from Part V line 5.
Amounts are rounded half-up to whole cents.

Refused (ValueError): negative entries; a net investment income entry below zero (a loss gives 0 only when
entered as 0); an exempt operating foundation with excise tax entered; a foreign organization without Part I
line 12 column (b); a cash-deemed-held amount above 1.5%; unreviewed; Part X line 7 below zero.
Not built: Part I (the revenue and expense analysis and line 27b adjustments), Part IV capital gains, Part
VI-A and VI-B questions, Part VII-VIII, Part XII (undistributed income), Part XIII (private operating
foundations), the section 4940(e) reduced 1% rate, and the Form 4720 taxes.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
RATE_DOMESTIC = Decimal("0.0139")
RATE_FOREIGN = Decimal("0.04")
CASH_RATE = Decimal("0.015")
MIR_RATE = Decimal("0.05")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 990-PF entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 990-PF {label} can't be negative.")
    return amount


def _c(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def part5(*, kind, line27b, part1_line12b, line2, line4, credits, line8, reviewed, form_2220=None):
    """kind: "domestic", "exempt_foreign" or "exempt_operating"; credits: {"6a","6b","6c","6d"}.

    form_2220: Form 2220 inputs (taxora.form2220.compute) without filer and line_1_total_tax; line 8
    is then the Form 2220 penalty, with Form 2220 line 1 the tax on Part V line 5 (i990pf 2025:
    the section 6655 penalty "applies to the tax on net investment income"; Form 2220 uses the
    5th month for the first installment and the period end). line8 must then be 0.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part V requires an explicitly reviewed input set.")
    if kind not in ("domestic", "exempt_foreign", "exempt_operating"):
        raise ValueError("Form 990-PF Part V kind must be domestic, exempt_foreign or exempt_operating.")
    if kind == "domestic":
        l1 = _c(_amt("Part I line 27b", line27b) * RATE_DOMESTIC)
    elif kind == "exempt_foreign":
        if part1_line12b is None:
            raise ValueError("Form 990-PF exempt foreign organizations need Part I line 12 column (b).")
        l1 = _c(_amt("Part I line 12 column (b)", part1_line12b) * RATE_FOREIGN)
    else:
        l1 = ZERO
    l2 = _amt("Part V line 2", line2)
    if kind == "exempt_operating" and l2:
        raise ValueError("Form 990-PF exempt operating foundations have no excise tax; line 2 must be 0.")
    l3 = l1 + l2
    l5 = max(l3 - _amt("Part V line 4", line4), ZERO)
    l7 = sum((_amt(f"Part V line {k}", credits.get(k)) for k in ("6a", "6b", "6c", "6d")), ZERO)
    l8 = _amt("Part V line 8", line8)
    f2220 = None
    if form_2220 is not None:
        from taxora.form2220 import compute as form2220
        if l8 != ZERO:
            raise ValueError("Form 990-PF Part V line 8 is figured from Form 2220; don't enter it too.")
        if type(form_2220) is not dict or {"filer", "line_1_total_tax"} & set(form_2220):
            raise ValueError("Form 2220 inputs for Form 990-PF leave out filer and line_1_total_tax.")
        paid = sum((money(p["amount"] if isinstance(p.get("amount"), str) else str(p.get("amount")))
                    for p in form_2220.get("payments") or []), ZERO)
        if paid != money(str(credits.get("6a"))):
            raise ValueError("Form 2220 payments must add up to Part V line 6a (2025 estimated tax "
                             "payments and the 2024 overpayment credited).")
        if money(str(form_2220.get("line_2c", "0"))) != ZERO:
            raise ValueError("Form 990-PF has no fuels credit; Form 2220 line 2c must be 0.")
        f2220 = form2220({**form_2220, "filer": "990-PF", "line_1_total_tax": f"{l5:.2f}"})
        l8 = f2220["penalty"]
    owed = l5 + l8
    out = {"1": l1, "3": l3, "5": l5, "7": l7, "8": l8,
           "9": owed - l7 if owed > l7 else ZERO, "10": l7 - owed if l7 > owed else ZERO}
    if f2220 is not None:
        out["form_2220"] = f2220
    return out


def part9(*, line1a, line1b, line1c, line2, line4_cash_deemed=None, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part IX requires an explicitly reviewed input set.")
    l1d = _amt("1a", line1a) + _amt("1b", line1b) + _amt("1c", line1c)
    l2 = _amt("line 2", line2)
    if l2 > l1d:
        raise ValueError("Form 990-PF Part IX line 2 can't be more than line 1d.")
    l3 = l1d - l2
    l4 = _c(l3 * CASH_RATE)
    if line4_cash_deemed is not None and _amt("line 4", line4_cash_deemed) != l4:
        raise ValueError("Form 990-PF Part IX line 4 is 1.5% of line 3; a different amount (the form's "
                         "'for greater amount, see instructions') isn't built.")
    l5 = l3 - l4
    return {"1d": l1d, "3": l3, "4": l4, "5": l5, "6": _c(l5 * MIR_RATE)}


def part10(*, line1, line2a, line2b, line4, line6, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part X requires an explicitly reviewed input set.")
    l2c = _amt("2a", line2a) + _amt("2b", line2b)
    l3 = _amt("line 1", line1) - l2c
    if l3 < 0:
        raise ValueError("Form 990-PF Part X line 3 is below zero; lines 2a and 2b exceed line 1.")
    l5 = l3 + _amt("line 4", line4)
    l7 = l5 - _amt("line 6", line6)
    if l7 < 0:
        raise ValueError("Form 990-PF Part X line 7 can't be below zero.")
    return {"2c": l2c, "3": l3, "5": l5, "7": l7}


def part11(*, line1a, line1b, line2, line3a, line3b, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part XI requires an explicitly reviewed input set.")
    return {"4": _amt("1a", line1a) + _amt("1b", line1b) + _amt("line 2", line2)
            + _amt("3a", line3a) + _amt("3b", line3b)}
