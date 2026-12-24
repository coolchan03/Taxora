"""Oklahoma 2025 Form 511 (resident, all pages) and Form 511-NR (nonresident and part-year), with Schedules A to G and 511-NR-1.

Sources (pinned in data/ok-2025-sources-sha256.json): 511-Pkt-2025.pdf (form pages 42-49, instructions pages 8-26) and 511-NR-Pkt-2025.pdf (form pages
45-52, instructions pages 8-30). Whole dollars; percentages are kept to two decimals of a percent (the form does not say how many) and stop at 100%.
  511: 7 = 1 - 2 - 4 + 6; standard deduction $6,350 / $9,350 / $12,700; exemptions $1,000 each; with line 4 income both are prorated (511-E).
  511-D: itemized deductions less state income or sales tax; more than $17,000 beside medical and charity is limited to $17,000 plus those two.
  511-F: greater of 20% of the federal child care credit and 5% of the federal child tax credit, prorated; none above $100,000 of federal AGI.
  511-G: 5% of the earned income credit from Form 511-EIC, prorated.
  511-NR: tax on all-source income (line 16) x Oklahoma AGI / all-source AGI (line 17). Nonresidents get no other-state or earned income credit,
  and the child credit only when military.
  Schedule A lines 5 and 6: at most $10,000 of government and other retirement income together for each person.
Refused: unreviewed input, unknown status, both spouses' limits exceeded, itemized amounts without electing them, refund uses above the overpayment.
Entered, not computed: Schedule A-C amounts, credits from other forms (Form 511-TX is figured when its states are given as
other_states, state_ok_511tx), the 511-EIC figure, delinquency penalty and interest, and estimated-tax
interest unless Form OW-8-P is given as ow8p (state_ok_ow8p).
Donations (H) are entered as the line 36 total. Amended-return explanations (511-I / 511-NR-H) print blank.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, whole
from taxora._state_sheet import REQUIRED, ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_ok_form511 import STANDARD, tax_2025

STATUSES = tuple(STANDARD)
ENTRY_CHOICES = {"residency": ("nonresident", "part_year")}
_D = ("d1 federal itemized deductions; d2 state income or sales tax in federal itemized; d4 federal medical deduction; d5 federal charity deduction; ")
_F = "f1 federal child care credit; f3 federal child tax credit; g1 earned income credit from form 511 eic; "


def _percent(top, bottom):
    return ratio(top, bottom, 4) * 100


def _itemized(p, l, itemize):
    if not itemize:
        if l["d1"] or l["d2"] or l["d4"] or l["d5"]:
            raise ValueError(f"{p} itemized amounts are entered but the return uses the standard deduction. Mark itemize, or clear them.")
        return None
    l["d3"] = max(ZERO, l["d1"] - l["d2"])
    l["d6"] = max(ZERO, l["d3"] - l["d4"] - l["d5"])
    if l["d6"] > 17000:
        l["d9"], l["d10"] = l["d4"], l["d5"]
        l["d11"] = 17000 + l["d9"] + l["d10"]
    else:
        l["d11"] = l["d3"]
    return l["d11"]


def _child(l, agi, state_agi):
    """Lines F1-F7. None above $100,000 of federal adjusted gross income."""
    l["f2"], l["f4"] = whole(l["f1"] * Decimal("0.20")), whole(l["f3"] * Decimal("0.05"))
    l["f5"] = max(l["f2"], l["f4"])
    l["f8"], l["f9"], l["f6"] = state_agi, agi, _percent(state_agi, agi)
    l["f7"] = ZERO if agi > 100000 else whole(l["f5"] * l["f6"] / 100)
    return l["f7"]


def _earned(l, agi, state_agi):
    l["g2"] = whole(l["g1"] * Decimal("0.05"))
    l["g5"], l["g6"], l["g3"] = state_agi, agi, _percent(state_agi, agi)
    l["g4"] = whole(l["g2"] * l["g3"] / 100)
    return l["g4"]


def _uet(p, l, ow8p, tax, credits, withholding, payments):
    """Line 40 from Form OW-8-P when it is given."""
    if ow8p is None:
        return
    from taxora.state_ok_ow8p import compute_ow8p
    given = {**ow8p}
    if set(given) & {"line1", "line2", "line5", "payments_total"}:
        raise ValueError(f"Oklahoma OW-8-P takes its tax, credits, withholding and payments from this {p}.")
    if l["40"]:
        raise ValueError(f"{p} line 40: enter the interest or the OW-8-P, not both.")
    l["ow8p"] = compute_ow8p(line1=tax, line2=credits, line5=withholding, payments_total=payments, **given)
    l["40"] = l["ow8p"]["penalty"]


def _other_states(p, l, other_states, line, agi, tax):
    """The line for Form 511-TX, figured when its states are given."""
    if not other_states:
        return
    from taxora.state_ok_511tx import compute_511tx
    if l[line]:
        raise ValueError(f"{p} line {line}: enter the credit or the Form 511-TX states, not both.")
    l["511tx"] = compute_511tx(oklahoma_agi=agi, oklahoma_tax=tax, states=other_states)
    l[line] = l["511tx"]["total"]


def _finish(p, l, balance):
    """Lines 31 to 42, the same on both forms."""
    first = 21 if balance == "20" else 24
    l["31"] = total(l, *(str(n) for n in range(first, 31)))
    if l["32"] > l["31"]:
        raise ValueError(f"{p} line 32 cannot be more than the line 31 payments.")
    l["33"] = l["31"] - l["32"]
    l["34"] = max(ZERO, l["33"] - l[balance])
    # Line 40 instructions: with an overpayment, line 40 comes off line 34 before lines 35 and 36; any excess goes to 42.
    left, excess = max(ZERO, l["34"] - l["40"]), max(ZERO, l["40"] - l["34"])
    l["h3"] = l["36"]
    l["37"] = l["35"] + l["36"]
    if l["37"] > left:
        raise ValueError(f"{p} lines 35 and 36 cannot be more than the line 34 overpayment less line 40.")
    l["38"] = left - l["37"]
    l["39"] = max(ZERO, l[balance] - l["33"])
    l["42"] = l["39"] + excess + l["41a"] + l["41b"]


@sheet("OK", "Oklahoma Form 511", "1 federal agi; 2 subtractions schedule a; 4 out of state income except wages; 6 additions schedule b; 8 adjustments schedule c; "
       + _D + _F + "14b other taxes; 16 credit for tax paid to another state 511 tx; 17 other credits 511 cr; 19 use tax; 21 withholding; 22 estimated payments; "
       "23 extension payment; 24 low income property tax credit; 25 sales tax relief credit; 26 natural disaster credit; 27 form 578 credit; "
       "29 homeschool credit; 30 paid with original return; 32 earlier overpayment; 35 applied to 2026; 36 donations; 40 estimated tax interest; "
       "41a delinquent penalty; 41b delinquent interest", signed="1 4", filing_status=REQUIRED, exemptions=1, itemize=False, ow8p=None,
       other_states=None)
def compute_511(l, filing_status, exemptions, itemize, ow8p, other_states):
    require_state_package("OK")
    p = "Oklahoma Form 511"
    if filing_status not in STATUSES:
        raise ValueError(f"{p} filing status must be one of {', '.join(STATUSES)}.")
    n = count(p, "exemptions", exemptions)
    l["3"] = l["1"] - l["2"]
    l["5"] = l["3"] - l["4"]
    l["7"] = l["5"] + l["6"]
    l["9"] = l["7"] - l["8"]
    deduction = _itemized(p, l, itemize)
    deduction = Decimal(STANDARD[filing_status]) if deduction is None else deduction
    if l["4"]:
        l["e1"], l["e2"] = deduction, Decimal(1000 * n)
        l["e3"] = l["e1"] + l["e2"]
        l["e7"], l["e8"] = l["7"], l["3"]
        l["e4"] = _percent(l["7"], l["3"])
        l["12"] = l["e5"] = whole(l["e3"] * l["e4"] / 100)
    else:
        l["10"], l["11n"], l["11"] = deduction, Decimal(n), Decimal(1000 * n)
        l["12"] = l["10"] + l["11"]
    l["13"] = max(ZERO, l["9"] - l["12"])
    l["14a"] = tax_2025(filing_status, l["13"])
    l["14"] = l["14a"] + l["14b"]
    l["15"] = _child(l, l["1"], l["7"])
    _other_states(p, l, other_states, "16", l["7"], l["14"])
    l["18"] = max(ZERO, l["14"] - l["15"] - l["16"] - l["17"])
    l["20"] = l["18"] + l["19"]
    l["28"] = _earned(l, l["1"], l["7"])
    _uet(p, l, ow8p, l["14"], l["15"] + l["16"] + l["17"] + total(l, *(str(n) for n in range(24, 30))), l["21"], l["22"] + l["23"])
    _finish(p, l, "20")


@sheet("OK", "Oklahoma Schedules 511-A, B and C", "a1 us government interest; a2 taxable social security; a3 civil service in lieu of social security; "
       "a4 military retirement; a5 government retirement; a6 other retirement; a7 railroad retirement; a8 depletion; a9 net operating loss; "
       "a10 exempt tribal income; a11 exempt government obligation gains; a12 capital gain deduction 561; a13 state tax refund; a14 electing pte income; "
       "a15 bonus depreciation deduction; a16 venture capital investment; a17 other subtractions; b1 municipal bond interest; b2 out of state losses; "
       "b3 lump sum distributions; b4 federal net operating loss; b5 depletion recapture; b6 529 recapture; b7 electing pte loss; "
       "b8 bonus depreciation addback; b9 other additions; c1 military pay; c2 disability deduction; c3 529 contributions; c4 foster care; "
       "c5 private school credit in income; c6 other adjustments", people_with_retirement_income_count=1, joint_return=False)
def compute_511_schedules(l, people_with_retirement_income_count, joint_return):
    require_state_package("OK")
    _limits("Oklahoma Schedule 511", l, people_with_retirement_income_count, joint_return, "")
    l["a18"] = total(l, *(f"a{n}" for n in range(1, 18)))
    l["b10"] = total(l, *(f"b{n}" for n in range(1, 10)))
    l["c7"] = total(l, *(f"c{n}" for n in range(1, 7)))


def _limits(p, l, people, joint, suffix):
    people = count(p, "people with retirement income", people, 2)
    if l["a5" + suffix] + l["a6" + suffix] > 10000 * people:
        raise ValueError(f"{p} retirement lines 5 and 6 together cannot be more than $10,000 for each person with retirement income.")
    if l["c3"] > (20000 if joint else 10000):
        raise ValueError(f"{p} 529 contributions cannot be more than $10,000 ($20,000 on a joint return).")


@sheet("OK", "Oklahoma Form 511-NR", "1 oklahoma source income; 2 federal agi; 3a additions federal column; 3b additions oklahoma column; 5a subtractions federal column; "
       "5b subtractions oklahoma column; 8 adjustments; " + _D + _F + "14b health savings account tax; 18r recapture or installment added to line 18; "
       "19 credit for tax paid to another state 511 tx; 20 other credits 511 cr; 22 use tax; 24 withholding; 25 estimated payments; 26 extension payment; "
       "27 form 578 credit; 29 homeschool credit; 30 paid with original return; 32 earlier overpayment; 35 applied to 2026; 36 donations; "
       "40 estimated tax interest; 41a delinquent penalty; 41b delinquent interest", signed="1 2", filing_status=REQUIRED, residency="nonresident",
       exemptions=1, itemize=False, nonresident_military=False, ow8p=None, other_states=None)
def compute_511nr(l, filing_status, residency, exemptions, itemize, nonresident_military, ow8p, other_states):
    require_state_package("OK")
    p = "Oklahoma Form 511-NR"
    if filing_status not in STATUSES:
        raise ValueError(f"{p} filing status must be one of {', '.join(STATUSES)}.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise ValueError(f"{p} residency must be nonresident or part_year. A full-year resident uses Form 511.")
    if residency == "nonresident":
        if l["19"] or l["g1"]:
            raise ValueError(f"{p} a nonresident cannot claim line 19 or the earned income credit.")
        if (l["f1"] or l["f3"]) and not nonresident_military:
            raise ValueError(f"{p} a nonresident can claim the child credit only when in the military.")
    n = count(p, "exemptions", exemptions)
    l["4a"], l["4b"] = l["2"] + l["3a"], l["1"] + l["3b"]
    l["6"], l["7"] = l["4b"] - l["5b"], l["4a"] - l["5a"]
    l["9"] = l["9c"] = l["7"] - l["8"]
    deduction = _itemized(p, l, itemize)
    l["10"] = Decimal(STANDARD[filing_status]) if deduction is None else deduction
    l["11n"], l["11"] = Decimal(n), Decimal(1000 * n)
    l["12"] = l["10"] + l["11"]
    l["13"] = max(ZERO, l["9"] - l["12"])
    l["14a"] = tax_2025(filing_status, l["13"])
    l["14"] = l["14a"] + l["14b"]
    l["15"] = _child(l, l["2"], l["7"])
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17a"], l["17b"], l["17"] = l["6"], l["7"], _percent(l["6"], l["7"])
    l["18"] = whole(l["16"] * l["17"] / 100) + l["18r"]
    if other_states and residency == "nonresident":
        raise ValueError(f"{p} line 19: a nonresident does not qualify for the credit for tax paid to another state.")
    _other_states(p, l, other_states, "19", l["6"], l["18"])
    l["21"] = max(ZERO, l["18"] - l["19"] - l["20"])
    l["23"] = l["21"] + l["22"]
    l["28"] = _earned(l, l["2"], l["6"])
    _uet(p, l, ow8p, l["18"], l["19"] + l["20"] + total(l, *(str(n) for n in range(27, 30))), l["24"], l["25"] + l["26"])
    _finish(p, l, "23")
    l["31c"] = l["31"]


_NR1 = {"1": "wages", "2": "interest", "3": "dividends", "4": "ira distributions", "5": "pensions", "6": "social security", "7": "capital gain", "8": "state tax refunds",
        "9": "alimony received", "10": "business income", "11": "other gains", "12": "rents partnerships s corps", "13": "farm income", "14": "unemployment",
        "15": "other income", "17": "federal adjustments"}


@sheet("OK", "Oklahoma Schedule 511-NR-1", "; ".join(f"{n}a federal {w}; {n}b oklahoma {w}" for n, w in _NR1.items()),
       signed=" ".join(f"{n}{c}" for n in (7, 10, 11, 12, 13, 15) for c in "ab"))
def compute_511nr_1(l):
    """18 goes to Form 511-NR line 1, 19 to line 2."""
    require_state_package("OK")
    for c in "ab":
        l["16" + c] = total(l, *(f"{n}{c}" for n in range(1, 16)))
    l["18"], l["19"] = l["16b"] - l["17b"], l["16a"] - l["17a"]


_NRA = ("municipal bond interest", "lump sum distributions", "federal net operating loss", "depletion recapture", "529 recapture", "electing pte loss",
        "bonus depreciation addback", "other additions")
_NRB = ("us government interest", "taxable social security", "civil service in lieu of social security", "military retirement", "government retirement",
        "other retirement", "railroad retirement", "additional depletion", "net operating loss", "exempt tribal income", "exempt government obligation gains",
        "nonresident military wages", "capital gain deduction 561 nr", "state tax refund", "electing pte income", "bonus depreciation deduction",
        "venture capital investment", "other subtractions")


def _pairs(letters, names, skip=()):
    return "; ".join(f"{n}{letters}{c} {words} {w}" for n, w in enumerate(names, 1) for c, words in (("a", "federal"), ("b", "oklahoma")) if f"{n}{c}" not in skip)


@sheet("OK", "Oklahoma Schedules 511-NR-A, B and C", _pairs("a", _NRA) + "; " + _pairs("s", _NRB, ("12b",)) + "; c1 military pay; c2 disability deduction; "
       "c3 529 contributions; c4 foster care; c5 private school credit in income; c6 other adjustments", people_with_retirement_income_count=1, joint_return=False)
def compute_511nr_schedules(l, people_with_retirement_income_count, joint_return):
    """Schedule A boxes are 1aa (federal) and 1ab (Oklahoma); Schedule B boxes are 1sa and 1sb."""
    require_state_package("OK")
    p = "Oklahoma Schedule 511-NR"
    _limits(p, {**l, "a5": l["5sa"], "a6": l["6sa"]}, people_with_retirement_income_count, joint_return, "")
    for c in "ab":
        l["9a" + c] = total(l, *(f"{n}a{c}" for n in range(1, 9)))
        l["19s" + c] = total(l, *(k for k in (f"{n}s{c}" for n in range(1, 19)) if k in l))
    l["c7"] = total(l, *(f"c{n}" for n in range(1, 7)))


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS = _record(("a", "April 15"), ("b", "June 15"), ("c", "September 15"), ("d", "January 15"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "ow8p": _record(
    ("prior_year_tax", "Line 7: 2024 tax liability"),
    ("prior_year_return_required", "A 2024 Oklahoma return was required", "bool"),
    ("payments", "Estimated and later tax payments with their dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("withheld", "Line 10a: tax withheld by each due date, if not equal", _COLS),
    ("annualized_installments", "Line 9: OW-8-P-SUP-I installments", _COLS),
    ("return_filed_on", "Date the return was filed (YYYY-MM-DD), if before April 15, 2026")),
    "other_states": _tuples(("state", "Other state"), ("personal_services", "Line 1: personal service income taxed by both"),
                            ("other_state_income", "Other state's total income"), ("other_state_tax", "Other state's total tax (not withholding)"))}
