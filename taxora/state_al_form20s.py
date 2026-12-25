"""Alabama Form 20S (2025), S Corporation return: page 1 lines 1-37 and Schedule A (lines 1-13).

Sources (pinned): Alabama Department of Revenue 25f20s.pdf, data/al-2025-sources-sha256.json (the form's own "add/subtract" lines).
  1c = 1a - 1b; 3 = 1c - 2; 6 = 3 + 4 + 5; 21 = sum of lines 7 through 20; 22 = 6 - 21 (federal ordinary business income);
  23 = Schedule A line 13; 24 = 22 + 23; 25 = net nonbusiness (income) loss - everywhere (income entered negative);
  26 = 24 + 25; 27 = apportionment factor (Schedule C line 9, entered, 0 to 1); 28 = 26 x 27 (cent, half up); 29 = Schedule B line 1d
  column F (entered); 30 = small business health insurance premium deduction (entered, negative amounts reduce); 31 = 28 + 29 + 30;
  32 = tax due on excess net passive income, LIFO recapture or built-in gains (entered); 33 = nonrefundable credits (Schedule PC Part W
  line 4, entered); 34 = 32 - 33, not below zero; 35e = 35a + 35b + 35c + 35d; 36c = 36a + 36b; 37 = 34 - 35e + 36c (negative is a refund).
  Schedule A: line 6 = sum of lines 1-5; line 12 = sum of lines 7-11; line 13 = 6 - 12.
Refused (ValueError): an apportionment factor outside 0..1; negative values on payment and credit lines; nonrefundable credits above line 32
(the credit can't create a refund here); an unreviewed input; a factor given without Schedule C support flag.
Entered, not computed: all federal income and deduction lines (copied from the federal 1120-S), Schedule B, Schedule C, Schedule PC credits.
Not built: Schedules B, C, PC, PAB, composite return and nonresident shareholder withholding, Form 2220AL penalty, the instruction booklet rules.
Note: Alabama S corporations generally pay no entity income tax; line 32 carries only the special taxes listed on the form.
"""
from decimal import Decimal

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        raise refuse('State AL Form20S', 'n/a', f"Alabama Form 20S {label} cannot be negative.", f"Alabama Form 20S {label} cannot be negative.")
    return m


def schedule_a(*, additions, deductions):
    """additions: five amounts (lines 1-5); deductions: five amounts (lines 7-11)."""
    require_state_package("AL")
    if len(additions) != 5 or len(deductions) != 5:
        raise refuse('State AL Form20S', 'n/a', "Alabama Form 20S Schedule A needs five addition lines and five deduction lines.", "Alabama Form 20S Schedule A needs five addition lines and five deduction lines.")
    l6 = sum((_a("addition", x) for x in additions), ZERO)
    l12 = sum((_a("deduction", x) for x in deductions), ZERO)
    return {"line6": l6, "line12": l12, "line13": l6 - l12}


def form20s(*, gross_receipts, returns_allowances, cost_of_goods_sold, form4797_gain, other_income, deductions_7_20,
            schedule_a_line13, nonbusiness_everywhere, apportionment_factor, nonbusiness_alabama, health_insurance_deduction,
            special_tax_line32, nonrefundable_credits, estimated_payments, extension_payments, prior_payments,
            refundable_credits, credit_to_next_year, penalty_interest, reviewed):
    require_state_package("AL")
    if reviewed is not True:
        raise refuse('State AL Form20S', 'n/a', "Alabama Form 20S requires an explicitly reviewed input set.", "Alabama Form 20S requires an explicitly reviewed input set.")
    l1c = _a("line 1a", gross_receipts) - _a("line 1b", returns_allowances)
    l3 = l1c - _a("line 2", cost_of_goods_sold)
    l6 = l3 + _a("line 4", form4797_gain, True) + _a("line 5", other_income, True)
    l21 = sum((_a("deduction", x) for x in deductions_7_20), ZERO)
    if len(deductions_7_20) != 14:
        raise refuse('State AL Form20S', '7', "Alabama Form 20S needs the 14 deduction lines 7 through 20.", "Alabama Form 20S needs the 14 deduction lines 7 through 20.")
    l22 = l6 - l21
    l24 = l22 + _a("line 23", schedule_a_line13, True)
    l26 = l24 + _a("line 25", nonbusiness_everywhere, True)
    f = Decimal(str(apportionment_factor))
    if not (Decimal(0) <= f <= Decimal(1)):
        raise refuse('State AL Form20S', 'n/a', "Alabama Form 20S apportionment factor must be between 0 and 1.", "Alabama Form 20S apportionment factor must be between 0 and 1.")
    l28 = (l26 * f).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
    l31 = l28 + _a("line 29", nonbusiness_alabama, True) + _a("line 30", health_insurance_deduction, True)
    l32, l33 = _a("line 32", special_tax_line32), _a("line 33", nonrefundable_credits)
    if l33 > l32:
        raise refuse('State AL Form20S', '32', "Alabama Form 20S nonrefundable credits can't exceed the tax on line 32.", "Alabama Form 20S nonrefundable credits can't exceed the tax on line 32.")
    l34 = l32 - l33
    l35e = sum((_a(n, v) for n, v in (("35a", estimated_payments), ("35b", extension_payments), ("35c", prior_payments),
                                       ("35d", refundable_credits))), ZERO)
    l36c = _a("36a", credit_to_next_year) + _a("36b", penalty_interest)
    l37 = l34 - l35e + l36c
    return {"line1c": l1c, "line3": l3, "line6": l6, "line21": l21, "line22": l22, "line24": l24, "line26": l26, "line27": f,
            "line28": l28, "line31": l31, "line34": l34, "line35e": l35e, "line36c": l36c, "line37": l37,
            "refund": max(ZERO, -l37), "amount_due": max(ZERO, l37)}
