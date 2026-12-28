"""Alabama Form 65 (2025), Partnership return: page 1 lines 1-32 (trade or business income through Alabama ordinary income).

Sources (pinned): Alabama Department of Revenue 25f65.pdf, data/al-2025-sources-sha256.json (the form's own arithmetic lines).
  1c = 1a - 1b; 3 = 1c - 2; 8 = 3 + lines 4, 5, 6 and 7 (signed); 16 = 16a - 16b; 22 = sum of lines 9 through 21 (line 16 net of 16b);
  23 = 8 - 22 (federal ordinary business income); 24 = Schedule A line 11 reconciliations (entered, signed); 25 = 23 + 24;
  26 = net nonbusiness (income) loss everywhere (income negative); 27 = 25 + 26; 28 = apportionment factor (0 to 1, from Schedule C line 9,
  entered); 29 = 27 x 28 (cent, half up); 30 = net nonbusiness income (loss) Alabama (Schedule B line 1d column F, entered);
  31 = small business health insurance premium deduction (entered, signed); 32 = 29 + 30 + 31.
Refused (ValueError): an apportionment factor outside 0..1; the wrong number of deduction lines (lines 9-21 are 13 amounts with line 16 given
as 16a and 16b); negative amounts on deduction lines; an unreviewed input.
Entered, not computed: every federal income and deduction line (copied from the federal Form 1065), Schedules A, B, C and PC.
Not built: lines 33 onward (credits on Schedule PC Part W lines 6 and 7, payments), composite return, nonresident partner withholding,
Schedules A, B, C, K-1.
"""
from decimal import Decimal

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        raise refuse('State AL Form65', 'n/a', f"Alabama Form 65 {label} cannot be negative.", f"Alabama Form 65 {label} cannot be negative.")
    return m


def form65(*, gross_receipts, returns_allowances, cost_of_goods_sold, other_partnerships_income, farm_profit, form4797_gain,
           other_income, deductions_9_15, depreciation_16a, depreciation_16b, deductions_17_21, schedule_a_line11,
           nonbusiness_everywhere, apportionment_factor, nonbusiness_alabama, health_insurance_deduction, reviewed):
    """deductions_9_15: seven amounts (lines 9-15); deductions_17_21: five amounts (lines 17-21)."""
    require_state_package("AL")
    if reviewed is not True:
        raise refuse('State AL Form65', 'n/a', "Alabama Form 65 requires an explicitly reviewed input set.", "Alabama Form 65 requires an explicitly reviewed input set.")
    if len(deductions_9_15) != 7 or len(deductions_17_21) != 5:
        raise refuse('State AL Form65', '9', "Alabama Form 65 needs seven amounts for lines 9-15 and five for lines 17-21.", "Alabama Form 65 needs seven amounts for lines 9-15 and five for lines 17-21.")
    l1c = _a("line 1a", gross_receipts) - _a("line 1b", returns_allowances)
    l3 = l1c - _a("line 2", cost_of_goods_sold)
    l8 = l3 + sum((_a(n, v, True) for n, v in (("line 4", other_partnerships_income), ("line 5", farm_profit),
                                                ("line 6", form4797_gain), ("line 7", other_income))), ZERO)
    l16 = _a("line 16a", depreciation_16a) - _a("line 16b", depreciation_16b)
    if l16 < 0:
        raise refuse('State AL Form65', '16b', "Alabama Form 65 line 16b can't exceed line 16a.", "Alabama Form 65 line 16b can't exceed line 16a.")
    l22 = sum((_a("deduction", x) for x in deductions_9_15), ZERO) + l16 + sum((_a("deduction", x) for x in deductions_17_21), ZERO)
    l23 = l8 - l22
    l25 = l23 + _a("line 24", schedule_a_line11, True)
    l27 = l25 + _a("line 26", nonbusiness_everywhere, True)
    f = Decimal(str(apportionment_factor))
    if not (Decimal(0) <= f <= Decimal(1)):
        raise refuse('State AL Form65', 'n/a', "Alabama Form 65 apportionment factor must be between 0 and 1.", "Alabama Form 65 apportionment factor must be between 0 and 1.")
    l29 = (l27 * f).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
    l32 = l29 + _a("line 30", nonbusiness_alabama, True) + _a("line 31", health_insurance_deduction, True)
    return {"line1c": l1c, "line3": l3, "line8": l8, "line16": l16, "line22": l22, "line23": l23, "line25": l25, "line27": l27,
            "line28": f, "line29": l29, "line32": l32}
