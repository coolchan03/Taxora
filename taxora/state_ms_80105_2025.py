"""Mississippi resident individual income tax, 2025 (Form 80-105, page 1 lines 6-37 subset).

Sources (official MS DOR, downloaded into references/state-local/US-MS/2025):
  80105258.pdf  Form 80-105-25-8-1-000 (Rev. 09/25), resident return.
  80100251.pdf  2025 Individual Income Tax Instructions (exemption and standard deduction table,
                line 1-19 instructions, Schedule of Tax Computation page 27).

Lines implemented (single column, no MS modifications):
  6-9   dependents (caller count), age/blind boxes, line 9 total
  10    line 9 x $1,500          11  filing status exemption (single $6,000, HOH $8,000, MFJ $12,000)
  12    total exemptions         13  MS AGI (caller; federal AGI with no MS modifications)
  14    standard deduction (single $2,300, HOH $3,400, MFJ $4,600) or itemized (Form 80-108, caller)
  15    line 12                  16  taxable income (13 minus 14 minus 15, not below zero)
  17    income tax: 0% on the first $10,000 of taxable income, 4.4% on the remainder
  20-23 no credits or other taxes (caller must pass zero); total tax due
  24-35 withholding and refund or balance due

Refused, not built: married filing separately (two columns), spouse died (exemption note),
mississippi modifications (retirement exclusion, Social Security, gambling, non-resident,
part-year), itemized deductions beyond a caller-supplied amount, and any credit or tax
other than none. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0")
DEPENDENT_EXEMPTION = Decimal("1500")
TAX_FREE_FIRST = Decimal("10000")
RATE = Decimal("0.044")
EXEMPTION = {"single": Decimal("6000"), "hoh": Decimal("8000"), "mfj": Decimal("12000")}
STANDARD = {"single": Decimal("2300"), "hoh": Decimal("3400"), "mfj": Decimal("4600")}


class MS80105Error(ValueError):
    pass


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise MS80105Error(f"MS Form 80-105 {label}: {exc}") from None
    if v < 0:
        raise MS80105Error(f"MS Form 80-105 {label} cannot be negative.")
    return v


def _fmt(d):
    return f"{d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"


def resident_return(*, filing_status, ms_agi, dependents=0, age_blind_boxes=0, itemized="0.00",
                    withheld="0.00", estimated_and_other_payments="0.00", ms_modifications=None):
    """Return MS Form 80-105 lines as cent strings for a single-column resident return."""
    if filing_status not in EXEMPTION:
        raise MS80105Error("Only single, head of family and joint (combined) filers are built.")
    if ms_modifications:
        raise MS80105Error("Mississippi modifications require separate review; not built.")
    if type(dependents) is not int or dependents < 0:
        raise MS80105Error("Dependent count must be a nonnegative whole number.")
    if type(age_blind_boxes) is not int or age_blind_boxes < 0:
        raise MS80105Error("Age/blind box count must be a nonnegative whole number.")

    l6_7 = Decimal(dependents)
    l8 = Decimal(age_blind_boxes)
    l9 = l6_7 + l8
    l10 = l9 * DEPENDENT_EXEMPTION
    l11 = EXEMPTION[filing_status]
    l12 = l10 + l11
    l13 = _amount(ms_agi, "line 13 MS AGI")
    std = STANDARD[filing_status]
    item = _amount(itemized, "line 14 itemized (Form 80-108)")
    l14 = max(std, item)
    l15 = l12
    l16 = max(ZERO, l13 - l14 - l15)
    l17 = max(ZERO, l16 - TAX_FREE_FIRST) * RATE
    l17 = l17.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l20 = l17
    l23 = l20
    pay = _amount(withheld, "line 24 withholding") + _amount(estimated_and_other_payments, "line 25/26 payments")
    l28 = pay
    over = max(ZERO, l28 - l23)
    owe = max(ZERO, l23 - l28)

    lines = {"9": l9, "10": l10, "11": l11, "12": l12, "13": l13, "14": l14, "15": l15,
             "16": l16, "17": l17, "20": l20, "23": l23, "28": l28, "29": over, "35": owe}
    return {k: _fmt(v) for k, v in lines.items()} | {"schema": "taxora/ms-80105-resident/2025",
            "filing_status": filing_status, "standard_deduction": _fmt(std),
            "refund_or_balance": "refund" if over else ("owed" if owe else "none"),
            "can_file": False, "can_efile": False}
