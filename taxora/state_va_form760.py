"""Virginia 2025 Form 760 (resident): lines 3-36.

Sources (pinned in data/va-2025-sources-sha256.json): the 2025 Form 760 resident instructions and the printed 2025 Form 760.
  Line 3 = 1 + 2; line 8 = 4 + 5 + 6 + 7; line 9 (VAGI) = 3 - 8; line 14 = 10 + 11 + 12 + 13; line 15 = 9 - 14; line 18 = 16 - 17.
  Line 11 standard deduction: filing status 1 = $8,750, 2 = $17,500, 3 = $8,750 (2025 and 2026 only; $3,000/$6,000 after). Not claimed with line 10.
  Line 12 exemptions: Section A $930 each (taxpayer, spouse, dependents) plus Section B $800 per 65-or-older or blind box.
  Line 16 tax rate schedule: 2% to $3,000; $60 + 3% over $3,000 to $5,000; $120 + 5% over $5,000 to $17,000; $720 + 5.75% over $17,000.
  Owner decision: where the 2025 Form 760 Tax Table and this schedule disagree, the SCHEDULE amounts are used for every taxable income, including
  table ranges. Line 16 is computed by `tax_rate_schedule` at all income levels; the Tax Table is not used.
  The booklet example $90,000 -> $4,917.50 rounds to $4,918. Amounts round to the nearest whole dollar.
Line 9 below $11,950 ($23,900 joint) sets the tax to zero. A filer claimed as a dependent takes the smaller of the standard
  deduction and earned income.
Refused (ValueError): part-year/nonresident, a dependent filer without earned income entered, claiming itemized and standard deductions together,
65/blind exemptions where the Low-Income credit is claimed, negative inputs, an unreviewed input.
Worksheets: `age_deduction_worksheet` (line 4) and `spouse_tax_adjustment_worksheet` (line 17) compute the printed worksheets; `compute_760` uses
them when birth dates or the spouse's VAGI are entered, and otherwise takes the typed amount. The booklet STA example (combined $47,000; $35,000 and $12,000) gives $220.
Schedule ADJ, the low-income or earned income credit and Schedule OSC come from `state_va_schedules`.
Entered, not computed: the ADJ amounts by code, itemized deductions from Schedule A, Schedule CR and VAC totals.
  Lines 19-36 (payments, credits, refund or amount owed): line 26 = lines 19a through 25;
  line 27 = 18 - 26 when 26 < 18, else 0; line 28 = 26 - 18 when 18 < 26, else 0;
  line 34 = lines 29 through 33; line 35 amount owed and line 36 refund follow the printed
  if/or wording: when line 27 is positive, 35 = 27 + 34; otherwise when 28 > 34, 36 = 28 - 34,
  else 35 = 34 - 28. Line 29, 30 and 31 are paid out of line 28, so together they cannot exceed 28.
  Line 19b is refused unless filing status is 2 (joint). Line 32 is the entered Schedule ADJ line 21.
Not built: the Tax Table lookup (the schedule is used, which the form allows only for income not covered by the table: see KNOWN_ISSUES), Schedules A, CR and VAC, the separate-VAGI worksheet, direct deposit fields.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_va_schedules import (
    ADDITIONS, CLAIMS, DEDUCTIONS, SUBTRACTIONS, adjustments, birthday, family_credit, other_state_credit as schedule_osc)
from .diagnostics import refuse

ZERO = Decimal("0.00")
STANDARD = {1: Decimal("8750"), 2: Decimal("17500"), 3: Decimal("8750")}
PERSONAL = Decimal("930")
AGE_BLIND = Decimal("800")


STATUSES = (1, 2, 3)
ENTRY_TABLES = {"additions": ADDITIONS, "schedule_adj_subtractions": SUBTRACTIONS, "schedule_adj_deductions": DEDUCTIONS,
                "other_states": CLAIMS}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 1: federal AGI", "additions": "Schedule ADJ lines 1-2c: additions",
    "age_deduction": "Line 4: age deduction, when birth dates are not entered", "birth_date": "Your birth date, for line 4",
    "spouse_birth_date": "Spouse's birth date, when claiming line 4", "combined_federal_agi": "Filing separately: AGI of both spouses",
    "social_security_subtraction": "Line 5: taxable social security", "state_refund_subtraction": "Line 6: state tax refund",
    "schedule_adj_subtractions": "Schedule ADJ lines 4-6d: subtractions", "itemized_deductions": "Line 10: itemized deductions",
    "schedule_adj_deductions": "Schedule ADJ lines 8a-8c: deductions", "spouse_vagi": "Line 17: spouse's Virginia AGI",
    "spouse_age_blind_boxes": "Age 65 and blind boxes that are the spouse's", "earned_income": "Earned income, if a dependent filer",
    "family_vagi": "Schedule ADJ line 10: family Virginia AGI", "family_size": "Schedule ADJ line 11: people in the family",
    "federal_eic": "Schedule ADJ line 14: federal earned income credit", "other_states": "Schedule OSC: tax paid to other states",
}


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def tax_rate_schedule(taxable_income):
    require_state_package("VA")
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
        raise refuse('State VA Form760', 'n/a', f"Virginia Form 760 {label} cannot be negative.", f"Virginia Form 760 {label} cannot be negative.")
    return m


def compute_760(*, filing_status, federal_agi, additions="0", age_deduction="0", social_security_subtraction="0",
                state_refund_subtraction="0", schedule_adj_subtractions="0", itemized_deductions=None,
                schedule_adj_deductions="0", personal_exemptions=1, age_blind_boxes=0, low_income_credit_claimed=False,
                spouse_tax_adjustment="0", dependent_filer=False, below_filing_threshold=False,
                line19a_va_withholding="0", line19b_spouse_va_withholding="0", line20_estimated_payments="0",
                line21_prior_year_overpayment="0", line22_extension_payments="0", line23_low_income_or_eic_credit="0",
                line24_other_state_credit="0", line25_schedule_cr_credit="0", line29_credit_next_year="0",
                line30_commonwealth_savers_contribution="0", line31_other_voluntary_contribution="0",
                line32_penalty_interest="0", line33_consumer_use_tax="0",
                birth_date=None, spouse_birth_date=None, combined_federal_agi=None, spouse_vagi=None,
                spouse_age_blind_boxes=0, earned_income=None, family_vagi=None, family_size=0, federal_eic="0",
                other_states=None, part_year_or_nonresident=False, reviewed=False):
    require_state_package("VA")
    if not reviewed:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 input must be reviewed.", "Virginia Form 760 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 part-year and nonresident returns (760PY/763) are not supported.", "Virginia Form 760 part-year and nonresident returns (760PY/763) are not supported.")
    if filing_status not in STANDARD:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 filing status must be 1, 2 or 3.", "Virginia Form 760 filing status must be 1, 2 or 3.")
    if dependent_filer and earned_income is None:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 standard deduction for a filer claimed as a dependent is limited by earned income; enter it.", "Virginia Form 760 standard deduction for a filer claimed as a dependent is limited by earned income; enter it.")
    for n, label in ((personal_exemptions, "personal exemptions"), (age_blind_boxes, "65-or-older/blind boxes")):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise refuse('State VA Form760', 'n/a', f"Virginia Form 760 {label} must be a non-negative whole number.", f"Virginia Form 760 {label} must be a non-negative whole number.")
    if age_blind_boxes and low_income_credit_claimed:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 cannot claim 65-or-older or blind exemptions with the Credit for Low-Income Individuals.", "Virginia Form 760 cannot claim 65-or-older or blind exemptions with the Credit for Low-Income Individuals.")
    l1 = money(federal_agi)
    adj, prefix = {}, "Virginia Form 760"
    l2, l7, l13 = adjustments(prefix, additions, schedule_adj_subtractions, schedule_adj_deductions, adj)
    l4, l5, l6 = _a("age deduction", age_deduction), _a("line 5", social_security_subtraction), _a("line 6", state_refund_subtraction)
    ages = {}
    if birth_date is not None:
        if l4:
            raise refuse('State VA Form760', '4', "Virginia Form 760 line 4: enter birth dates or the amount, not both.", "Virginia Form 760 line 4: enter birth dates or the amount, not both.")
        if filing_status == 3 and combined_federal_agi is None:
            raise refuse('State VA Form760', '4', "Virginia Form 760 line 4 on a separate return needs the AGI of both spouses.", "Virginia Form 760 line 4 on a separate return needs the AGI of both spouses.")
        ages = age_deduction_worksheet(
            filing_status=filing_status, federal_agi=combined_federal_agi if filing_status == 3 else federal_agi,
            birth_date=birthday(prefix, birth_date), spouse_birth_date=birthday(prefix, spouse_birth_date),
            spouse_claims=spouse_birth_date is not None, conformity_addition=str(adj.get("2a", 0)),
            conformity_subtraction=str(adj.get("6a", 0)), taxable_social_security=str(l5),
            disability_subtraction_claimed=bool(adj.get("5a") or adj.get("5b")), reviewed=True)
        l4 = ages["line4"]
    l17 = _a("line 17", spouse_tax_adjustment)
    l3 = l1 + l2
    l8 = l4 + l5 + l6 + l7
    l9 = l3 - l8
    if itemized_deductions is None:
        l10, l11 = ZERO, STANDARD[filing_status]
        if dependent_filer:
            l11 = min(l11, _w(_a("earned income", earned_income)))
    else:
        l10, l11 = _a("itemized deductions", itemized_deductions), ZERO
    l12 = Decimal(personal_exemptions) * PERSONAL + Decimal(age_blind_boxes) * AGE_BLIND
    l14 = l10 + l11 + l12 + l13
    l15 = max(ZERO, l9 - l14)
    below = below_filing_threshold or l9 < (23900 if filing_status == 2 else 11950)
    l16 = Decimal(0) if below else tax_rate_schedule(_w(l15))
    if spouse_vagi is not None:
        if l17:
            raise refuse('State VA Form760', '17', "Virginia Form 760 line 17: enter the spouse's VAGI or the amount, not both.", "Virginia Form 760 line 17: enter the spouse's VAGI or the amount, not both.")
        l17 = min(l16, spouse_tax_adjustment_worksheet(
            filing_status=filing_status, your_vagi=str(l9 - money(spouse_vagi)), spouse_vagi=spouse_vagi, taxable_income=str(_w(l15)),
            your_age_blind_boxes=age_blind_boxes - spouse_age_blind_boxes, spouse_age_blind_boxes=spouse_age_blind_boxes, reviewed=True))
    if l17 > l16:
        raise refuse('State VA Form760', '16', "Virginia Form 760 spouse tax adjustment cannot exceed line 16.", "Virginia Form 760 spouse tax adjustment cannot exceed line 16.")
    l18 = l16 - l17
    l19a = _a("line 19a Virginia withholding", line19a_va_withholding)
    l19b = _a("line 19b spouse's Virginia withholding", line19b_spouse_va_withholding)
    if l19b and filing_status != 2:
        raise refuse('State VA Form760', '19b', "Virginia Form 760 line 19b spouse's withholding is allowed only for filing status 2 (joint).", "Virginia Form 760 line 19b spouse's withholding is allowed only for filing status 2 (joint).")
    l20 = _a("line 20 estimated payments", line20_estimated_payments)
    l21 = _a("line 21 prior-year overpayment applied", line21_prior_year_overpayment)
    l22 = _a("line 22 extension payments", line22_extension_payments)
    l23 = _a("line 23 low-income or EIC credit", line23_low_income_or_eic_credit)
    l24 = _a("line 24 credit for tax paid to another state", line24_other_state_credit)
    osc = {}
    if other_states:
        if l24:
            raise refuse('State VA Form760', '24', "Virginia Form 760 line 24: enter the states (Schedule OSC) or the amount, not both.", "Virginia Form 760 line 24: enter the states (Schedule OSC) or the amount, not both.")
        osc = schedule_osc(prefix, "760", other_states, _w(l15), l18)
        l24 = osc["21"]
    if family_vagi is not None or money(federal_eic):
        if l23:
            raise refuse('State VA Form760', '23', "Virginia Form 760 line 23: enter the Schedule ADJ amounts or the credit, not both.", "Virginia Form 760 line 23: enter the Schedule ADJ amounts or the credit, not both.")
        l23 = family_credit(prefix, "760", adj, family_income=family_vagi, family_size=family_size, exemptions=personal_exemptions,
                            federal_eic=federal_eic, tax=l18 - l24, disqualified=bool(l4 or age_blind_boxes or dependent_filer))
    l25 = _a("line 25 Schedule CR credit", line25_schedule_cr_credit)
    l26 = l19a + l19b + l20 + l21 + l22 + l23 + l24 + l25
    l27 = l18 - l26 if l26 < l18 else ZERO
    l28 = l26 - l18 if l18 < l26 else ZERO
    l29 = _a("line 29 credit to next year's estimated tax", line29_credit_next_year)
    l30 = _a("line 30 Commonwealth Savers contribution", line30_commonwealth_savers_contribution)
    l31 = _a("line 31 other voluntary contribution", line31_other_voluntary_contribution)
    if l29 + l30 + l31 > l28:
        raise refuse('State VA Form760', '29', "Virginia Form 760 lines 29-31 paid out of the overpayment cannot exceed line 28.", "Virginia Form 760 lines 29-31 paid out of the overpayment cannot exceed line 28.")
    l32 = _a("line 32 penalty and interest", line32_penalty_interest)
    l33 = _a("line 33 consumer's use tax", line33_consumer_use_tax)
    l34 = l29 + l30 + l31 + l32 + l33
    l35 = ZERO
    l36 = ZERO
    if l27 > 0:
        l35 = l27 + l34
    elif l28 > l34:
        l36 = l28 - l34
    else:
        l35 = l34 - l28
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    extra = {"line4-you": ages["you"], "line4-spouse": ages["spouse"]} if ages else {}
    if spouse_vagi is not None:
        extra["line17-vagi"] = f(money(spouse_vagi))
    if l32:
        adj["21"] = f(l32)
    return {**extra, "schedule_adj": adj, "schedule_osc": osc, "line1": f(l1), "line2": f(l2), "line4": f(l4), "line5": f(l5),
            "line6": f(l6), "line7": f(l7), "line10": f(l10), "line13": f(l13), "line17": f(l17), "line3": f(l3), "line8": f(l8), "line9": f(l9), "line11": f(l11), "line12": f(l12), "line14": f(l14),
            "line15": f(l15), "line16": f(l16), "line18": f(l18), "line19a": f(l19a), "line19b": f(l19b),
            "line20": f(l20), "line21": f(l21), "line22": f(l22), "line23": f(l23), "line24": f(l24),
            "line25": f(l25), "line26": f(l26), "line27": f(l27), "line28": f(l28), "line29": f(l29),
            "line30": f(l30), "line31": f(l31), "line32": f(l32), "line33": f(l33), "line34": f(l34),
            "line35": f(l35), "line36": f(l36)}


# Age deduction: 2025 instructions, "Line 4 Age Deduction" and the Age 65 and Older Deduction Worksheet (pages 9-11).
AGE_FULL_BORN_THROUGH = date(1939, 1, 1)
AGE_INCOME_BORN_THROUGH = date(1961, 1, 1)


def _birth(label, v):
    if v is None:
        return None
    if type(v) is not date:
        raise refuse('State VA Form760', '4', f"Virginia Form 760 line 4 {label} must be a date.", f"Virginia Form 760 line 4 {label} must be a date.")
    return v


def age_deduction_worksheet(*, filing_status, federal_agi, birth_date, spouse_birth_date=None, spouse_claims=False,
                            conformity_addition="0", conformity_subtraction="0", taxable_social_security="0",
                            disability_subtraction_claimed=False, low_income_or_eic_credit_claimed=False, reviewed=False):
    """Line 4. Married filers (status 2 or 3) enter combined federal AGI, conformity amounts and benefits of both spouses.

    `spouse_claims` means the spouse claims an age deduction on a Virginia return. Returns 'you', 'spouse' and
    'line4' (both on a joint return, otherwise 'you' only).
    """
    require_state_package("VA")
    if not reviewed:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 age deduction input must be reviewed.", "Virginia Form 760 age deduction input must be reviewed.")
    if filing_status not in STANDARD:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 filing status must be 1, 2 or 3.", "Virginia Form 760 filing status must be 1, 2 or 3.")
    married = filing_status != 1
    if low_income_or_eic_credit_claimed:
        raise refuse('State VA Form760', '4', "Virginia Form 760 line 4 age deduction cannot be claimed with the low-income or earned income credit.", "Virginia Form 760 line 4 age deduction cannot be claimed with the low-income or earned income credit.")
    if disability_subtraction_claimed:
        raise refuse('State VA Form760', '4', "Virginia Form 760 line 4 age deduction with a disability income subtraction is not supported.", "Virginia Form 760 line 4 age deduction with a disability income subtraction is not supported.")
    if spouse_claims and (not married or spouse_birth_date is None):
        raise refuse('State VA Form760', '4', "Virginia Form 760 line 4 a spouse claim needs a married filing status and the spouse's birth date.", "Virginia Form 760 line 4 a spouse claim needs a married filing status and the spouse's birth date.")
    born = [_birth("birth date", birth_date), _birth("spouse birth date", spouse_birth_date) if spouse_claims else None]
    if born[0] is None:
        raise refuse('State VA Form760', '4', "Virginia Form 760 line 4 needs the taxpayer's birth date.", "Virginia Form 760 line 4 needs the taxpayer's birth date.")
    amounts = [ZERO, ZERO]
    income_based = [i for i, b in enumerate(born) if b is not None and AGE_FULL_BORN_THROUGH < b <= AGE_INCOME_BORN_THROUGH]
    for i, b in enumerate(born):
        if b is not None and b <= AGE_FULL_BORN_THROUGH:
            amounts[i] = Decimal(12000)
    if income_based:
        afagi = (money(federal_agi) + _a("conformity addition", conformity_addition)
                 - _a("conformity subtraction", conformity_subtraction) - _a("social security benefits", taxable_social_security))
        excess = max(ZERO, _w(afagi) - Decimal(75000 if married else 50000))
        total = max(ZERO, Decimal(12000) * len(income_based) - excess)
        for i in income_based:
            amounts[i] = _w(total / len(income_based))
    you, spouse = (x.quantize(Decimal("0.00")) for x in amounts)
    return {"you": you, "spouse": spouse, "line4": you + spouse if filing_status == 2 else you}


def spouse_tax_adjustment_worksheet(*, filing_status, your_vagi, spouse_vagi, taxable_income, your_age_blind_boxes=0,
                                    spouse_age_blind_boxes=0, reviewed=False):
    """Line 17: Spouse Tax Adjustment Worksheet (instructions page 12), using the line 16 rate schedule."""
    require_state_package("VA")
    if not reviewed:
        raise refuse('State VA Form760', 'n/a', "Virginia Form 760 spouse tax adjustment input must be reviewed.", "Virginia Form 760 spouse tax adjustment input must be reviewed.")
    if filing_status != 2:
        raise refuse('State VA Form760', '17', "Virginia Form 760 line 17 spouse tax adjustment is for filing status 2 (joint) only.", "Virginia Form 760 line 17 spouse tax adjustment is for filing status 2 (joint) only.")
    for n in (your_age_blind_boxes, spouse_age_blind_boxes):
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 2:
            raise refuse('State VA Form760', '17', "Virginia Form 760 line 17 age and blind boxes per spouse must be 0, 1 or 2.", "Virginia Form 760 line 17 age and blind boxes per spouse must be 0, 1 or 2.")
    line3 = [_w(money(v)) - (n * AGE_BLIND + PERSONAL) for v, n in
             ((your_vagi, your_age_blind_boxes), (spouse_vagi, spouse_age_blind_boxes))]
    l4 = _w(_a("line 15 taxable income", taxable_income))
    zero = Decimal("0.00")
    if min(line3) <= 0 or l4 <= 3000:
        return zero
    l5 = min(line3)
    if l5 > 17000 and l4 > 34000:
        return Decimal("259.00")
    l6 = max(Decimal(0), l4 - l5)
    l7 = _w(l4 / 2)
    l10 = tax_rate_schedule(min(l5, l7)) + tax_rate_schedule(max(l6, l7))
    l12 = tax_rate_schedule(l4) - l10
    return min(Decimal(259), max(Decimal(0), l12)).quantize(Decimal("0.00"))
