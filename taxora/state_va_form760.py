"""Virginia 2025 Form 760 (resident): lines 3-18.

Sources (pinned in data/va-2025-sources-sha256.json): the 2025 Form 760 resident instructions and the printed 2025 Form 760.
  Line 3 = 1 + 2; line 8 = 4 + 5 + 6 + 7; line 9 (VAGI) = 3 - 8; line 14 = 10 + 11 + 12 + 13; line 15 = 9 - 14; line 18 = 16 - 17.
  Line 11 standard deduction: filing status 1 = $8,750, 2 = $17,500, 3 = $8,750 (2025 and 2026 only; $3,000/$6,000 after). Not claimed with line 10.
  Line 12 exemptions: Section A $930 each (taxpayer, spouse, dependents) plus Section B $800 per 65-or-older or blind box.
  Line 16 tax rate schedule: 2% to $3,000; $60 + 3% over $3,000 to $5,000; $120 + 5% over $5,000 to $17,000; $720 + 5.75% over $17,000.
  The booklet example $90,000 -> $4,917.50 rounds to $4,918. Amounts round to the nearest whole dollar.
Refused (ValueError): part-year/nonresident, a dependent filer's earned-income limit on the standard deduction, claiming itemized and standard deductions together,
65/blind exemptions where the Low-Income credit is claimed, a filer below the filing threshold (the form says to enter $0 tax; enter it as `below_filing_threshold`),
negative inputs, an unreviewed input.
Entered, not computed: the age deduction (line 4), Schedule ADJ additions and subtractions, itemized deductions from Schedule A, the spouse tax adjustment (line 17).
Not built: the Tax Table lookup (the schedule is used, which the form allows only for income not covered by the table: see KNOWN_ISSUES), Schedules ADJ, A, CR, OSC, STA worksheet, lines 19+.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
STANDARD = {1: Decimal("8750"), 2: Decimal("17500"), 3: Decimal("8750")}
PERSONAL = Decimal("930")
AGE_BLIND = Decimal("800")


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def tax_rate_schedule(taxable_income):
    ti = money(taxable_income) if not isinstance(taxable_income, Decimal) else taxable_income
    if ti <= 0:
        return Decimal(0)
    if ti <= 3000:
        v = ti * Decimal("0.02")
    elif ti <= 5000:
        v = Decimal(60) + (ti - 3000) * Decimal("0.03")
    elif ti <= 17000:
        v = Decimal(120) + (ti - 5000) * Decimal("0.05")
    else:
        v = Decimal(720) + (ti - 17000) * Decimal("0.0575")
    return _w(v)


def _a(label, v):
    m = money(v)
    if m < 0:
        raise ValueError(f"Virginia Form 760 {label} cannot be negative.")
    return m


def compute_760(*, filing_status, federal_agi, additions="0", age_deduction="0", social_security_subtraction="0",
                state_refund_subtraction="0", schedule_adj_subtractions="0", itemized_deductions=None,
                schedule_adj_deductions="0", personal_exemptions=1, age_blind_boxes=0, low_income_credit_claimed=False,
                spouse_tax_adjustment="0", dependent_filer=False, below_filing_threshold=False,
                part_year_or_nonresident=False, reviewed=False):
    if not reviewed:
        raise ValueError("Virginia Form 760 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Virginia Form 760 part-year and nonresident returns (760PY/763) are not supported.")
    if filing_status not in STANDARD:
        raise ValueError("Virginia Form 760 filing status must be 1, 2 or 3.")
    if dependent_filer:
        raise ValueError("Virginia Form 760 standard deduction for a filer claimed as a dependent is limited by earned income; not supported.")
    for n, label in ((personal_exemptions, "personal exemptions"), (age_blind_boxes, "65-or-older/blind boxes")):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError(f"Virginia Form 760 {label} must be a non-negative whole number.")
    if age_blind_boxes and low_income_credit_claimed:
        raise ValueError("Virginia Form 760 cannot claim 65-or-older or blind exemptions with the Credit for Low-Income Individuals.")
    l1 = money(federal_agi)
    l2, l4 = _a("additions", additions), _a("age deduction", age_deduction)
    l5, l6, l7 = _a("line 5", social_security_subtraction), _a("line 6", state_refund_subtraction), _a("line 7", schedule_adj_subtractions)
    l13, l17 = _a("line 13", schedule_adj_deductions), _a("line 17", spouse_tax_adjustment)
    l3 = l1 + l2
    l8 = l4 + l5 + l6 + l7
    l9 = l3 - l8
    if itemized_deductions is None:
        l10, l11 = ZERO, STANDARD[filing_status]
    else:
        l10, l11 = _a("itemized deductions", itemized_deductions), ZERO
    l12 = Decimal(personal_exemptions) * PERSONAL + Decimal(age_blind_boxes) * AGE_BLIND
    l14 = l10 + l11 + l12 + l13
    l15 = max(ZERO, l9 - l14)
    l16 = Decimal(0) if below_filing_threshold else tax_rate_schedule(_w(l15))
    if l17 > l16:
        raise ValueError("Virginia Form 760 spouse tax adjustment cannot exceed line 16.")
    l18 = l16 - l17
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"line3": f(l3), "line8": f(l8), "line9": f(l9), "line11": f(l11), "line12": f(l12), "line14": f(l14),
            "line15": f(l15), "line16": f(l16), "line18": f(l18)}
