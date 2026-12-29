"""Virginia 2025 Form 760PY (part-year resident): Schedule of Income, exemption worksheet, Schedule 760PY ADJ and lines 1-36.

Sources (pinned in data/va-2025-sources-sha256.json): 2025 Form 760PY, its Schedule of Income and Schedule 760PY ADJ, and the
2025 Form 760PY instructions.
  Schedule of Income Part 1: column 1 = column 2 (resident) + column 3 (not resident); 4 = 1 + 2 + 3; 7 = 4 - 5 - 6; 9 = 7 + 8.
  Part 2: ($930 an exemption + $800 an age 65 or blind box) x days as a resident / 365, three places (July 1 move = .504); not
  prorated when all federal AGI was received as a resident. Form: 1 = Part 1 line 7; 7 = Part 1 line 9 column 3;
  10 = 3 - 9; 12 = standard deduction x resident income share to one decimal place (31.6%); 16 = 10 - 15; 17 by the rate
  schedule (the owner decision in state_va_form760); 18 = both columns. Line 10 below $11,950 ($23,900 for status 2 and 4) = no tax.
  Line 4 is the age deduction worksheet amount times the same ratio (booklet pages 33 and 34).
  Amounts of 50 cents and less round down, as this booklet says; the tax rounds as on Form 760.
Status 4 (combined return): column B is the spouse. The standard deduction may be split as the couple agrees; without a
  typed split it is divided to bring the two taxable incomes as close to equal as possible, as the booklet advises.
Refused: unreviewed input, days outside 1-365, spouse_days outside 1-365 on status 2 or 4, spouse amounts without status 4,
negative amounts, line 29-31 above line 28.
Entered, not computed: Schedule A for the resident period, the Schedule CR and VAC totals.
"""
from decimal import Decimal, ROUND_HALF_DOWN, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, detail, form_lines, gate_inputs, nonneg, signed
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_va_form760 import STANDARD, age_deduction_worksheet, tax_rate_schedule
from taxora.state_va_schedules import (
    ADDITIONS, CLAIMS, DEDUCTIONS, SUBTRACTIONS, adjustments, birthday, family_credit, other_state_credit as schedule_osc)
from .diagnostics import refuse

_P = "Virginia Form 760PY"
ENTRY_CHOICES = {"filing_status_code": ("1", "2", "3", "4")}
_INCOME = form_lines("1 Wages; 2 Interest and dividends; 3 Pension and other income; 5 Moving expenses; "
                     "6 Other income adjustments; 8 Net conformity modifications")
ENTRY_TABLES = {
    "income_as_resident": _INCOME, "income_not_resident": _INCOME, "spouse_income_as_resident": _INCOME,
    "spouse_income_not_resident": _INCOME, "additions": ADDITIONS, "subtractions": SUBTRACTIONS, "deductions": DEDUCTIONS,
    "spouse_additions": ADDITIONS, "spouse_subtractions": SUBTRACTIONS, "spouse_deductions": DEDUCTIONS, "other_states": CLAIMS,
}
ENTRY_CAPTIONS = {
    "filing_status_code": "Filing status: 1 single, 2 joint, 3 separate, 4 combined return with columns A and B",
    "income_as_resident": "Schedule of Income column A2: while a Virginia resident",
    "income_not_resident": "Schedule of Income column A3: while not a resident", "days": "Days you were a Virginia resident",
    "spouse_income_as_resident": "Column B2: spouse while a resident (status 4)",
    "spouse_income_not_resident": "Column B3: spouse while not a resident (status 4)",
    "spouse_days": "Days the spouse was a Virginia resident (filing status 2 and 4)",
    "dependents": "Dependents (yours, or all on a joint return)", "spouse_dependents": "Dependents claimed by the spouse (status 4)",
    "age_blind_boxes": "Your age 65 and blind boxes", "spouse_age_blind_boxes": "Spouse's age 65 and blind boxes",
    "standard_deduction_to_spouse": "Status 4: part of the standard deduction for column B",
    "family_income": "760PY ADJ line 10: family guideline income", "family_size": "760PY ADJ line 11: people in the family",
    "federal_eic": "760PY ADJ line 14: federal earned income credit", "other_states": "Schedule OSC: tax paid to other states",
    "whole_year_social_security": "Age deduction: taxable social security for the whole year, if more than line 5",
    "combined_federal_agi": "Filing separately: AGI of both spouses", "earned_income": "Earned income, if a dependent filer",
}


