"""Form 1041 (2025) Schedule G Parts I-II, Form 8960 lines 18a-21 for estates and trusts,
and page 1 lines 24-30.

Sources (pinned, official IRS 2025 text):
  f1041--2025.pdf (SHA-256 95540fbdb580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10):
    page 1 lines 24-30; Schedule G Part I lines 1a-9 and Part II lines 10-19.
  i1041--2025.pdf (SHA-256 46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb):
    Schedule G line instructions (lines 1a-9, 10-19) and page 1 lines 24-29.
  f8960--2025.pdf Part III lines 18a-21 and i8960--2025.pdf "Lines 18a-21" (estates and trusts),
    "Line 19b" threshold ($15,650 for 2025, the start of the top bracket in the i1041 2025 Tax
    Rate Schedule) and the qualified funeral trust (QFT) rule with its $216.60 example.

Refused (ValueError), never estimated:
  - any negative entry; a missing Schedule G or Form 8960 entry
  - line 4 (ESBT tax) without the S-portion worksheet (taxora/form1041_esbt_s_portion.py,
    ordinary income only); the ESBT NIIT rules are not built
  - line 11 (estimates allocated to beneficiaries, Form 1041-T) larger than line 10
  - both a Form 8960 computation and an entered line 5
  - line 30a (credited to 2026) larger than line 29
Exact Decimal money; Form 8960 line 21 rounds to cents (ROUND_HALF_UP).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.form1041_chain import RATE_SCHEDULE
from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
NIIT_RATE = Decimal("0.038")
# Line 19b: "the dollar amount at which the highest tax bracket in section 1(e) begins".
TOP_BRACKET_2025 = RATE_SCHEDULE[-1][0]

PART1_TAX = ("1a", "1b", "1c", "1d")
PART1_CREDITS = ("2a", "2b", "2c", "2d")
PART1_OTHER = ("6a", "6b", "6c", "7", "8")
PART2 = ("10", "11", "13", "14", "15", "16", "17", "18a", "18b", "18c")


def _amt(label, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Form 1041 entry: {label}.", f"Missing Form 1041 entry: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    amount = money(value)
    if amount < 0:
        raise refuse('Form 1041', 'n/a', f"Form 1041 {label} can't be negative.", f"Form 1041 {label} can't be negative.")
    return amount


def _signed_amt(label, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Form 1041 entry: {label}.", f"Missing Form 1041 entry: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def niit_esbt(*, non_s_line8, s_portion_nii, deductions_line11, non_s_agi,
              s_portion_net_income, deductions_18b, reviewed):
    """Form 8960 lines 18a-21 for an electing small business trust (ESBT).

    i8960 2025, "Special computational rules for electing small business trusts
    (ESBTs)": start lines 1-11 with the non-S portion items, add the undistributed NII
    of the S portion to line 7 (so line 8 includes it), then figure AGI on line 19a by
    adding the net income or loss from the S portion to the non-S portion AGI as one
    item. The S portion figures come from separate chapter 1 calculations and are
    reviewed entries; the S portion Schedule I tax is still built elsewhere.

    Inputs:
      non_s_line8: non-S portion total investment income (Form 8960 line 8), >= 0.
      s_portion_nii: undistributed NII of the S portion (signed), added on line 7.
      deductions_line11: total deductions and modifications (line 11), >= 0.
      non_s_agi: adjusted gross income of the non-S portion (signed).
      s_portion_net_income: net income or loss from the S portion as one item (signed).
      deductions_18b: NII distributions and charitable deductions (line 18b), >= 0.
      reviewed: must be True; confirms the S portion figures are reviewed inputs.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "Form 8960 ESBT NIIT requires an explicitly reviewed input set.", "Form 8960 ESBT NIIT requires an explicitly reviewed input set.")
    l8_non_s = _amt("Form 8960 line 8 non-S portion", non_s_line8)
    l7_s = _signed_amt("Form 8960 line 7 ESBT S portion NII", s_portion_nii)
    l11 = _amt("Form 8960 line 11 deductions", deductions_line11)
    agi_non_s = _signed_amt("Form 8960 line 19a non-S portion AGI", non_s_agi)
    s_net = _signed_amt("Form 8960 line 19a ESBT S portion net income", s_portion_net_income)
    l18b = _amt("Form 8960 line 18b deductions", deductions_18b)
    l8 = l8_non_s + l7_s
    l12 = max(l8 - l11, ZERO)
    l18a = l12
    l18c = max(l18a - l18b, ZERO)
    l19a = agi_non_s + s_net
    l19b = TOP_BRACKET_2025
    l19c = max(l19a - l19b, ZERO)
    l20 = min(l18c, l19c)
    l21 = (l20 * NIIT_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"8": l8, "11": l11, "12": l12, "18a": l18a, "18b": l18b, "18c": l18c,
            "19a": l19a, "19b": l19b, "19c": l19c, "20": l20, "21": l21,
            "non_s_line8": l8_non_s, "s_portion_nii": l7_s, "non_s_agi": agi_non_s,
            "s_portion_net_income": s_net}


