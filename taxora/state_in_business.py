"""Indiana business returns, 2025: IT-20, IT-20S and IT-65 with Schedule E, IT-20NOL, Schedule Composite and Schedule PTET.

Official forms and booklets (8-25), hash-pinned in data/in-2025-sources-sha256.json. Corporate rate 4.9 percent, individual rate 3 percent.
Percentages are entered and kept as percents with two decimals, as the forms ask. Interest and penalties are entered.
Not built: Schedule E-7 (interstate transportation), Schedule Composite-COR, IT-20 Schedule F detail (its two totals are entered).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, span, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CORPORATE_RATE, INDIVIDUAL_RATE = Decimal("0.049"), Decimal("0.03")


def _percent(top, bottom):
    return min(Decimal(100), Decimal(top) * 100 / Decimal(bottom)).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")


def _entered_percent(value):
    share = Decimal(str(value)).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
    if not 0 <= share <= 100:
        raise refuse('State IN Business', 'n/a', "The Indiana apportionment percent must be between 0 and 100.", "The Indiana apportionment percent must be between 0 and 100.")
    return share


@sheet("IN", "Indiana Schedule E", "1a shipped to indiana from within; 2a shipped to indiana from outside; 3a sales to the us government; 5a interest receipts; "
       "6a other receipts; 7a insurance premiums; 8b receipts everywhere")
def compute_schedule_e(l):
    """Single sales factor. 9 is a percent for IT-20 line 16d, IT-20S line 4 or IT-65 line 4. Line 4A ended in 2016."""
    require_state_package("IN")
    l["8a"] = total(l, "1a", "2a", "3a", "5a", "6a", "7a")
    if not l["8b"] or l["8a"] > l["8b"]:
        raise refuse('State IN Business', '8B', "Indiana Schedule E line 8B (receipts everywhere) must be entered and at least as large as line 8A.", "Indiana Schedule E line 8B (receipts everywhere) must be entered and at least as large as line 8A.")
    l["9"] = _percent(l["8a"], l["8b"])


@sheet("IN", "Form IT-20", "1 federal taxable income; 2 qualifying dividends deduction; 4-10 addback or deduction; 12 foreign source dividends it 20fsd; "
       "14 all source nonbusiness income schedule f; 18 indiana nonbusiness income schedule f; 20 loss deduction it 20nol; 24 use tax; "
       "25 college credit cc 40; 26 research credit; 27 enterprise zone employment credit; 28 enterprise zone loan credit; 29 certified credits in occ; "
       "30 other credit; 31 second other credit; 34a-34d estimated payment quarter; 35 overpayment credit; 36 extension payment; 37 other payments; "
       "38 edge credit; 39 edge r credit; 42 underpayment penalty it 2220; 43 interest; 44 late penalty; 48 overpayment applied to 2026",
       signed="1 4 5 6 7 8 9 10 14 18", indiana_percent="100")
def compute_it20(l, indiana_percent):
    """indiana_percent: Schedule E line 9; leave 100 when all business is in Indiana. Deductions on lines 4-10 are negative."""
    require_state_package("IN")
    l["3"] = l["1"] - l["2"]
    l["11"] = l["3"] + span(l, "4", "10")
    l["13"] = l["11"] - l["12"]
    l["15"] = l["13"] - l["14"]
    l["16d"] = _entered_percent(indiana_percent)
    l["17"] = whole(l["15"] * l["16d"] / 100)
    l["19"] = l["17"] + l["18"]
    at_most("Form IT-20", l, "20", max(ZERO, l["19"]), "line 19")
    l["21"] = l["19"] - l["20"]
    l["22"] = max(ZERO, l["21"])
    l["23"] = whole(l["22"] * CORPORATE_RATE)
    l["32"] = span(l, "25", "31")
    if l["32"] > l["23"]:
        raise refuse('State IN Business', '25', "Form IT-20 credits (lines 25 to 31) cannot be more than the tax on line 23. Lower the credits used this year.", "Form IT-20 credits (lines 25 to 31) cannot be more than the tax on line 23. Lower the credits used this year.")
    l["33"] = l["23"] + l["24"] - l["32"]
    l["34"] = total(l, "34a", "34b", "34c", "34d")
    l["40"] = span(l, "35", "39") + l["34"]
    l["41"] = max(ZERO, l["33"] - l["40"])
    owed = total(l, "33", "42", "43", "44")
    l["45"] = max(ZERO, owed - l["40"])
    l["46"] = max(ZERO, l["40"] - owed)
    at_most("Form IT-20", l, "48", l["46"], "the overpayment on line 46")
    l["47"] = l["46"] - l["48"]


@sheet("IN", "Schedule IT-20NOL", "1 business income it 20 line 15; 2 foreign source dividends line 12; 3 federal loss modifications; "
       "4 development authority contributions; 5 modification counted twice; 9 indiana nonbusiness income; " +
       "; ".join(f"a{i} loss used in carryover year {i}" for i in range(1, 21)), signed="1 3 9", indiana_percent="100")
def compute_it20nol(l, indiana_percent):
    """One loss year. Line 10 negative is the loss. a = used in each later year, b = balance left; a loss lasts 20 years."""
    require_state_package("IN")
    l["6"] = total(l, "1", "2", "3", "4") - l["5"]
    l["7"] = _entered_percent(indiana_percent)
    l["8"] = whole(l["6"] * l["7"] / 100)
    l["10"] = l["8"] + l["9"]
    l["b0"] = left = max(ZERO, -l["10"])
    for i in range(1, 21):
        if l[f"a{i}"] > left:
            raise refuse('State IN Business', 'n/a', f"Schedule IT-20NOL carryover year {i} uses more loss than is left ({left:,}).", f"Schedule IT-20NOL carryover year {i} uses more loss than is left ({left:,}).")
        left -= l[f"a{i}"]
        l[f"b{i}"] = left


def _pay(l, prefix, tax, credits, due, interest, penalty, amount, refund):
    l[due] = l[tax] - total(l, *credits)
    owed = l[due] + l[interest] + l[penalty]
    l[amount], l[refund] = max(ZERO, owed), max(ZERO, -owed)


@sheet("IN", "Form IT-20S", "1 net income schedule k; 2a-2e addback or deduction; 2f additional sheets; 5 lifo recapture; 6 excess net passive income; "
       "7 built in gains; 10 loss before conversion; 14 use tax; 15 composite tax; 16 pass through entity tax; 18 withholding and ptet from other entities; "
       "19 composite withholding payments; 20 other payments; 21 edge credit; 22 edge r credit; 23 certified credits; 25 interest; 26 penalty",
       signed="1 2a 2b 2c 2d 2e 2f", indiana_percent="100")
def compute_it20s(l, indiana_percent):
    """15 is Schedule Composite line 15G, 16 is Schedule PTET line 24D. An overpayment is refunded; it cannot be carried forward."""
    require_state_package("IN")
    l["3"] = l["1"] + total(l, *("2" + c for c in "abcdef"))
    l["4"] = _entered_percent(indiana_percent)
    l["8"] = total(l, "5", "6", "7")
    l["9"] = whole(l["8"] * l["4"] / 100)
    at_most("Form IT-20S", l, "10", l["9"], "line 9")
    l["11"] = l["9"] - l["10"]
    l["13"] = whole(l["11"] * CORPORATE_RATE)
    l["17"] = total(l, "13", "14", "15", "16")
    _pay(l, "Form IT-20S", "17", ("18", "19", "20", "21", "22", "23"), "24", "25", "26", "27", "28")


@sheet("IN", "Form IT-65", "1 net income schedule k; 2a-2c addback or deduction; 2d additional sheets; 5 use tax; 6a composite tax; 6b composite cor tax; "
       "6c pass through entity tax; 8 withholding and ptet from other entities; 9 composite withholding payments; 10 other payments; 11 edge credit; "
       "12 edge r credit; 13 certified credits; 15 interest; 16 penalty", signed="1 2a 2b 2c 2d", indiana_percent="100")
def compute_it65(l, indiana_percent):
    """6a is Schedule Composite line 15G, 6b Composite-COR line 26E, 6c Schedule PTET line 24D. An overpayment is refunded."""
    require_state_package("IN")
    l["3"] = l["1"] + total(l, "2a", "2b", "2c", "2d")
    l["4"] = _entered_percent(indiana_percent)
    l["6d"] = total(l, "6a", "6b", "6c")
    l["7"] = l["5"] + l["6d"]
    _pay(l, "Form IT-65", "7", ("8", "9", "10", "11", "12", "13"), "14", "15", "16", "17", "18")


@sheet("IN", "Schedule Composite", "; ".join(f"c{i} owner {i} indiana income k1; e{i} owner {i} entity tax ptet; f{i} owner {i} county tax" for i in range(1, 13)) +
       "; 14d additional sheets state tax; 14e additional sheets ptet; 14f additional sheets county tax; 14g additional sheets total",
       signed=" ".join(f"c{i}" for i in range(1, 13)))
def compute_composite(l):
    """Nonresident individual owners. Leave c blank for an owner whose exception code (column A) means no tax. 15 goes to IT-20S line 15 or IT-65 line 6a."""
    require_state_package("IN")
    for i in range(1, 13):
        l[f"d{i}"] = whole(max(ZERO, l[f"c{i}"]) * INDIVIDUAL_RATE)
        l[f"g{i}"] = max(ZERO, l[f"d{i}"] - l[f"e{i}"]) + l[f"f{i}"]
    for c in "defg":
        l["13" + c] = total(l, *(f"{c}{i}" for i in range(1, 13)))
    l["15"] = l["13g"] + l["14g"]


@sheet("IN", "Schedule PTET", "; ".join(f"c{i} owner {i} income" for i in range(1, 22)) + "; 23 additional sheets", signed=" ".join(f"c{i}" for i in range(1, 22)))
def compute_ptet(l):
    """The elective entity tax at 3 percent of each owner's income (computation codes 01 to 03). 24 goes to IT-20S line 16 or IT-65 line 6c."""
    require_state_package("IN")
    for i in range(1, 22):
        l[f"d{i}"] = whole(max(ZERO, l[f"c{i}"]) * INDIVIDUAL_RATE)
    l["22"] = total(l, *(f"d{i}" for i in range(1, 22)))
    l["24"] = l["22"] + l["23"]
