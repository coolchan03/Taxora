"""South Carolina 2025 SC1040 (full-year resident): lines 1-34.

Sources (pinned in data/sc-2025-sources-sha256.json): SC1040 instructions, SC1040TT tax tables (Revised 6/17/25) and the printed 2025 IIT packet.
  Line 3 = 1 + 2; line 5 = 3 - 4 (not below zero); line 6 from the SC1040TT; line 10 = lines 6 through 9; line 14 = lines 11 through 13;
  line 15 = line 10 - line 14, not below zero. Amounts are whole dollars.
  Tax (line 6): table rows are $50 wide below $7,000 and $100 wide from $7,000 to $99,900; the tax is the row's value. Every one of the 1,070 printed rows
  (stored in data/sc-2025-tax-table.json) matches: 0 up to the $3,560 point, then 3% of (band midpoint - 3,560) to 17,830, then 6% of the midpoint minus $642,
  rounded half up. Income of $100,000 or more uses the schedule: line 5 x 6% - $642.
  Line 11: 7% of the federal child and dependent care expense, at most $210 for one qualifying child or $420 for two or more; not allowed for married filing separately.
  Line 12: married filing jointly only; 0.007 x the lesser of $50,000 or the lower earner's SC qualified earned income, at most $350.
  Lines 16-34 (2025 IIT packet page 2): 23 = 16 + 17 + 18 + 19 + 20 + 21 + 22 (22 = 22a + 22b + 22c + 22d); 24 = 23 - 15 when positive;
  25 = 15 - 23 when positive; 29 = 26 use tax + 27 credit to 2026 + 28 contributions; 30 = 24 - 29 (refund); and 31 = 25 + (29 - 24 when positive), the tax due;
  32 = penalties + interest; 34 = 31 + 32 + 33 underpayment penalty. 33 is entered, or computed from the SC2210 when given as sc2210 (state_sc_2210).
A line a from the state tax worksheet, l and 8 from the I-335, p-1 to q-2, t and w from the booklet worksheets, i = 44% of net long-term gain,
  r = a negative line 1, 13 from the SC1040TC and 21 from the I-319 when their entries are given. An underpayment penalty comes out of a refund first.
  Schedule NR returns are computed in taxora/state_sc_schedule_nr.py.
Refused (ValueError): part-year/nonresident here, negative inputs, filing statuses not allowed for a credit, the I-335 election when taxable
  income is $17,830 or less, a teacher credit over $400 a person, a total and its worksheet entered together.
Entered, not computed: the remaining a-w lines, lines 7 and 9, penalties and interest.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora import state_sc_schedules as sch
from taxora._state_lines import count, form_lines, nonneg, signed, status, with_parameters
from taxora.entry_state_tables import rows
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_sc_sc1040_worksheets import dependent_deductions, retirement_and_age_deductions

ZERO = Decimal("0.00")
BASE = Decimal("3560")
TOP_3 = Decimal("17830")
CONSTANT = Decimal("642")
_TABLE = Path(__file__).resolve().parent.parent / "data" / "sc-2025-tax-table.json"


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def tax_from_midpoint(midpoint):
    require_state_package("SC")
    mid = Decimal(midpoint)
    if mid <= BASE:
        return Decimal(0)
    if mid <= TOP_3:
        return _w((mid - BASE) * Decimal("0.03"))
    return _w(mid * Decimal("0.06") - CONSTANT)


def tax_on_income(income):
    require_state_package("SC")
    income = money(str(income)) if not isinstance(income, Decimal) else income
    if income < 0:
        raise ValueError("South Carolina SC1040 income subject to tax cannot be negative.")
    income = _w(income)
    if income >= 100000:
        return _w(income * Decimal("0.06") - CONSTANT)
    width = 50 if income < 7000 else 100
    low = (income // width) * width
    return tax_from_midpoint(Decimal(low) + Decimal(width) / 2)


STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
_P = "South Carolina SC1040"
_ADD = form_lines("a State tax addback, if itemized; b Out-of-state losses; c National Guard and Reserve expenses; "
                  "d Other states' bond interest; e Other additions")
_SUB = form_lines("f State tax refund; g Total and permanent disability income; h Out-of-state income or gain; "
                  "i 44% of net long-term gain, if not computed; j Volunteer deductions; k Future Scholar or tuition prepayment; "
                  "l I-335 line 5, if not computed; m U.S. government interest; n National Guard or Reserve pay; o Social security, railroad retirement; "
                  "s Subsistence allowance; u Consumer protection services; v Other subtractions")
RETIREMENT = rows(("age", "Age at the end of 2025", "count"), ("retirement_income", "Qualified retirement income (not military)"),
                  ("military_income", "Military retirement income"), limit=2)
SURVIVING = rows(("deceased_age", "Age the deceased spouse would have been", "count"), ("retirement_income", "Retirement income received"),
                 ("military_income", "Military retirement received"))
SHARED_TABLES = {"active_trade": sch.ACTIVE_TRADE, "retirement": RETIREMENT, "surviving_spouse": SURVIVING, "other_states": sch.OTHER_STATES,
                 "tax_credits": sch.CREDITS, "more_tax_credits": sch.MORE_CREDITS, "tuition": sch.TUITION, "state_tax": sch.STATE_TAX}
SHARED_CAPTIONS = {
    "active_trade": "Form I-335: active trade or business income (3%)", "retirement": "Retirement and age 65: you, then your spouse",
    "surviving_spouse": "Retirement income from a deceased spouse's plan", "net_long_term_gain": "Net long-term gain less net short-term loss",
    "dependents": "Dependents on the federal return", "dependents_under_6": "Dependents under 6 at year end",
    "lump_sum_tax": "Line 7: SC4972 lump-sum tax", "business_income_tax": "Line 8: I-335 tax, if not computed", "catastrophe_tax": "Line 9: catastrophe savings tax",
    "child_care_expense": "Line 11: federal child care expense", "qualifying_children": "Line 11: qualifying persons",
    "lower_earner_qualified_income": "Line 12: lower earner's qualified SC earned income", "other_states": "SC1040TC: tax paid to other states",
    "tax_credits": "SC1040TC lines 2-5", "more_tax_credits": "SC1040TC lines 6-15", "other_nonrefundable_credits": "Line 13, if no SC1040TC entries",
    "tuition": "Form I-319: one student", "tuition_credit": "Line 21: I-319 credit for other students", "sc_withholding": "Line 16: SC tax withheld",
    "estimated_payments": "Line 17: estimated tax", "extension_payment": "Line 18: paid with extension", "real_estate_withholding": "Line 19: I-290 real estate withholding",
    "other_sc_withholding": "Line 20: withholding on 1099s", "anhydrous_credit": "Line 22a: I-333", "milk_credit": "Line 22b: I-334",
    "classroom_credit": "Line 22c: I-360 teacher expenses", "parental_credit": "Line 22d: I-361", "use_tax": "Line 26: use tax",
    "credit_to_next_year": "Line 27: credit to 2026", "contributions": "Line 28: check-offs", "penalties": "Line 32: penalties",
    "interest": "Line 32: interest", "underpayment_penalty": "Line 33: SC2210 penalty", "state_tax": "State tax addback worksheet",
}
ENTRY_CHOICES = {"filing_status": STATUSES}
ENTRY_TABLES = {"additions": _ADD, "subtractions": _SUB, **SHARED_TABLES}
ENTRY_CAPTIONS = {"federal_taxable_income": "Line 1: federal taxable income (may be negative)", "additions": "Lines a-e: additions",
                  "subtractions": "Lines f-w: subtractions", **SHARED_CAPTIONS}


def _a(label, v):
    return nonneg(_P, label, v)


def typed_lines(value, table, total, out):
    """{line: amount} for the lines of `table` stored in `out`, or a typed total stored as `total`."""
    require_state_package("SC")
    if not isinstance(value, dict):
        out[total] = out.get(total, ZERO) + _a("line " + total, value)
        return
    allowed = [b.name for b in table.boxes]
    for line, v in value.items():
        if line not in allowed:
            raise ValueError(f"{_P} has no typed line {line}; use {', '.join(allowed)}.")
        if line in out:
            raise ValueError(f"{_P} line {line}: enter the amount or its worksheet, not both.")
        out[line] = _a("line " + line, v)


def finish(l, *, filing_status, proration=Decimal(1), child_care_expense="0", qualifying_children=0, lower_earner_qualified_income=None,
           other_nonrefundable_credits="0", other_states=(), tax_credits=None, more_tax_credits=(), lump_sum_tax="0", business_income_tax="0",
           catastrophe_tax="0", trade=None, sc_withholding="0", estimated_payments="0", extension_payment="0", real_estate_withholding="0",
           other_sc_withholding="0", tuition=None, tuition_credit="0", anhydrous_credit="0", milk_credit="0", classroom_credit="0",
           parental_credit="0", use_tax="0", credit_to_next_year="0", contributions="0", penalties="0", interest="0", underpayment_penalty="0",
           sc2210=None):
    """SC1040 lines 6-34 from line 5 in `l`; returns the nested schedules."""
    require_state_package("SC")
    nested = {}
    l["6"] = tax_on_income(l["5"])
    l["7"], l["8"], l["9"] = _a("line 7", lump_sum_tax), _a("line 8", business_income_tax), _a("line 9", catastrophe_tax)
    if trade:
        if l["8"]:
            raise ValueError(f"{_P} line 8: enter the I-335 or its tax, not both.")
        if l["5"] + trade.get("5", ZERO) <= TOP_3 and trade.get("7", ZERO) > 0:
            raise ValueError(f"{_P}: do not complete the I-335 when South Carolina taxable income is $17,830 or less.")
        l["8"], nested["i335"] = trade["9"], trade
    l["10"] = l["6"] + l["7"] + l["8"] + l["9"]
    care = _a("child care expense", child_care_expense)
    if care and filing_status == "mfs":
        raise ValueError("South Carolina SC1040 child and dependent care credit is not allowed for married filing separately.")
    l["11"] = min(Decimal(210 if count(_P, "qualifying children", qualifying_children) <= 1 else 420), _w(care * proration * Decimal("0.07")))
    l["12"] = ZERO
    if lower_earner_qualified_income not in (None, ""):
        if filing_status != "mfj":
            raise ValueError("South Carolina SC1040 two wage earner credit is for married filing jointly only.")
        lower = _a("lower earner qualified earned income", lower_earner_qualified_income)
        l["12"] = min(Decimal(350), _w(min(Decimal(50000), lower) * Decimal("0.007")))
    l["13"] = _a("line 13", other_nonrefundable_credits)
    if other_states or tax_credits or more_tax_credits:
        if l["13"]:
            raise ValueError(f"{_P} line 13: enter the SC1040TC credits or the total, not both.")
        nested["sc1040tc"] = tc = sch.credits(_P, l["10"], other_states, tax_credits, more_tax_credits)
        l["13"] = tc["18"]
    l["14"] = l["11"] + l["12"] + l["13"]
    l["15"] = max(ZERO, l["10"] - l["14"])
    for line, v in (("16", sc_withholding), ("17", estimated_payments), ("18", extension_payment), ("19", real_estate_withholding),
                    ("20", other_sc_withholding), ("21", tuition_credit), ("22a", anhydrous_credit), ("22b", milk_credit),
                    ("22c", classroom_credit), ("22d", parental_credit), ("26", use_tax), ("27", credit_to_next_year), ("28", contributions),
                    ("33", underpayment_penalty)):
        l[line] = _a("line " + line, v)
    if l["22c"] > (800 if filing_status == "mfj" else 400):
        raise ValueError(f"{_P} line 22c: the teacher expense credit is at most $400 for each teacher.")
    if tuition:
        nested["i319"] = student = sch.tuition_credit(_P, **tuition)
        l["21"] += student["9"]
    l["22"] = l["22a"] + l["22b"] + l["22c"] + l["22d"]
    l["23"] = sum((l[str(i)] for i in range(16, 23)), ZERO)
    l["24"], l["25"] = max(ZERO, l["23"] - l["15"]), max(ZERO, l["15"] - l["23"])
    if sc2210 is not None:
        from taxora.state_sc_2210 import compute_sc2210
        given = {**sc2210}
        if set(given) & {"line1", "line2", "line5"}:
            raise ValueError("South Carolina SC2210 takes its tax, credits and withholding from this SC1040.")
        if l["33"]:
            raise ValueError(f"{_P} line 33: enter the penalty or the SC2210, not both.")
        nested["sc2210"] = form = compute_sc2210(line1=l["15"], line2=l["21"] + l["22"], line5=l["16"] + l["19"] + l["20"], **given)
        l["33"] = form["penalty"]
    l["29"] = l["26"] + l["27"] + l["28"]
    refund = max(ZERO, l["24"] - l["29"])
    from_refund = min(refund, l["33"])          # line 33 instructions: a refund is reduced by the penalty
    l["30"] = refund - from_refund
    l["31"] = l["25"] + max(ZERO, l["29"] - l["24"])
    l["32"] = _a("line 32 penalties", penalties) + _a("line 32 interest", interest)
    l["34"] = l["31"] + l["32"] + l["33"] - from_refund
    return nested


def lined(l):
    require_state_package("SC")
    return {"line" + k: Decimal(v).quantize(ZERO) for k, v in l.items()}


def compute_sc1040(*, filing_status, federal_taxable_income, additions="0", state_tax=None, subtractions="0", net_long_term_gain="0", active_trade=None,
                   retirement=(), surviving_spouse=(), dependents=0, dependents_under_6=0, part_year_or_nonresident=False, reviewed=False, **rest):
    require_state_package("SC")
    if not reviewed:
        raise ValueError("South Carolina SC1040 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("South Carolina SC1040: a part-year resident or nonresident uses SC1040 with Schedule NR.")
    status(_P, filing_status, STATUSES)
    fti = signed(federal_taxable_income)
    l = {"1": max(ZERO, fti)}
    adds, subs = {}, {}
    if state_tax:
        adds["a"] = sch.state_tax_addback(_P, filing_status == "mfs", **state_tax)
    typed_lines(additions, _ADD, "2", adds)
    subs["i"] = _w(_a("net long-term gain", net_long_term_gain) * Decimal("0.44"))
    trade = sch.active_trade(_P, **active_trade) if active_trade else None
    if trade:
        subs["l"] = max(ZERO, trade.get("5", ZERO))
    if retirement or surviving_spouse:
        found = retirement_and_age_deductions(people=retirement, surviving=surviving_spouse, joint=filing_status == "mfj", reviewed=True)
        subs.update({f"{k[0]}-{k[1]}": v for k, v in found.items() if k != "total"})
    kids = dependent_deductions(dependents=dependents, dependents_under_6=dependents_under_6, reviewed=True)
    subs["t"], subs["w"] = kids["t"], kids["w"]
    subs["r"] = max(ZERO, -fti)
    subs = {k: v for k, v in subs.items() if v}
    typed_lines(subtractions, _SUB, "4", subs)
    limit = 1000 if filing_status == "mfj" or kids["w"] else 300
    if subs.get("u", ZERO) > limit:
        raise ValueError(f"{_P} line u: consumer protection services are limited to $300, or $1,000 for a joint return or one with dependents.")
    l.update({**adds, **subs, "2": sum(adds.values(), ZERO), "4": sum(subs.values(), ZERO)})
    l["3"] = l["1"] + l["2"]
    l["5"] = max(ZERO, l["3"] - l["4"])
    nested = finish(l, filing_status=filing_status, trade=trade, **rest)
    return {**lined(l), **nested}


compute_sc1040.__signature__ = with_parameters(compute_sc1040, finish, ('l', 'filing_status', 'proration', 'trade'))


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS = _record(("a", "4/15/25"), ("b", "6/15/25"), ("c", "9/15/25"), ("d", "1/15/26"))
ENTRY_TABLES = {**ENTRY_TABLES, "sc2210": _record(
    ("prior_year_tax", "Line 7: 2024 tax (blank with no 2024 return)"),
    ("prior_year_agi", "2024 adjusted gross income"),
    ("married_filing_separately", "Married filing separately for 2025", "bool"),
    ("prior_year_full_12_months", "The 2024 tax year was a full 12 months", "bool"),
    ("farmer", "Farmer or fisherman (two-thirds of gross income)", "bool"),
    ("farmer_paid_by_march_1", "Farmer or fisherman who filed and paid by March 1, 2026", "bool"),
    ("balance_paid_by_january_31", "Return filed and tax paid by January 31, 2026", "bool"),
    ("annualized_installments", "Box C: line 9 from Schedule AI line 27", _COLS),
    ("estimated_payments", "Line 10: estimated tax paid by each date", _COLS),
    ("withheld", "Box D: tax actually withheld by each date", _COLS),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("waiver", "Box B: penalty waived"))}
