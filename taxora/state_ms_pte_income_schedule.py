"""Mississippi 2025 Form 84-122 Net Taxable Income Schedule (pass-through entities), lines 1-35.

Sources (pinned): Form 84-122-25 (Rev. 10/25) `84122258.pdf` and the 2025 PTE instructions (Form 84-100, Rev. 01/26), SHA-256 values in
data/ms-2025-sources-sha256.json.
  line 4 = 1 + 2 - 3; line 10 = 5 through 9; line 17 = 11 through 16; line 18 = line 4 + line 10 - line 17; line 20 = 18 - 19;
  line 22 = line 18 when 100% Mississippi, otherwise line 20 x the Form 84-125 apportionment ratio (entered, 0 to 1);
  line 28 = lines 22 through 26 less line 27.
  Composite (lines 29-32): line 32 = 29 - 30 - 31, not below zero, to Form 84-105 line 5; line 31 is limited to composite income.
  Electing pass-through entity (lines 33-35): line 33 = line 28; line 35 = 33 - 34, not below zero, to Form 84-105 line 5; line 34 is limited to line 33.
  Every printed amount is rounded to the nearest dollar (half up).
Refused (ValueError): multistate direct accounting (needs Form 84-124); a ratio outside 0-1 or missing for a multistate entity; both composite and
electing; a line 31 or 34 above the income it offsets; negative inputs where the form allows only positive amounts; an unreviewed input.
Entered, not computed: federal amounts, every state adjustment, nonbusiness income (Form 84-150), the apportionment ratio (Form 84-125),
Mississippi K-1 income (line 24), composite net income (Form 84-131) and net operating losses (Form 84-155).
Not built: Forms 84-124, 84-125, 84-131, 84-132, 84-150, 84-155.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0")
DOLLAR = Decimal("1")
ADDITIONS = ("5", "6", "7", "8", "9")
DEDUCTIONS = ("11", "12", "14", "15", "16")


def _signed(label, v):
    return money(v if isinstance(v, str) else str(v)).quantize(DOLLAR, rounding=ROUND_HALF_UP)


def _pos(label, v):
    m = _signed(label, v)
    if m < 0:
        raise refuse('State MS Pte Income Schedule', 'n/a', f"Form 84-122 {label} cannot be negative.", f"Form 84-122 {label} cannot be negative.")
    return m


def compute_84_122(*, ordinary_income, schedule_k_income="0", schedule_k_deductions="0", additions=None, deductions=None,
                   flow_through_income_deduction="0", is_100_percent_mississippi, nonbusiness_adjustment="0",
                   apportionment_ratio=None, nonbusiness_allocated="0", mississippi_flow_through_income="0",
                   construction_mineral_income="0", other_adjustments="0", income_exemption="0",
                   filing="none", composite_net_income="0", composite_filing_adjustment="0", composite_nol="0",
                   electing_nol="0", direct_accounting=False, reviewed=False):
    require_state_package("MS")
    if not reviewed:
        raise refuse('State MS Pte Income Schedule', 'n/a', "Form 84-122 input must be reviewed.", "Form 84-122 input must be reviewed.")
    if direct_accounting:
        raise refuse('State MS Pte Income Schedule', 'n/a', "Form 84-122 multistate direct accounting needs Form 84-124; not supported.", "Form 84-122 multistate direct accounting needs Form 84-124; not supported.")
    if filing not in ("none", "composite", "electing"):
        raise refuse('State MS Pte Income Schedule', 'n/a', "Form 84-122 filing must be none, composite or electing.", "Form 84-122 filing must be none, composite or electing.")
    add = {k: _pos(f"line {k}", (additions or {}).get(k, "0")) for k in ADDITIONS}
    ded = {k: _pos(f"line {k}", (deductions or {}).get(k, "0")) for k in DEDUCTIONS}
    extra = set(additions or {}) - set(ADDITIONS)
    extra |= set(deductions or {}) - set(DEDUCTIONS)
    if extra:
        raise refuse('State MS Pte Income Schedule', 'n/a', f"Form 84-122 unknown lines: {sorted(extra)}", f"Form 84-122 unknown lines: {sorted(extra)}")
    l1 = _signed("line 1", ordinary_income)
    l2, l3 = _pos("line 2", schedule_k_income), _pos("line 3", schedule_k_deductions)
    l4 = l1 + l2 - l3
    l10 = sum(add.values(), ZERO)
    l13 = _signed("line 13", flow_through_income_deduction)
    l17 = sum(ded.values(), ZERO) + l13
    l18 = l4 + l10 - l17
    out = {"line4": l4, "line10": l10, "line17": l17, "line18": l18}
    if is_100_percent_mississippi:
        if apportionment_ratio is not None or _signed("line 19", nonbusiness_adjustment) != 0:
            raise refuse('State MS Pte Income Schedule', '19', "Form 84-122: a 100% Mississippi entity skips lines 19 through 21.", "Form 84-122: a 100% Mississippi entity skips lines 19 through 21.")
        l22 = l18
    else:
        if apportionment_ratio is None:
            raise refuse('State MS Pte Income Schedule', '21', "Form 84-122 line 21 needs the Form 84-125 apportionment ratio.", "Form 84-122 line 21 needs the Form 84-125 apportionment ratio.")
        ratio = Decimal(str(apportionment_ratio))
        if ratio < 0 or ratio > 1:
            raise refuse('State MS Pte Income Schedule', '21', "Form 84-122 line 21 ratio must be between 0 and 1.", "Form 84-122 line 21 ratio must be between 0 and 1.")
        l19 = _signed("line 19", nonbusiness_adjustment)
        l20 = l18 - l19
        l22 = (l20 * ratio).quantize(DOLLAR, rounding=ROUND_HALF_UP)
        out.update({"line19": l19, "line20": l20, "line21": ratio})
    l23 = _signed("line 23", nonbusiness_allocated)
    l24 = _signed("line 24", mississippi_flow_through_income)
    l25 = _signed("line 25", construction_mineral_income)
    l26 = _signed("line 26", other_adjustments)
    l27 = _pos("line 27", income_exemption)
    l28 = l22 + l23 + l24 + l25 + l26 - l27
    out.update({"line22": l22, "line23": l23, "line24": l24, "line25": l25, "line26": l26, "line27": l27, "line28": l28})
    if filing == "composite":
        l29, l30, l31 = _signed("line 29", composite_net_income), _signed("line 30", composite_filing_adjustment), _pos("line 31", composite_nol)
        if l31 > max(ZERO, l29 - l30):
            raise refuse('State MS Pte Income Schedule', '31', "Form 84-122 line 31 cannot exceed the composite income it offsets.", "Form 84-122 line 31 cannot exceed the composite income it offsets.")
        l32 = max(ZERO, l29 - l30 - l31)
        out.update({"line29": l29, "line30": l30, "line31": l31, "line32": l32, "form_84_105_line_5": l32})
    elif filing == "electing":
        l34 = _pos("line 34", electing_nol)
        if l34 > max(ZERO, l28):
            raise refuse('State MS Pte Income Schedule', '34', "Form 84-122 line 34 cannot exceed line 33.", "Form 84-122 line 34 cannot exceed line 33.")
        l35 = max(ZERO, l28 - l34)
        out.update({"line33": l28, "line34": l34, "line35": l35, "form_84_105_line_5": l35})
    return out