def niit_trust(*, nii, deductions_18b, agi, qft_contracts_over_threshold=None, esbt=False):
    """Form 8960 lines 18a-21 for an estate or a non-ESBT trust."""
    if esbt:
        raise refuse('Form 1041', 'n/a', "ESBT net investment income tax uses separate S and non-S portion "
                         "rules; call niit_esbt with the reviewed S portion figures.", "ESBT net investment income tax uses separate S and non-S portion "
                         "rules; call niit_esbt with the reviewed S portion figures.")
    l18a = _amt("Form 8960 line 18a (net investment income, line 12)", nii)
    l18b = _amt("Form 8960 line 18b", deductions_18b)
    l18c = max(l18a - l18b, ZERO)
    l19a = money(str(agi)) if agi is not None else None
    if l19a is None:
        raise refuse('Form 1041', '19a', "Missing Form 1041 entry: Form 8960 line 19a (adjusted gross income).", "Missing Form 1041 entry: Form 8960 line 19a (adjusted gross income).")
    if qft_contracts_over_threshold is None:
        l19b = TOP_BRACKET_2025
    else:
        if (not isinstance(qft_contracts_over_threshold, int)
                or isinstance(qft_contracts_over_threshold, bool)
                or qft_contracts_over_threshold < 1):
            raise refuse('Form 1041', 'n/a', "QFT contracts over the threshold must be a whole number of 1 or more.", "QFT contracts over the threshold must be a whole number of 1 or more.")
        l19b = TOP_BRACKET_2025 * qft_contracts_over_threshold
    l19c = max(l19a - l19b, ZERO)
    l20 = min(l18c, l19c)
    l21 = (l20 * NIIT_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"18a": l18a, "18b": l18b, "18c": l18c, "19a": l19a, "19b": l19b,
            "19c": l19c, "20": l20, "21": l21}


def schedule_g(*, part1, part2, form8960=None, form8960_esbt=None, esbt_s_portion=None):
    """Schedule G Part I lines 1a-9 and Part II lines 10-19.

    part1: entries for 1a-1d, 2a-2d, 4, 5 (unless form8960 is given), 6a-6c, 7, 8.
    part2: entries for 10, 11, 13-17, 18a-18c.
    form8960: keyword arguments for niit_trust; its line 21 becomes line 5.
    form8960_esbt: keyword arguments for niit_esbt (an ESBT trust); its line 21 becomes
        line 5. With "s_portion_entries" (and reviewed) instead of s_portion_nii and
        s_portion_net_income, the S-portion worksheet in form1041_esbt_niit_s_portion builds them. Give at most one of form8960, form8960_esbt and line 5.
    esbt_s_portion: {"entries": ..., "reviewed": True} for form1041_esbt_s_portion.s_portion_tax;
        its line 17 becomes line 4. Add "schedule_i": {...} (s_portion_schedule_i inputs, without
        line13/line14a/line15a) to build worksheet line 14b from the S-portion Schedule I. Without
        esbt_s_portion a nonzero line 4 is refused.
    """
    p1 = dict(part1)
    known = set(PART1_TAX + PART1_CREDITS + PART1_OTHER + ("4", "5"))
    extra = set(p1) - known
    if extra:
        raise refuse('Form 1041', 'n/a', f"Unknown Schedule G Part I lines: {sorted(extra)}.", f"Unknown Schedule G Part I lines: {sorted(extra)}.")
    out = {k: _amt(f"Schedule G line {k}", p1.get(k)) for k in PART1_TAX + PART1_CREDITS}
    out["1e"] = sum((out[k] for k in PART1_TAX), ZERO)
    out["2e"] = sum((out[k] for k in PART1_CREDITS), ZERO)
    out["3"] = max(out["1e"] - out["2e"], ZERO)
    if esbt_s_portion is not None:
        if "4" in p1:
            raise refuse('Form 1041', '4', "Give the ESBT S-portion worksheet or Schedule G line 4, not both.", "Give the ESBT S-portion worksheet or Schedule G line 4, not both.")
        from taxora.form1041_esbt_s_portion import s_portion_tax, s_portion_tax_with_schedule_i
        if esbt_s_portion.get("schedule_i") is not None:
            worksheet = s_portion_tax_with_schedule_i(entries=esbt_s_portion["entries"],
                                                      schedule_i=esbt_s_portion["schedule_i"],
                                                      reviewed=esbt_s_portion.get("reviewed"))
        else:
            worksheet = s_portion_tax(entries=esbt_s_portion["entries"],
                                      reviewed=esbt_s_portion.get("reviewed"))
        out["4"] = worksheet["17"]
        out["esbt_s_portion"] = worksheet
    else:
        if _amt("Schedule G line 4 (ESBT tax)", p1.get("4", "0")) != 0:
            raise refuse('Form 1041', '4', "Schedule G line 4 (ESBT Tax Worksheet) needs esbt_s_portion; refused.", "Schedule G line 4 (ESBT Tax Worksheet) needs esbt_s_portion; refused.")
        out["4"] = ZERO
    niit = None
    if form8960 is not None and form8960_esbt is not None:
        raise refuse('Form 1041', 'n/a', "Give either form8960 or form8960_esbt, not both.", "Give either form8960 or form8960_esbt, not both.")
    if form8960 is not None or form8960_esbt is not None:
        if "5" in p1:
            raise refuse('Form 1041', '5', "Give either a Form 8960 computation or line 5, not both.", "Give either a Form 8960 computation or line 5, not both.")
        if form8960 is not None:
            niit = niit_trust(**form8960)
        elif "s_portion_entries" in form8960_esbt:
            from taxora.form1041_esbt_niit_s_portion import esbt_niit
            niit = esbt_niit(**form8960_esbt)
        else:
            niit = niit_esbt(**form8960_esbt)
        out["5"] = niit["21"]
    else:
        out["5"] = _amt("Schedule G line 5 (Form 8960 line 21)", p1.get("5"))
    for k in PART1_OTHER:
        out[k] = _amt(f"Schedule G line {k}", p1.get(k))
    out["9"] = out["3"] + out["4"] + out["5"] + sum((out[k] for k in PART1_OTHER), ZERO)

    p2 = dict(part2)
    extra = set(p2) - set(PART2)
    if extra:
        raise refuse('Form 1041', 'n/a', f"Unknown Schedule G Part II lines: {sorted(extra)}.", f"Unknown Schedule G Part II lines: {sorted(extra)}.")
    pay = {k: _amt(f"Schedule G line {k}", p2.get(k)) for k in PART2}
    if pay["11"] > pay["10"]:
        raise refuse('Form 1041', '11', "Schedule G line 11 (Form 1041-T) can't be more than line 10.", "Schedule G line 11 (Form 1041-T) can't be more than line 10.")
    pay["12"] = pay["10"] - pay["11"]
    pay["19"] = pay["12"] + sum((pay[k] for k in PART2[2:]), ZERO)
    out.update(pay)
    out["form8960"] = niit
    return out


