"""South Carolina 2025 SC1040 with Schedule NR (nonresidents and part-year residents).

Sources (pinned in data/sc-2025-sources-sha256.json): SchNR_2025.pdf (Rev. 4/2/25), SchNRInstr_2025.pdf, SC1040_2025.pdf.
  16 = 1-15 and 30 = 17-28 in each column; 31 = 16 - 30; 42 = 33-41; 43 = 32 - 42; 44 = 31B + 43;
  45 = 31B / 31A to two decimal places (a whole percent, as in the booklet's 30% example), 0 to 100%;
  46 = deductions - state tax adjustment - other expenses; 47 = 45 x 46; 48 = 44 - 47, entered on SC1040 line 5 (not below zero).
  Column B: 17, 18, 25 and 27 = column A x 16B / 16A; 19 and 26 x South Carolina compensation share; 21-23 x self-employment share.
  SC1040 line 11 uses the federal expense x line 45.
Refused: unreviewed input, column B on lines 4 and 14, a South Carolina adjustment above the federal one, retirement, age 65 and
  dependent-under-6 deductions or credit for other states' tax for a full-year nonresident, a joint share without its two amounts.
Entered, not computed: which income belongs in column B, SC1040TC schedules. The preparer confirms that the home state gives nonresidents
  a child care credit before entering line 11.
"""
from decimal import Decimal

from taxora import state_sc_schedules as sch
from taxora import state_sc_sc1040 as sc
from taxora._state_lines import ZERO, form_lines, nonneg, ratio, signed, status, whole, with_parameters
from taxora.entry_state_tables import record
from taxora.release_scope import require_state_package
from taxora.state_sc_sc1040_worksheets import dependent_deductions, retirement_and_age_deductions
from .diagnostics import refuse

_P = "South Carolina Schedule NR"
RESIDENCY = ("nonresident", "part-year")
_INCOME = ("1 Wages; 2 Taxable interest; 3 Dividends; {}5 Alimony received; 6 Business income (loss); 7 Capital gain (loss); 8 Other gains (losses); "
           "9 IRA distributions; 10 Pensions and annuities; 11 Rents, partnerships, estates, trusts; 12 Farm income (loss); 13 Unemployment; {}15 Other income; ")
_LOSS = ("6", "7", "8", "11", "12", "15")
_BY_INCOME, _BY_PAY, _BY_BUSINESS = ("17", "18", "25", "27"), ("19", "26"), ("21", "22", "23")
ENTRY_CHOICES = {"filing_status": sc.STATUSES, "residency": RESIDENCY}
ENTRY_TABLES = {
    "federal": form_lines(_INCOME.format("4 State tax refunds; ", "14 Social security; ") + (
        "17 Educator expenses; 18 Reservists, artists, officials; 19 Health savings account; 20 Armed forces moving; 21 Half of self-employment tax; "
        "22 Self-employed plans; 23 Self-employed health insurance; 24 Early withdrawal penalty; 25 Alimony paid; 26 IRA deduction; "
        "27 Student loan interest; 28 Other adjustments")),
    "south_carolina": form_lines(_INCOME.format("", "") + "20 Moving into South Carolina; 24 Early withdrawal penalty; 28 Other adjustments; "
                                 "19 Health savings account, if not by share; 26 IRA deduction, if not by share"),
    "compensation": record(("south_carolina", "South Carolina pay for services"), ("federal", "All pay for services")),
    "self_employment": record(("south_carolina", "South Carolina self-employment income"), ("federal", "All self-employment income")),
    **sc.SHARED_TABLES,
}
ENTRY_CAPTIONS = {
    **sc.SHARED_CAPTIONS, "federal": "Column A: federal amounts", "south_carolina": "Column B: South Carolina amounts",
    "compensation": "Lines 19 and 26: share of pay", "self_employment": "Lines 21-23: share of self-employment income",
    "additions": "Line 32: South Carolina additions", "future_scholar": "Line 38: Future Scholar or tuition prepayment",
    "consumer_protection": "Line 40: consumer protection services", "other_subtractions": "Line 41: other subtractions",
    "deductions": "Line 46 Part I: federal standard or itemized deduction", "other_expenses": "Line 46 Part III: other expenses to take out",
    "state_tax": "Line 46 Part II: state tax worksheet, if itemized", "net_long_term_gain": "Line 34: SC net long-term gain less net short-term loss",
}


def _column(value, c, allowed, s):
    for line, v in value.items():
        if line not in allowed:
            raise refuse('State SC Schedule Nr', 'see message', f"{_P} column {c.upper()} has no typed line {line}.", f"{_P} column {c.upper()} has no typed line {line}.")
        s[line + c] = signed(v) if line in _LOSS else nonneg(_P, f"line {line}{c}", v)
    s["16" + c] = sum((s.get(f"{i}{c}", ZERO) for i in range(1, 16)), ZERO)