def _down(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_DOWN)


def resident_ratio(days):
    """The Personal Exemption Ratio Schedule: days as a resident over 365, three places."""
    require_state_package("VA")
    if not 1 <= count(_P, "days as a resident", days, 365):
        raise refuse('State VA 760Py', 'n/a', f"{_P} days as a Virginia resident must be 1 to 365.", f"{_P} days as a Virginia resident must be 1 to 365.")
    return (Decimal(int(days)) / 365).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _income(resident, away, out, col):
    lines = ("1", "2", "3", "5", "6", "8")
    for part, given in (("2", resident), ("3", away)):
        k = lambda line: f"{line}{col}{part}"
        detail(_P, "Schedule of Income", given or {}, lines, out, f"{col}{part}", negative=lines)
        g = lambda line: out.get(k(line), ZERO)
        out[k("4")] = g("1") + g("2") + g("3")
        out[k("7")] = g("4") - g("5") - g("6")
        out[k("9")] = g("7") + g("8")
    for line in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
        if f"{line}{col}2" in out or f"{line}{col}3" in out:
            out[f"{line}{col}1"] = out.get(f"{line}{col}2", ZERO) + out.get(f"{line}{col}3", ZERO)


def _exemption(out, col, people, dependents, boxes, ratio, all_resident):
    out.update({"e1" + col: Decimal(people), "e2" + col: Decimal(dependents), "e3" + col: Decimal(people + dependents)})
    out["e4" + col] = 930 * out["e3" + col]
    out["e7" + col], out["e8" + col] = Decimal(boxes), Decimal(800 * boxes)
    out["e9" + col] = out["e4" + col] + out["e8" + col]
    out["e10" + col] = Decimal(1) if all_resident else ratio
    out["e11" + col] = _down(out["e9" + col] * out["e10" + col])
    return out["e11" + col]


