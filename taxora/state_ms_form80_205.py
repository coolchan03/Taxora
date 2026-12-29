"""Mississippi 2025 Form 80-205 (nonresident and part-year individual), lines 9-68.

Sources (pinned in data/ms-2025-sources-sha256.json): Form 80-205 (80205258.pdf, Rev. 09/25) and the 80-100 instructions pages 5-16. The form is printed on the pinned official PDF. Whole dollars.
  50 = lines 39-49 by column (all sources, Mississippi only). Adjustments 51-65: the Mississippi column is the first column x line 50 ratio (not over 100%),
  except the withdrawal penalty (53), Guard pay (56), MPACT (57) and MACS (58), which are entered. 67 = 50 - 66.
  13c = 13a / 13b, not over 100%; 14b and 15b = deduction and exemptions x 13c (half the exemptions on a separate return).
  19 = 16 - 17 - 18; 20 = 4.4% of the amount over $10,000 in each column. Form 80-320 supplies lines 32 and 37 when included.
The instructions do not say how many decimals line 13c keeps; the unrounded ratio is used and shown as a percent with two decimals.
Line 21 can take a Form 80-401 result (`credit_summary`); line 28 takes the pinned Form 80-161 result.
"""
from decimal import Decimal

from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_ms import GUARD_PAY_CAP, JOINT_STATUSES, MACS_JOINT_CAP, MACS_OTHER_CAP, SIGNED_INCOME, STATUS
from taxora.state_ms_form80_105 import (ADJUSTMENTS, INCOME, SHARED_CAPTIONS, SHARED_TABLES, STATUSES, exemptions, itemized_deductions, other_taxes, pass_through, pass_through_result,
                                        settle, tax_by_column, withholding_107)
from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse

ALL_INCOME = {str(int(k) + 1): v for k, v in INCOME.items()}
ALL_ADJUSTMENTS = {str(int(k) + 1): v for k, v in ADJUSTMENTS.items()}
ENTERED_BY_COLUMN = ("53", "56", "57", "58")
_LOSS = {str(int(k) + 1) for k in SIGNED_INCOME}
_columns = (("all", "Total from all sources"), ("ms", "Mississippi only"))
ENTRY_TABLES = {"income": grid(tuple((k, f"Line {k}: {v}") for k, v in ALL_INCOME.items()), *_columns),
                "adjustments": grid(tuple((k, f"Line {k}: {v}" + ("" if k in ENTERED_BY_COLUMN else " (prorated)")) for k, v in ALL_ADJUSTMENTS.items()), *_columns), **SHARED_TABLES}
ENTRY_CHOICES = {"filing_status": STATUSES}
ENTRY_CAPTIONS = {**SHARED_CAPTIONS, "income": "Income, lines 39-49", "adjustments": "Adjustments, lines 51-65", "catastrophe_savings_limit": "Line 61: contribution limit",
                  "spouse_agi": "Line 68: Mississippi income that belongs to the spouse (combined return)", "other_credits": "Line 21: other credits (Form 80-401)",
                  "withholding": "Line 26: Mississippi tax withheld", "estimated_payments": "Line 27: estimated and extension payments",
                  "refund_from_original": "Line 29: refund on the original return (amended)", "estimate_interest": "Line 32: interest on underestimated tax",
                  "applied_to_next_year": "Line 34: applied to next year", "interest_and_penalty": "Line 37: interest and penalty",
                  "pass_through_entities": "Line 28: electing pass-through credit (Form 80-161)",
                  "credit_summary": "Line 21: credits from Form 80-401"}


