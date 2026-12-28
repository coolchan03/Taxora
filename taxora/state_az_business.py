"""Arizona business returns, 2025: Form 120 (corporation), 120S (S corporation) and 165 (partnership) with the apportionment schedule all three share.

Official forms and instructions (25), hash-pinned in data/az-2025-sources-sha256.json. Corporate tax is the greater of 4.9 percent and $50;
the elective pass-through entity (PTE) tax is 2.5 percent. Forms 300, 220/PTE, Schedules ACA and MSP and the owner schedules (K-1) are entered or left out.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, span, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CORPORATE_RATE, PTE_RATE, MINIMUM = Decimal("0.049"), Decimal("0.025"), Decimal(50)
_SIX = Decimal("0.000001")


def _decimal(value, what):
    share = Decimal(str(value or "0")).quantize(_SIX, rounding="ROUND_HALF_UP")
    if not 0 <= share <= 1:
        raise refuse('State AZ Business', 'n/a', f"{what} is a decimal between 0 and 1.", f"{what} is a decimal between 0 and 1.")
    return share


def _settle(l, tax, paid, due, over, extra, total_due, overpayment, applied, refund, form):
    """Balance, then penalties: what is owed after them goes on total_due, what is left of an overpayment on overpayment."""
    l[due], l[over] = max(ZERO, l[tax] - l[paid]), max(ZERO, l[paid] - l[tax])
    net = l[tax] - l[paid] + total(l, *extra)
    l[total_due], l[overpayment] = max(ZERO, net), max(ZERO, -net)
    at_most(form, l, applied, l[overpayment], "the overpayment")
    l[refund] = l[overpayment] - l[applied]


@sheet("AZ", "Arizona apportionment schedule", "; ".join(f"p{i}a {w} arizona; p{i}b {w} everywhere" for i, w in enumerate(
       ("inventories", "depreciable assets", "land", "other assets", "nonbusiness property to subtract"), 1)) +
       "; r1a rented property at 8 times rent arizona; r1b rented property at 8 times rent everywhere; w1a payroll arizona; w1b payroll everywhere; "
       "s1a sales to arizona purchasers; s2a service provider sales schedule msp; s3a other receipts arizona; s4b sales everywhere", sales_factor_only=False)
def compute_apportionment(l, sales_factor_only):
    """Form 120 Schedule E, 120S Schedule A, 165 Schedule C. x is the ratio, to six decimals. Standard: property, payroll and double-weighted sales."""
    require_state_package("AZ")
    l["s4a"] = total(l, "s1a", "s2a", "s3a")
    l["s5b"] = l["s4b"]
    if l["s4a"] > l["s4b"]:
        raise refuse('State AZ Business', 'n/a', "Arizona sales cannot be more than sales everywhere.", "Arizona sales cannot be more than sales everywhere.")
    if sales_factor_only:
        if any(l[k] for k in l if k[0] in "prw"):
            raise refuse('State AZ Business', 'n/a', "With the sales factor only, leave the property and payroll boxes blank.", "With the sales factor only, leave the property and payroll boxes blank.")
        if not l["s4b"]:
            raise refuse('State AZ Business', 'n/a', "The sales factor needs sales everywhere.", "The sales factor needs sales everywhere.")
        l["s5a"] = l["s4a"]
        l["s5c"] = l["x"] = ratio(l["s5a"], l["s5b"], 6)
        return
    for c in "ab":
        l["p6" + c] = total(l, *(f"p{i}{c}" for i in range(1, 5))) - l["p5" + c]
        l["r2" + c] = l["p6" + c] + l["r1" + c]
    l["s5a"] = l["s4a"] * 2
    l["r2c"], l["w1c"] = ratio(l["r2a"], l["r2b"], 6), ratio(l["w1a"], l["w1b"], 6)
    l["s5c"] = ratio(l["s5a"], l["s5b"], 6, cap=False)
    l["t"] = l["r2c"] + l["w1c"] + l["s5c"]
    present = [(k, weight) for k, weight in (("r2b", 1), ("w1b", 1), ("s4b", 2)) if l[k]]
    if not present:
        raise refuse('State AZ Business', 'n/a', "The apportionment schedule needs property, payroll or sales everywhere.", "The apportionment schedule needs property, payroll or sales everywhere.")
    # A factor with nothing everywhere is left out; a single remaining factor is used without its weight.
    l["x"] = (l["t"] / sum(w for _k, w in present)).quantize(_SIX, rounding="ROUND_HALF_UP")


@sheet("AZ", "AZ Form 120", "1 federal taxable income; a1 federal depreciation; a2 taxes based on income; a3 other states interest; a4 federal special deductions; "
       "a5 federal loss deduction; a6 additions for arizona credits; a7 capital loss legal tender; a8 other additions; b1 arizona depreciation; "
       "b2 basis adjustment property sold; b3 dividends controlled domestic; b4 foreign dividend gross up; b5 foreign dividends; b6 us interest; "
       "b7 crop contribution; b8 expenses for federal credits; b9 capital gain legal tender; b10 other subtractions; "
       "c1a nonbusiness dividends; c1b nonbusiness interest; c2a nonbusiness property royalties; c2b nonbusiness patent royalties; c3 nonbusiness rent; "
       "c4 nonbusiness capital gain; c5 other nonbusiness income; c7 expenses for foreign corporation income; d1a dividends to arizona; "
       "d1b interest to arizona; d2a property royalties to arizona; d2b patent royalties to arizona; d3 rent to arizona; d4 capital gain to arizona; "
       "d5 other income to arizona; 14 arizona loss carryover; 17 credit recapture form 300; 19 nonrefundable credits form 300; 22 refundable credits; "
       "23 extension payment; 24a estimated payments; 24b claim of right; 28 penalty and interest; 29 underpayment penalty 220; "
       "32 overpayment applied to 2026", signed="1 b2 c2a c2b c3 c4 c5 d2a d2b d3 d4 d5", multistate=False, apportionment_ratio="0")
def compute_120(l, multistate, apportionment_ratio):
    """a-d are Schedules A-D. For a multistate corporation enter the ratio from Schedule E (x) or Schedule ACA."""
    require_state_package("AZ")
    l["a9"] = l["2"] = span(l, "a1", "a8")
    l["b11"] = l["4"] = span(l, "b1", "b10")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    share = _decimal(apportionment_ratio, "The Arizona apportionment ratio")
    if multistate:
        for c in "cd":
            l[c + "1c"], l[c + "2c"] = l[c + "1a"] + l[c + "1b"], l[c + "2a"] + l[c + "2b"]
        l["c6"] = total(l, "c1c", "c2c", "c3", "c4", "c5")
        l["c8"] = l["7"] = l["c6"] - l["c7"]
        l["d6"] = l["11"] = total(l, "d1c", "d2c", "d3", "d4", "d5")
        l["6"] = l["5"]
        l["8"], l["9"] = l["6"] - l["7"], share
        l["10"] = whole(l["8"] * share)
        l["12"] = l["10"] + l["11"]
        l["13"] = l["12"]
    else:
        if share or any(v for k, v in l.items() if k[0] in "cd"):
            raise refuse('State AZ Business', 'n/a', "AZ Form 120: the ratio and Schedules C and D are for multistate corporations only.", "AZ Form 120: the ratio and Schedules C and D are for multistate corporations only.")
        l["13"] = l["5"]
    at_most("AZ Form 120", l, "14", max(ZERO, l["13"]), "line 13")
    l["15"] = l["13"] - l["14"]
    l["16"] = max(MINIMUM, whole(l["15"] * CORPORATE_RATE))
    l["18"] = l["16"] + l["17"]
    at_most("AZ Form 120", l, "19", l["18"], "line 18")
    l["21"] = l["18"] - l["19"]
    l["24c"] = l["24a"] + l["24b"]
    l["25"] = total(l, "22", "23", "24c")
    _settle(l, "21", "25", "26", "27", ("28", "29"), "30", "31", "32", "33", "AZ Form 120")


def _owner_shares(l, names, shares, income, prefix):
    """The four ownership totals of the PTE part must add up to 1, and the last income line takes the rounding."""
    values = [_decimal(s, f"{prefix} {n} ownership share") for n, s in zip(("resident", "nonresident", "part-year", "opted out"), shares)]
    if sum(values) != 1:
        raise refuse('State AZ Business', 'n/a', f"{prefix}: the owners' shares must add up to 1.000000 when the PTE election is made.", f"{prefix}: the owners' shares must add up to 1.000000 when the PTE election is made.")
    for (share_line, income_line), value in zip(names, values):
        l[share_line], l[income_line] = value, whole(income * value)
    l[max(names, key=lambda n: l[n[0]])[1]] += income - total(l, *(n[1] for n in names))


@sheet("AZ", "AZ Form 120S", "1 distributive income schedule k; 2 excess net passive income; 3 capital or built in gains; 5 allocable income; "
       "9 other income allocated to arizona; 13 credit recapture form 300; 15 nonrefundable credits form 300; 20 refundable credits; 21 extension payment; "
       "22 estimated payments; 23 amended payments with original; 25 amended overpayments from original; 30 penalty and interest; "
       "31 underpayment penalty 220; 32 information return penalty; 35 overpayment applied to 2026; 43a part year income while resident",
       signed="1 5 9 43a", multistate=False, apportionment_ratio="0", pte_election=False, resident_share="0", nonresident_share="0", part_year_share="0",
       opted_out_or_ineligible_share="0")
def compute_120s(l, multistate, apportionment_ratio, pte_election, resident_share, nonresident_share, part_year_share, opted_out_or_ineligible_share):
    """The shares are the Schedule C ownership totals, as decimals. Estates and trusts count as resident or nonresident."""
    require_state_package("AZ")
    share = _decimal(apportionment_ratio, "The Arizona apportionment ratio") if multistate else Decimal(1)
    l["4"] = l["2"] + l["3"]
    if multistate:
        l["6"], l["7"] = l["4"] - l["5"], share
        l["8"] = whole(l["6"] * share)
        l["10"] = l["8"] + l["9"]
        l["11"] = l["10"]
    elif l["5"] or l["9"] or _decimal(apportionment_ratio, "The Arizona apportionment ratio"):
        raise refuse('State AZ Business', '5', "AZ Form 120S lines 5 to 10 and the ratio are for multistate S corporations only.", "AZ Form 120S lines 5 to 10 and the ratio are for multistate S corporations only.")
    else:
        l["11"] = l["4"]
    l["12"] = max(MINIMUM, whole(l["11"] * CORPORATE_RATE)) if l["4"] else ZERO
    l["14"] = l["12"] + l["13"]
    at_most("AZ Form 120S", l, "15", l["14"], "line 14")
    l["17"] = l["14"] - l["15"]
    if pte_election:
        l["37"] = l["1"]
        _owner_shares(l, (("38", "39"), ("40", "41"), ("42", "43"), ("44", "45")),
                      (resident_share, nonresident_share, part_year_share, opted_out_or_ineligible_share), l["1"], "AZ Form 120S")
        l["43b"] = l["43"] - l["43a"]
        l["46"] = max(ZERO, l["39"] + l["43a"])
        l["47"] = whole(l["46"] * PTE_RATE)
        l["48"] = max(ZERO, l["41"] + l["43b"])
        l["49"] = share
        l["50"] = whole(l["48"] * share)
        l["51"] = whole(l["50"] * PTE_RATE)
        l["52"] = l["47"] + l["51"]
    elif l["43a"]:
        raise refuse('State AZ Business', '43A', "AZ Form 120S line 43A is only for the PTE election.", "AZ Form 120S line 43A is only for the PTE election.")
    l["18"] = l.get("52", ZERO)
    l["19"] = l["17"] + l["18"]
    l["24"] = total(l, "20", "21", "22", "23")
    at_most("AZ Form 120S", l, "25", l["24"], "line 24")
    l["26"] = l["27"] = l["24"] - l["25"]
    _settle(l, "19", "27", "28", "29", ("30", "31", "32"), "33", "34", "35", "36", "AZ Form 120S")


@sheet("AZ", "AZ Form 165", "1 ordinary business and rental income; a1 federal depreciation; a2 other states interest; a3 additions for arizona credits; "
       "a4 other additions; b1 arizona depreciation; b2 basis adjustment property sold; b3 us interest; b4 crop contribution; b5 other subtractions; "
       "7 late filing penalty; 9 separately computed items; 16a part year income while resident; 26 extension payment; 27 estimated payments; "
       "28 amended payments with original; 30 amended overpayments from original; 34 penalty and interest; 35 underpayment penalty 220; "
       "39 overpayment applied to 2026", signed="1 b2 9 16a", multistate=False, apportionment_ratio="0", pte_election=False, resident_share="0",
       nonresident_share="0", part_year_share="0", opted_out_or_ineligible_share="0")
def compute_165(l, multistate, apportionment_ratio, pte_election, resident_share, nonresident_share, part_year_share, opted_out_or_ineligible_share):
    """Without the PTE election only Part 1 is filled in. The shares are the Schedule E totals of the partners' shares, as decimals."""
    require_state_package("AZ")
    l["2"], l["4"] = span(l, "a1", "a4"), span(l, "b1", "b5")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"] = l["5"] - l["1"]
    share = _decimal(apportionment_ratio, "The Arizona apportionment ratio")
    if share and not multistate:
        raise refuse('State AZ Business', 'n/a', "The Arizona apportionment ratio is for multistate partnerships only.", "The Arizona apportionment ratio is for multistate partnerships only.")
    if not pte_election:
        if any(l[k] for k in ("9", "16a", "26", "27", "28", "30", "34", "35", "39")):
            raise refuse('State AZ Business', 'n/a', "AZ Form 165 Part 2 and the payments are only for the PTE election. Choose the election or clear them.", "AZ Form 165 Part 2 and the payments are only for the PTE election. Choose the election or clear them.")
        return
    l["8"] = l["5"]
    l["10"] = l["8"] + l["9"]
    _owner_shares(l, (("11", "12"), ("13", "14"), ("15", "16"), ("17", "18")),
                  (resident_share, nonresident_share, part_year_share, opted_out_or_ineligible_share), l["10"], "AZ Form 165")
    l["16b"] = l["16"] - l["16a"]
    l["19"], l["21"] = l["12"] + l["16a"], l["14"] + l["16b"]
    l["20"] = whole(max(ZERO, l["19"]) * PTE_RATE)
    l["22"] = share if multistate else Decimal(1)
    l["23"] = whole(l["21"] * l["22"])
    l["24"] = whole(max(ZERO, l["23"]) * PTE_RATE)
    l["25"] = l["20"] + l["24"]
    l["29"] = total(l, "26", "27", "28")
    at_most("AZ Form 165", l, "30", l["29"], "line 29")
    l["31"] = l["29"] - l["30"]
    l["36"] = l["7"]
    _settle(l, "25", "31", "32", "33", ("34", "35", "36"), "37", "38", "39", "40", "AZ Form 165")
