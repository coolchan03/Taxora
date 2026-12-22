"""Virginia 2025 Form 763 (nonresident): lines 1-36.

Sources (pinned in data/va-2025-sources-sha256.json): 2025 Form 763 (Rev. 04/26) and the 2025 Form 763 instructions.
  3 = 1 + 2; 8 = 4 + 5 + 6 + 7; 9 = 3 - 8; 15 = 9 - (10 or 11) - 12 - 13; 16 = Nonresident Allocation Percentage Table
  line 14 Column B / Column A, as a percentage to one decimal place, from 0% to 100%; 17 = 15 x 16; 18 = tax on line 17.
  Line 18 uses the Virginia tax rate schedule (the same owner decision as state_va_form760: the schedule, not the Tax
  Table, at all incomes). Line 12 is $930 per exemption and $800 per 65-or-older or blind box; line 11 is $8,750, or
  $17,500 for filing status 2. Whole dollars, 50 cents and over rounds up.
Refused: unreviewed input, filing status outside 1-4, a dependent filer, negative amounts, Column A of zero or less,
line 19b except on a joint return, lines 29-31 above the line 28 overpayment.
Entered, not computed: Schedule 763 ADJ (lines 2, 7, 13, 23, 32), Schedule A, the age deduction (see
state_va_form760.age_deduction_worksheet), Column A and B totals, credits.
Not built: Form 760PY (part-year residents), Schedules CR, OSC and VAC.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_va_form760 import tax_rate_schedule

_P = "Virginia Form 763"
_STANDARD = {1: 8750, 2: 17500, 3: 8750, 4: 8750}


def compute_763(*, filing_status, federal_agi, all_source_income, virginia_source_income, additions="0",
                age_deduction="0", social_security_subtraction="0", state_refund_subtraction="0",
                schedule_adj_subtractions="0", itemized_deductions=None, schedule_adj_deductions="0",
                personal_exemptions=1, age_blind_boxes=0, dependent_filer=False, withholding="0",
                spouse_withholding="0", estimated_payments="0", prior_year_overpayment="0", extension_payments="0",
                low_income_or_eic_credit="0", other_state_credit="0", schedule_cr_credit="0", credit_next_year="0",
                commonwealth_savers="0", other_contributions="0", penalty_interest="0", use_tax="0", reviewed=False):
    require_state_package("VA")
    gate_inputs(_P, reviewed, False)
    if filing_status not in _STANDARD:
        raise ValueError(f"{_P} filing status must be 1, 2, 3 or 4.")
    if dependent_filer:
        raise ValueError(f"{_P} a filer claimed as a dependent is not supported.")
    exemptions = count(_P, "line 12 exemptions", personal_exemptions)
    boxes = count(_P, "line 12 age and blind boxes", age_blind_boxes, 4)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1": signed(federal_agi), "2": n("2", additions)}
    l["3"] = l["1"] + l["2"]
    l["4"], l["5"] = n("4", age_deduction), n("5", social_security_subtraction)
    l["6"], l["7"] = n("6", state_refund_subtraction), n("7", schedule_adj_subtractions)
    l["8"] = l["4"] + l["5"] + l["6"] + l["7"]
    l["9"] = l["3"] - l["8"]
    if itemized_deductions is None:
        l["10"], l["11"] = ZERO, Decimal(_STANDARD[filing_status])
    else:
        l["10"], l["11"] = n("10", itemized_deductions), ZERO
    l["12"] = Decimal(930 * exemptions + 800 * boxes)
    l["13"] = n("13", schedule_adj_deductions)
    l["14"] = l["10"] + l["11"] + l["12"] + l["13"]
    l["15"] = max(ZERO, l["9"] - l["14"])
    everything, virginia = signed(all_source_income), signed(virginia_source_income)
    if everything <= 0:
        raise ValueError(f"{_P} allocation table Column A total must be more than zero.")
    percent = (virginia / everything * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    l["16"] = min(Decimal("100.0"), max(Decimal("0.0"), percent))
    l["17"] = whole(l["15"] * l["16"] / 100)
    l["18"] = tax_rate_schedule(l["17"])
    l["19a"], l["19b"] = n("19a", withholding), n("19b", spouse_withholding)
    if l["19b"] and filing_status != 2:
        raise ValueError(f"{_P} line 19b is allowed only for filing status 2 (joint).")
    for line, value in (("20", estimated_payments), ("21", prior_year_overpayment), ("22", extension_payments),
                        ("23", low_income_or_eic_credit), ("24", other_state_credit), ("25", schedule_cr_credit),
                        ("29", credit_next_year), ("30", commonwealth_savers), ("31", other_contributions),
                        ("32", penalty_interest), ("33", use_tax)):
        l[line] = n(line, value)
    l["26"] = sum((l[k] for k in ("19a", "19b", "20", "21", "22", "23", "24", "25")), ZERO)
    l["27"], l["28"] = max(ZERO, l["18"] - l["26"]), max(ZERO, l["26"] - l["18"])
    if l["29"] + l["30"] + l["31"] > l["28"]:
        raise ValueError(f"{_P} lines 29-31 cannot exceed the line 28 overpayment.")
    l["34"] = l["29"] + l["30"] + l["31"] + l["32"] + l["33"]
    net = l["28"] - l["27"] - l["34"]
    l["36"], l["35"] = max(ZERO, net), max(ZERO, -net)
    return l