def compute_760py(*, filing_status_code, income_as_resident=None, income_not_resident=None, days=365, spouse_days=0,
                  spouse_income_as_resident=None, spouse_income_not_resident=None, dependents=0, spouse_dependents=0,
                  age_blind_boxes=0, spouse_age_blind_boxes=0, additions="0", spouse_additions="0", subtractions="0",
                  spouse_subtractions="0", deductions="0", spouse_deductions="0", age_deduction="0", spouse_age_deduction="0",
                  birth_date=None, spouse_birth_date=None, combined_federal_agi=None, whole_year_social_security=None, social_security="0",
                  spouse_social_security="0", state_refund="0", spouse_state_refund="0", itemized_deductions=None,
                  spouse_itemized_deductions=None, standard_deduction_to_spouse=None, dependent_filer=False, earned_income=None,
                  withholding="0", spouse_withholding="0", estimated_payments="0", prior_year_overpayment="0",
                  extension_payments="0", family_income=None, family_size=0, federal_eic="0", other_states=None,
                  schedule_cr_credit="0", credit_next_year="0", commonwealth_savers="0", other_contributions="0",
                  penalty_interest="0", use_tax="0", reviewed=False):
    require_state_package("VA")
    gate_inputs(_P, reviewed, False)
    if str(filing_status_code) not in ENTRY_CHOICES["filing_status_code"]:
        raise refuse('State VA 760Py', 'n/a', f"{_P} filing status must be 1, 2, 3 or 4.", f"{_P} filing status must be 1, 2, 3 or 4.")
    code = int(filing_status_code)
    combined, couple = code == 4, code in (2, 4)
    spouse_amounts = (spouse_additions, spouse_subtractions, spouse_deductions, spouse_social_security, spouse_state_refund)
    if not combined and (spouse_income_as_resident or spouse_income_not_resident or spouse_dependents
                         or spouse_itemized_deductions is not None or standard_deduction_to_spouse is not None
                         or any(v if isinstance(v, dict) else money(v) for v in spouse_amounts)):
        raise refuse('State VA 760Py', 'n/a', f"{_P} column B is only for filing status 4.", f"{_P} column B is only for filing status 4.")
    n = lambda label, v: nonneg(_P, "line " + label, v)
    income, adj, l = {}, {}, {}
    _income(income_as_resident, income_not_resident, income, "a")
    if combined:
        _income(spouse_income_as_resident, spouse_income_not_resident, income, "b")
    cols = "ab" if combined else "a"
    if couple and not 1 <= count(_P, "spouse's days as a Virginia resident", spouse_days, 365):
        raise refuse('State VA 760Py', 'n/a', f"{_P} filing status 2 or 4 needs spouse_days: the days the spouse was a Virginia resident (1 to 365).",
                     f"{_P} filing status 2 or 4 needs spouse_days: the days the spouse was a Virginia resident (1 to 365).")
    ratio = {"a": resident_ratio(days), "b": resident_ratio(spouse_days) if couple else ZERO}
    entries = {"a": (additions, subtractions, deductions, social_security, state_refund),
               "b": (spouse_additions, spouse_subtractions, spouse_deductions, spouse_social_security, spouse_state_refund)}
    for c in cols:
        adds, less, minus, benefits, refund = entries[c]
        l["2" + c], l["8" + c], l["14" + c] = adjustments(_P, adds, less, minus, adj, c)
        l["1" + c] = income["7" + c + "1"]
        l["3" + c] = l["1" + c] + l["2" + c]
        l["5" + c], l["6" + c], l["7" + c] = n("5", benefits), n("6", refund), income["9" + c + "3"]
    you, spouse = n("4a", age_deduction), n("4b", spouse_age_deduction)
    if birth_date is not None:
        if you or spouse:
            raise refuse('State VA 760Py', '4', f"{_P} line 4: enter birth dates or the amounts, not both.", f"{_P} line 4: enter birth dates or the amounts, not both.")
        if code == 3 and combined_federal_agi is None:
            raise refuse('State VA 760Py', '4', f"{_P} line 4 on a separate return needs the AGI of both spouses.", f"{_P} line 4 on a separate return needs the AGI of both spouses.")
        born, spouse_born = birthday(_P, birth_date), birthday(_P, spouse_birth_date)
        total = lambda key: str(sum((adj.get(key + c, ZERO) for c in cols), ZERO))
        ages = age_deduction_worksheet(
            filing_status={1: 1, 2: 2, 3: 3, 4: 2}[code], birth_date=born, spouse_birth_date=spouse_born,
            federal_agi=combined_federal_agi if code == 3 else str(sum((l["1" + c] for c in cols), ZERO)),
            spouse_claims=spouse_born is not None, conformity_addition=total("2a"), conformity_subtraction=total("6a"),
            taxable_social_security=str(sum((l["5" + c] for c in cols), ZERO)) if whole_year_social_security is None
            else whole_year_social_security,
            disability_subtraction_claimed=any(adj.get(k + c) for k in ("5a", "5b") for c in cols), reviewed=True)
        you, spouse = _down(ages["you"] * ratio["a"]), _down((ages["line4"] - ages["you"]) * ratio["b"])
    l["4aa"], l["4bb" if combined else "4ba"] = you, spouse
    for c in cols:
        l["9" + c] = l.get("4a" + c, ZERO) + l.get("4b" + c, ZERO) + l["5" + c] + l["6" + c] + l["7" + c] + l["8" + c]
        l["10" + c] = l["3" + c] - l["9" + c]
    whole_income = sum((income["9" + c + "1"] for c in cols), ZERO)
    resident_income = sum((income["9" + c + "2"] for c in cols), ZERO)
    all_resident = {c: not income["7" + c + "3"] for c in cols}
    if code == 2:                                        # each spouse's exemptions by that spouse's days, both in column A
        mine, theirs = {}, {}
        l["13a"] = (_exemption(mine, "a", 1, count(_P, "dependents", dependents), count(_P, "boxes", age_blind_boxes, 2),
                               ratio["a"], all_resident["a"])
                    + _exemption(theirs, "b", 1, 0, count(_P, "boxes", spouse_age_blind_boxes, 2), ratio["b"], all_resident["a"]))
        income.update(mine, **theirs)
    else:
        for c, deps, boxes in (("a", dependents, age_blind_boxes), ("b", spouse_dependents, spouse_age_blind_boxes))[:len(cols)]:
            l["13" + c] = _exemption(income, c, 1, count(_P, "dependents", deps), count(_P, "boxes", boxes, 2), ratio[c],
                                     all_resident[c])
    if itemized_deductions is not None or spouse_itemized_deductions is not None:
        l["11a"] = n("11", itemized_deductions or "0")
        if combined:
            l["11b"] = n("11", spouse_itemized_deductions or "0")
    else:
        most = STANDARD[2 if couple else code]
        if dependent_filer:
            if earned_income is None:
                raise refuse('State VA 760Py', 'n/a', f"{_P} a filer claimed as a dependent needs earned income entered.", f"{_P} a filer claimed as a dependent needs earned income entered.")
            most = min(most, n("12 earned income", earned_income))
        share = ZERO if whole_income <= 0 else min(Decimal(1), max(ZERO, (resident_income / whole_income).quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP)))
        standard = _down(most * share)
        part = ZERO
        if combined:
            before = {c: l["10" + c] - l["13" + c] - l["14" + c] for c in cols}
            part = min(standard, max(ZERO, _down((standard + before["b"] - before["a"]) / 2))) \
                if standard_deduction_to_spouse is None else n("12 column B", standard_deduction_to_spouse)
            if part > standard:
                raise refuse('State VA 760Py', 'n/a', f"{_P} column B standard deduction cannot exceed {standard}.", f"{_P} column B standard deduction cannot exceed {standard}.")
            l["12b"] = part
        l["12a"] = standard - part
    under = sum((l["10" + c] for c in cols), ZERO) < (23900 if couple else 11950)
    for c in cols:
        l["15" + c] = l.get("11" + c, ZERO) + l.get("12" + c, ZERO) + l["13" + c] + l["14" + c]
        l["16" + c] = max(ZERO, l["10" + c] - l["15" + c])
        l["17" + c] = ZERO if under else tax_rate_schedule(l["16" + c])
    l["18"] = sum((l["17" + c] for c in cols), ZERO)
    l["19a"], l["19b"] = n("19a", withholding), n("19b", spouse_withholding)
    if l["19b"] and not couple:
        raise refuse('State VA 760Py', '19b', f"{_P} line 19b is only for filing status 2 or 4.", f"{_P} line 19b is only for filing status 2 or 4.")
    osc = schedule_osc(_P, "760PY", other_states, sum((l["16" + c] for c in cols), ZERO), l["18"]) if other_states else {}
    l["24"] = osc.get("21", ZERO)
    claimed = 1 + (1 if couple else 0) + int(dependents) + int(spouse_dependents)
    lines = {}
    l["23"] = family_credit(_P, "760PY", lines, family_income=family_income, family_size=family_size, exemptions=claimed,
                            federal_eic=federal_eic, tax=l["18"] - l["24"],
                            disqualified=bool(you or spouse or int(age_blind_boxes) or int(spouse_age_blind_boxes) or dependent_filer))
    for line, value in (("20", estimated_payments), ("21", prior_year_overpayment), ("22", extension_payments),
                        ("25", schedule_cr_credit), ("29", credit_next_year), ("30", commonwealth_savers),
                        ("31", other_contributions), ("32", penalty_interest), ("33", use_tax)):
        l[line] = n(line, value)
    if l["32"]:
        lines["21"] = l["32"]
    l["26"] = sum((l[k] for k in ("19a", "19b", "20", "21", "22", "23", "24", "25")), ZERO)
    l["27"], l["28"] = max(ZERO, l["18"] - l["26"]), max(ZERO, l["26"] - l["18"])
    if l["29"] + l["30"] + l["31"] > l["28"]:
        raise refuse('State VA 760Py', '29', f"{_P} lines 29-31 cannot exceed the line 28 overpayment.", f"{_P} lines 29-31 cannot exceed the line 28 overpayment.")
    l["34"] = l["29"] + l["30"] + l["31"] + l["32"] + l["33"]
    net = l["28"] - l["27"] - l["34"]
    l["36"], l["35"] = max(ZERO, net), max(ZERO, -net)
    l.update(schedule_of_income=income, schedule_adj={**adj, **lines}, schedule_osc=osc)
    return l