def _share(which, amounts):
    if not amounts:
        raise refuse('State SC Schedule Nr', 'n/a', f"{_P}: enter the South Carolina and total amounts for {which}.", f"{_P}: enter the South Carolina and total amounts for {which}.")
    ours, all_ = (nonneg(_P, which, amounts.get(k) or "0") for k in ("south_carolina", "federal"))
    if ours > all_:
        raise refuse('State SC Schedule Nr', 'n/a', f"{_P}: South Carolina {which} cannot be more than the total.", f"{_P}: South Carolina {which} cannot be more than the total.")
    return ours / all_ if all_ else ZERO


def compute_sc1040_nr(*, filing_status, residency, federal, south_carolina, deductions, compensation=None, self_employment=None, additions="0",
                      net_long_term_gain="0", retirement=(), surviving_spouse=(), dependents=0, dependents_under_6=0, future_scholar="0",
                      active_trade=None, consumer_protection="0", other_subtractions="0", state_tax=None, other_expenses="0", reviewed=False, **rest):
    require_state_package("SC")
    if not reviewed:
        raise refuse('State SC Schedule Nr', 'n/a', f"{_P} input must be reviewed.", f"{_P} input must be reviewed.")
    status(_P, filing_status, sc.STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    if residency == "nonresident":
        if retirement or surviving_spouse or str(dependents_under_6 or "0") != "0":
            raise refuse('State SC Schedule Nr', '35', f"{_P} lines 35-37 need South Carolina residence for part of the year.", f"{_P} lines 35-37 need South Carolina residence for part of the year.")
        if rest.get("other_states"):
            raise refuse('State SC Schedule Nr', 'n/a', f"{_P}: a nonresident cannot claim the credit for tax paid to another state.", f"{_P}: a nonresident cannot claim the credit for tax paid to another state.")
    s = {}
    _column(federal, "a", [b.name for b in ENTRY_TABLES["federal"].boxes], s)
    _column(south_carolina, "b", [b.name for b in ENTRY_TABLES["south_carolina"].boxes], s)
    by_income = min(Decimal(1), max(ZERO, s["16b"]) / s["16a"]) if s["16a"] > 0 else ZERO
    for lines, share in ((_BY_INCOME, lambda: by_income), (_BY_PAY, lambda: _share("pay", compensation)),
                         (_BY_BUSINESS, lambda: _share("self-employment income", self_employment))):
        for line in lines:
            if s.get(line + "a") and line + "b" not in s:
                s[line + "b"] = whole(s[line + "a"] * share())
    for i in range(17, 29):
        if s.get(f"{i}b", ZERO) > s.get(f"{i}a", ZERO):
            raise refuse('State SC Schedule Nr', 'see message', f"{_P} line {i}: the South Carolina adjustment cannot be more than the federal one.", f"{_P} line {i}: the South Carolina adjustment cannot be more than the federal one.")
    for c in "ab":
        s["30" + c] = sum((s.get(f"{i}{c}", ZERO) for i in range(17, 29)), ZERO)
        s["31" + c] = s["16" + c] - s["30" + c]
    s["32"] = n("32", additions)
    kids = dependent_deductions(dependents=dependents, dependents_under_6=dependents_under_6, reviewed=True)
    s["33"], s["37"] = kids["w"], kids["t"]
    s["34"] = whole(n("34", net_long_term_gain) * Decimal("0.44"))
    if retirement or surviving_spouse:
        found = retirement_and_age_deductions(people=retirement, surviving=surviving_spouse, joint=filing_status == "mfj", reviewed=True)
        s.update({line: found[k] for line, k in zip(("35a", "35b", "35c", "35d", "35e", "35f", "36a", "36b"),
                                                    ("p1", "p2", "p3", "p4", "p5", "p6", "q1", "q2"))})
    trade = sch.active_trade(_P, **active_trade) if active_trade else None
    s["38"], s["39"] = n("38", future_scholar), max(ZERO, trade.get("5", ZERO)) if trade else ZERO
    s["40"], s["41"] = n("40", consumer_protection), n("41", other_subtractions)
    if s["40"] > (1000 if filing_status == "mfj" or s["33"] else 300):
        raise refuse('State SC Schedule Nr', '40', f"{_P} line 40 is limited to $300, or $1,000 for a joint return or one with dependents.", f"{_P} line 40 is limited to $300, or $1,000 for a joint return or one with dependents.")
    s["42"] = sum((v for k, v in s.items() if k[:2] in ("33", "34", "35", "36", "37", "38", "39", "40", "41")), ZERO)
    s["43"] = s["32"] - s["42"]
    s["44"] = s["31b"] + s["43"]
    share = ratio(s["31b"], s["31a"], 2, cap=True)
    s["45"] = share * 100
    adjustment = sch.state_tax_addback(_P, filing_status == "mfs", **state_tax) if state_tax else ZERO
    s["46"] = max(ZERO, n("46", deductions) - adjustment - n("46 Part III", other_expenses))
    s["47"] = whole(s["46"] * share)
    s["48"] = s["44"] - s["47"]
    l = {"5": max(ZERO, s["48"])}
    nested = sc.finish(l, filing_status=filing_status, trade=trade, proration=share, **rest)
    return {**sc.lined(l), "schedule_nr": s, **nested}


compute_sc1040_nr.__signature__ = with_parameters(compute_sc1040_nr, sc.finish, ("l", "proration", "trade"))
