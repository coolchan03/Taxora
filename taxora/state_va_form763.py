"""Virginia 2025 Form 763 (nonresident): lines 1-36.

Sources (pinned in data/va-2025-sources-sha256.json): 2025 Form 763 (Rev. 04/26) and the 2025 Form 763 instructions.
  3 = 1 + 2; 8 = 4 + 5 + 6 + 7; 9 = 3 - 8; 15 = 9 - (10 or 11) - 12 - 13; 16 = Nonresident Allocation Percentage Table
  line 14 Column B / Column A, as a percentage to one decimal place, from 0% to 100%; 17 = 15 x 16; 18 = tax on line 17.
  Line 18 uses the Virginia tax rate schedule (the same owner decision as state_va_form760: the schedule, not the Tax
  Table, at all incomes). Line 12 is $930 per exemption and $800 per 65-or-older or blind box; line 11 is $8,750, or
  $17,500 for filing status 2. Whole dollars, 50 cents and over rounds up.
  Line 9 below $11,950 ($23,900 joint) sets the tax to zero.
Refused: unreviewed input, filing status outside 1-4, a dependent filer without earned income entered, negative amounts, Column A of zero or less,
line 19b except on a joint return, lines 29-31 above the line 28 overpayment.
Schedule 763 ADJ and Schedule OSC come from `state_va_schedules`.
Entered, not computed: the ADJ amounts by code, Schedule A, the Schedule CR and VAC totals.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import detail, form_lines, ZERO, count, gate_inputs, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_va_form760 import age_deduction_worksheet, tax_rate_schedule
from taxora.state_va_schedules import (
    ADDITIONS, CLAIMS, DEDUCTIONS, SUBTRACTIONS, adjustments, birthday, family_credit, other_state_credit as schedule_osc)
from .diagnostics import refuse

_P = "Virginia Form 763"
ENTRY_CHOICES = {"filing_status_code": ("1", "2", "3", "4")}
_ALLOCATION = ("1 Wages; 2 Interest; 3 Dividends; 4 Alimony received; 5 Business income (loss); 6 Capital gain (loss); "
               "7 Other gains (losses); {}9 Rents, royalties, partnerships, S corporations; 10 Farm income (loss); 11 Other income; "
               "{}13 Lump-sum and accumulation distributions")
ENTRY_TABLES = {
    "all_source_income": form_lines(_ALLOCATION.format("8 Taxable pensions and IRAs; ", "12 Interest on other states' obligations; ")),
    "virginia_source_income": form_lines(_ALLOCATION.format("", "")),
    "additions": ADDITIONS, "schedule_adj_subtractions": SUBTRACTIONS, "schedule_adj_deductions": DEDUCTIONS, "other_states": CLAIMS,
}
ENTRY_CAPTIONS = {
    "filing_status_code": "Filing status: 1 single, 2 joint, 3 married, spouse has no income, 4 married filing separately",
    "all_source_income": "Allocation column A: all sources", "virginia_source_income": "Allocation column B: Virginia sources",
    "additions": "Schedule 763 ADJ lines 1-2c: additions", "age_deduction": "Line 4: age deduction, when birth dates are not entered",
    "schedule_adj_subtractions": "Schedule 763 ADJ lines 4-6d: subtractions", "birth_date": "Your birth date, for line 4",
    "schedule_adj_deductions": "Schedule 763 ADJ lines 8a-8c: deductions", "other_states": "Schedule OSC (AZ, CA, DC and OR residents)",
    "combined_federal_agi": "Filing separately: AGI of both spouses", "family_income": "763 ADJ line 10: family guideline income",
    "family_size": "763 ADJ line 11: people in the family", "federal_eic": "763 ADJ line 14: federal earned income credit",
    "earned_income": "Earned income, if a dependent filer",
}
_STANDARD = {1: 8750, 2: 17500, 3: 8750, 4: 8750}


def _column(value, column, out):
    """The allocation table total: typed, or the sum of its lines, which may be losses."""
    if not isinstance(value, dict):
        return signed(value)
    allowed = tuple(str(i) for i in range(1, 14) if column == "a" or i not in (8, 12))
    return detail(_P, "allocation column " + column.upper(), value, allowed, out, column, negative=allowed)


def compute_763(*, filing_status_code, federal_agi, all_source_income, virginia_source_income, additions="0",
                age_deduction="0", social_security_subtraction="0", state_refund_subtraction="0",
                schedule_adj_subtractions="0", itemized_deductions=None, schedule_adj_deductions="0",
                personal_exemptions=1, age_blind_boxes=0, dependent_filer=False, withholding="0",
                spouse_withholding="0", estimated_payments="0", prior_year_overpayment="0", extension_payments="0",
                low_income_or_eic_credit="0", other_state_credit="0", schedule_cr_credit="0", credit_next_year="0",
                commonwealth_savers="0", other_contributions="0", penalty_interest="0", use_tax="0",
                birth_date=None, spouse_birth_date=None, combined_federal_agi=None, earned_income=None, family_income=None,
                family_size=0, federal_eic="0", other_states=None, reviewed=False):
    require_state_package("VA")
    gate_inputs(_P, reviewed, False)
    if str(filing_status_code) not in ENTRY_CHOICES["filing_status_code"]:
        raise refuse('State VA Form763', 'n/a', f"{_P} filing status must be 1, 2, 3 or 4.", f"{_P} filing status must be 1, 2, 3 or 4.")
    filing_status = int(filing_status_code)
    if dependent_filer and earned_income is None:
        raise refuse('State VA Form763', 'n/a', f"{_P} a filer claimed as a dependent needs earned income entered.", f"{_P} a filer claimed as a dependent needs earned income entered.")
    exemptions = count(_P, "line 12 exemptions", personal_exemptions)
    boxes = count(_P, "line 12 age and blind boxes", age_blind_boxes, 4)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    adj = {}
    adds, less, deductions = adjustments(_P, additions, schedule_adj_subtractions, schedule_adj_deductions, adj)
    l = {"1": signed(federal_agi), "2": adds}
    l["3"] = l["1"] + l["2"]
    l["4"], l["5"] = n("4", age_deduction), n("5", social_security_subtraction)
    if birth_date is not None:
        if l["4"]:
            raise refuse('State VA Form763', '4', f"{_P} line 4: enter birth dates or the amount, not both.", f"{_P} line 4: enter birth dates or the amount, not both.")
        if filing_status == 4 and combined_federal_agi is None:
            raise refuse('State VA Form763', '4', f"{_P} line 4 on a separate return needs the AGI of both spouses.", f"{_P} line 4 on a separate return needs the AGI of both spouses.")
        ages = age_deduction_worksheet(
            filing_status={1: 1, 2: 2, 3: 3, 4: 3}[filing_status], birth_date=birthday(_P, birth_date),
            federal_agi=combined_federal_agi if filing_status == 4 else federal_agi,
            spouse_birth_date=birthday(_P, spouse_birth_date), spouse_claims=spouse_birth_date is not None,
            conformity_addition=str(adj.get("2a", 0)), conformity_subtraction=str(adj.get("6a", 0)),
            taxable_social_security=str(l["5"]), disability_subtraction_claimed=bool(adj.get("5a") or adj.get("5b")), reviewed=True)
        l["4a"], l["4b"] = whole(ages["you"]), whole(ages["line4"] - ages["you"])
        l["4"] = l["4a"] + l["4b"]
    else:
        l["4a"] = l["4"]
    l["6"], l["7"] = n("6", state_refund_subtraction), less
    l["8"] = l["4"] + l["5"] + l["6"] + l["7"]
    l["9"] = l["3"] - l["8"]
    if itemized_deductions is None:
        l["10"], l["11"] = ZERO, Decimal(_STANDARD[filing_status])
        if dependent_filer:
            l["11"] = min(l["11"], n("11 earned income", earned_income))
    else:
        l["10"], l["11"] = n("10", itemized_deductions), ZERO
    l["12"] = Decimal(930 * exemptions + 800 * boxes)
    l["13"] = deductions
    l["14"] = l["10"] + l["11"] + l["12"] + l["13"]
    l["15"] = max(ZERO, l["9"] - l["14"])
    allocation = {}
    everything, virginia = (_column(v, c, allocation) for v, c in ((all_source_income, "a"), (virginia_source_income, "b")))
    if everything <= 0:
        raise refuse('State VA Form763', 'n/a', f"{_P} allocation table Column A total must be more than zero.", f"{_P} allocation table Column A total must be more than zero.")
    allocation.update({"14a": everything, "14b": virginia})
    percent = (virginia / everything * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    l["16"] = min(Decimal("100.0"), max(Decimal("0.0"), percent))
    allocation["15"] = l["16"]
    l["17"] = whole(l["15"] * l["16"] / 100)
    l["18"] = ZERO if l["9"] < (23900 if filing_status == 2 else 11950) else tax_rate_schedule(l["17"])
    l["19a"], l["19b"] = n("19a", withholding), n("19b", spouse_withholding)
    if l["19b"] and filing_status != 2:
        raise refuse('State VA Form763', '19b', f"{_P} line 19b is allowed only for filing status 2 (joint).", f"{_P} line 19b is allowed only for filing status 2 (joint).")
    for line, value in (("20", estimated_payments), ("21", prior_year_overpayment), ("22", extension_payments),
                        ("23", low_income_or_eic_credit), ("24", other_state_credit), ("25", schedule_cr_credit),
                        ("29", credit_next_year), ("30", commonwealth_savers), ("31", other_contributions),
                        ("32", penalty_interest), ("33", use_tax)):
        l[line] = n(line, value)
    osc = {}
    if other_states:
        if l["24"]:
            raise refuse('State VA Form763', '24', f"{_P} line 24: enter the states (Schedule OSC) or the amount, not both.", f"{_P} line 24: enter the states (Schedule OSC) or the amount, not both.")
        osc = schedule_osc(_P, "763", other_states, l["17"], l["18"])
        l["24"] = osc["21"]
    if family_income is not None or n("federal EIC", federal_eic):
        if l["23"]:
            raise refuse('State VA Form763', '23', f"{_P} line 23: enter the Schedule 763 ADJ amounts or the credit, not both.", f"{_P} line 23: enter the Schedule 763 ADJ amounts or the credit, not both.")
        l["23"] = family_credit(_P, "763", adj, family_income=family_income, family_size=family_size, exemptions=exemptions,
                                federal_eic=federal_eic, tax=l["18"] - l["24"], disqualified=bool(l["4"] or boxes or dependent_filer))
    if l["32"]:
        adj["21"] = l["32"]
    l["26"] = sum((l[k] for k in ("19a", "19b", "20", "21", "22", "23", "24", "25")), ZERO)
    l["27"], l["28"] = max(ZERO, l["18"] - l["26"]), max(ZERO, l["26"] - l["18"])
    if l["29"] + l["30"] + l["31"] > l["28"]:
        raise refuse('State VA Form763', '29', f"{_P} lines 29-31 cannot exceed the line 28 overpayment.", f"{_P} lines 29-31 cannot exceed the line 28 overpayment.")
    l["34"] = l["29"] + l["30"] + l["31"] + l["32"] + l["33"]
    net = l["28"] - l["27"] - l["34"]
    l["36"], l["35"] = max(ZERO, net), max(ZERO, -net)
    l.update({"alloc-" + k: v for k, v in allocation.items()}, schedule_adj=adj, schedule_osc=osc)
    return l