def page1_lines_24_30(*, schedule_g_result, line25a="0.00", line25b="0.00", penalty="0.00",
                      credited_to_next_year="0.00"):
    """Page 1 lines 24-30 from a schedule_g result."""
    l24 = schedule_g_result["9"]
    l25a = _amt("line 25a (Form 965-A)", line25a)
    l25b = _amt("line 25b (Form 1062 line 15)", line25b)
    l26 = schedule_g_result["19"]
    l27 = _amt("line 27 (estimated tax penalty)", penalty)
    owed = l24 + l25a + l25b + l27
    l28 = max(owed - l26, ZERO)
    l29 = max(l26 - owed, ZERO)
    l30a = _amt("line 30a (credited to 2026)", credited_to_next_year)
    if l30a > l29:
        raise refuse('Form 1041', '29', "Line 30a (credited to 2026) can't be more than line 29.", "Line 30a (credited to 2026) can't be more than line 29.")
    return {"24": l24, "25a": l25a, "25b": l25b, "26": l26, "27": l27, "28": l28,
            "29": l29, "30a": l30a, "30b": l29 - l30a}


def compute(*, page1, part1, part2, form8960=None, esbt_s_portion=None, line25a="0.00",
            line25b="0.00", penalty="0.00", credited_to_next_year="0.00"):
    """Page 1 lines 1-30 with Schedule G: line 1a comes from compute_page1's tax.

    Schedule G line 8 goes in part1, so page1's other_schedule_g_taxes must be zero.
    """
    from taxora.form1041_chain import compute_page1
    if money(str(page1.get("other_schedule_g_taxes", "0"))) != 0:
        raise refuse('Form 1041', '8', "Enter Schedule G line 8 in part1, not as page 1 other_schedule_g_taxes.", "Enter Schedule G line 8 in part1, not as page 1 other_schedule_g_taxes.")
    if "1a" in part1:
        raise refuse('Form 1041', '1a', "Schedule G line 1a comes from page 1 taxable income; don't enter it.", "Schedule G line 1a comes from page 1 taxable income; don't enter it.")
    p = compute_page1(**{**page1, "other_schedule_g_taxes": "0.00"})
    g = schedule_g(part1={**part1, "1a": p["24"]}, part2=part2, form8960=form8960,
                   esbt_s_portion=esbt_s_portion)
    lines = page1_lines_24_30(schedule_g_result=g, line25a=line25a, line25b=line25b,
                              penalty=penalty, credited_to_next_year=credited_to_next_year)
    return {"page1": {**p, **lines}, "schedule_g": g}