def compute_80_205(*, filing_status, dependents=0, taxpayer_age65_or_blind=0, spouse_age65_or_blind=0, income=None, adjustments=None, catastrophe_savings_limit=None,
                   itemized=None, spouse_agi="0", spouse_deduction=None, spouse_exemption=None, other_credits="0", untaxed_purchases="0", catastrophe_distribution="0",
                   homestead_residence_owned=False, distribution_on_or_after_age_70=False, withholding=None, statements_107=None, estimated_payments="0", refund_from_original="0",
                   estimate_interest=None, worksheet_320=None, applied_to_next_year="0", interest_and_penalty=None, pass_through_entities=None, credit_summary=None, accept_unverified_credits=False, reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise refuse('State MS Form80 205', 'n/a', "Mississippi Form 80-205 input must be reviewed.", "Mississippi Form 80-205 input must be reviewed.")
    if filing_status not in STATUS:
        raise refuse('State MS Form80 205', 'n/a', "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".", "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".")
    out = {}
    if credit_summary is not None:
        cs = credit_summary.get("credit_summary", credit_summary) if isinstance(credit_summary, dict) else None
        if not isinstance(cs, dict) or "1" not in cs:
            raise refuse("80-401", "1", "Credit summary must be the result of compute_80_401.", "Enter the Form 80-401 rows on the Form 80-401 screen.")
        line21 = whole(Decimal(str(cs["1"])))
        given = amount("Mississippi", "line 21", str(other_credits or "0"))
        if given and given != line21:
            raise refuse("80-401", "1", "Form 80-205 line 21 differs from the Form 80-401 line 1 total.", "Remove the duplicate line 21 amount or match the credit summary.")
        other_credits = line21
        out["credit_summary"] = cs
    for table, allowed in ((income, ALL_INCOME), (adjustments, ALL_ADJUSTMENTS)):
        unknown = sorted(set(table or {}) - set(allowed))
        if unknown:
            raise refuse('State MS Form80 205', 'see message', f"Mississippi Form 80-205 has no entry line {unknown[0]} there.", f"Mississippi Form 80-205 has no entry line {unknown[0]} there.")
    joint = filing_status in JOINT_STATUSES
    read = lambda table, k, c: (signed if k in _LOSS else lambda v: amount("Mississippi", "line " + k, v))(str((table or {}).get(k, {}).get(c) or "0"))
    l = {k + c: read(income, k, "all" if c == "a" else "ms") for k in ALL_INCOME for c in "ab"}
    for c in "ab":
        l["50" + c] = sum((l[k + c] for k in ALL_INCOME), ZERO)
    share = lambda part, total: Decimal(0) if part <= 0 else Decimal(1) if part >= total else part / total
    ratio = share(l["50b"], l["50a"])
    limits = {"56": GUARD_PAY_CAP * (2 if joint else 1), "58": MACS_JOINT_CAP if joint else MACS_OTHER_CAP,
              "61": None if catastrophe_savings_limit in (None, "") else Decimal(str(catastrophe_savings_limit))}
    for k in ALL_ADJUSTMENTS:
        everywhere, ms = read(adjustments, k, "all"), read(adjustments, k, "ms")
        if k == "61" and everywhere and limits["61"] is None:
            raise refuse('State MS Form80 205', '61', "Mississippi line 61 needs the contribution limit from the instructions.", "Mississippi line 61 needs the contribution limit from the instructions.")
        everywhere = min(everywhere, limits.get(k) or everywhere)
        if k not in ENTERED_BY_COLUMN:
            if ms:
                raise refuse('State MS Form80 205', 'see message', f"Mississippi line {k} is prorated; enter only the total column.", f"Mississippi line {k} is prorated; enter only the total column.")
            ms = whole(everywhere * ratio)
        if ms > everywhere:
            raise refuse('State MS Form80 205', 'see message', f"Mississippi line {k}: the Mississippi column cannot exceed the total.", f"Mississippi line {k}: the Mississippi column cannot exceed the total.")
        l[k + "a"], l[k + "b"] = everywhere, ms
    for c in "ab":
        l["66" + c] = sum((l[k + c] for k in ALL_ADJUSTMENTS), ZERO)
        l["67" + c] = l["50" + c] - l["66" + c]
    l["13a"], l["13b"] = l["67b"], l["67a"]
    ratio = share(l["13a"], l["13b"])
    l["13c"] = (ratio * 100).quantize(Decimal("0.01"))
    l["13c_whole"] = int(l["13c"])
    l["13c_dec"] = "code:" + str(int((l["13c"] - l["13c_whole"]) * 100)).zfill(2)
    l.update(exemptions(filing_status, dependents, taxpayer_age65_or_blind, spouse_age65_or_blind))
    if itemized:
        out["schedule_a"] = itemized_deductions(itemized, filing_status == "married_separate")
    l["14a"] = out["schedule_a"]["8"] if itemized else STATUS[filing_status]["standard_deduction"]
    l["15a"] = whole(l["12"] / 2) if filing_status == "married_separate" else l["12"]
    l["14b"], l["15b"] = whole(l["14a"] * ratio), whole(l["15a"] * ratio)
    spouse = signed(str(spouse_agi or "0"))
    if spouse and not joint:
        raise refuse('State MS Form80 205', '68', "Mississippi line 68 is for a combined return.", "Mississippi line 68 is for a combined return.")
    agi = (l["67b"] - spouse, spouse)
    l["68t"], l["68s"] = agi
    d, e, t, l["20"] = tax_by_column(agi, l["14b"], l["15b"], joint, spouse_deduction, spouse_exemption)
    for i, c in enumerate("ab" if joint else "a"):
        l["16" + c], l["17" + c], l["18" + c], l["19" + c] = agi[i], d[i], e[i], t[i]
    l["21"] = amount("Mississippi", "line 21", str(other_credits))
    if l["21"] > l["20"]:
        raise refuse('State MS Form80 205', '21', "Mississippi line 21 credits cannot exceed the tax.", "Mississippi line 21 credits cannot exceed the tax.")
    l["22"] = l["20"] - l["21"]
    l["23"], l["24"] = other_taxes(untaxed_purchases, catastrophe_distribution, homestead_residence_owned, distribution_on_or_after_age_70)
    l["25"] = l["22"] + l["23"] + l["24"]
    withholding = withholding_107(statements_107, withholding)
    pt = None
    if pass_through_entities:
        pt = pass_through_result([{**s, **{k: Decimal(str(s[k])) for k in ("ms_taxable_income", "tax_paid")}} for s in pass_through_entities], ms_tax_due=l["25"])
        pt_credit = whole(Decimal(pt["credit"]))
    else:
        pt_credit = ZERO
    charges = settle(l, ("26", "27", "28", "29", "30", "31", "32", "33", "34", None, "35", "36", "37", "38"), total_tax=l["25"], withholding=withholding, estimated=estimated_payments,
           pass_through=pt_credit,
           refunded=refund_from_original, estimate_interest=estimate_interest, next_year=applied_to_next_year, contributions="0", penalty=interest_and_penalty,
           worksheet=worksheet_320, net_tax=l["22"])
    if pt is not None:
        out["form_80_161"] = pt["form_80_161"]
    if charges is not None:
        out["worksheet_320"] = charges
    return {**l, **out}
