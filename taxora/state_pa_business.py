"""Pennsylvania business returns, 2025: RCT-101 corporate net income tax with RCT-103, and the PA-20S/PA-65 with Schedules H, NW, RK-1 and NRK-1.

Official forms and booklets (REV-1200 04-26, PA-20S/PA-65 IN 09-25), hash-pinned in data/pa-2025-sources-sha256.json.
RCT-101: single sales factor to six decimals, 7.99 percent, loss deduction held to 40 percent of income after apportionment.
The schedules behind the additions and deductions (REV-798, 802, 803, 860, 934, 1826, 1834) are entered as totals.
PA-20S/PA-65 is an information return; Pennsylvania has no entity-level income tax for it. Whole dollars.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, span, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CORPORATE_RATE, PERSONAL_RATE, LOSS_LIMIT = Decimal("0.0799"), Decimal("0.0307"), Decimal("0.40")
_YEARS = range(1, 21)


@sheet("PA", "RCT-103", "1 taxable income from rct 101 line 10; " + "; ".join(f"d{i} loss from year {i} oldest first" for i in _YEARS), signed="1")
def compute_rct103(l):
    """Losses are used oldest first. e = used this year, f = carried to next year. Line 4 goes to RCT-101 Section C line 11."""
    require_state_package("PA")
    l["2"] = l["d21"] = total(l, *(f"d{i}" for i in _YEARS))
    l["r3"] = Decimal(40)
    l["3"] = whole(max(ZERO, l["1"]) * LOSS_LIMIT)
    l["4"] = left = min(l["2"], l["3"])
    for i in _YEARS:
        l[f"e{i}"] = min(l[f"d{i}"], left)
        left -= l[f"e{i}"]
        l[f"f{i}"] = l[f"d{i}"] - l[f"e{i}"]
    l["e21"] = l["4"]
    l["f21"] = max(ZERO, -l["1"])                 # this year's loss


@sheet("PA", "RCT-101", "s1a sales in pennsylvania; s1b sales everywhere; s2a special apportionment numerator; s2b special apportionment denominator; "
       "1 income or loss from federal return; 2a dividends deduction rev 798; 2b us interest less expenses; 2c additional pa depreciation c8; "
       "2d production property depreciation c10; 2e pa research amounts c15; 2f intangible income schedule x; 2g other deductions rev 860; "
       "3a taxes on net income c5; 3b bonus depreciation c8; 3c production property depreciation c10; 3d federal research deduction c15; "
       "3e intangible expense c6; 3f other additions rev 860; 5 nonbusiness income total rev 934; 9 nonbusiness income allocated to pa rev 934; "
       "11 loss deduction rct 103; 13 manufacturing innovation deduction; 15 credit for tax paid by affiliates c7; p2 withholding schedule cp; "
       "p3 estimated payments and credits; p4 restricted credits; p6 overpayment moved to next year", signed="1 5 9", all_business_in_pennsylvania=False)
def compute_rct101(l, all_business_in_pennsylvania):
    """1: federal line 28 of a separate-company return, with interest limited by section 163(j) as of December 31, 2024. s = Schedule C-1, p = Section D."""
    require_state_package("PA")
    l["s1c"], l["s2c"] = ratio(l["s1a"], l["s1b"], 6), ratio(l["s2a"], l["s2b"], 6)
    if l["s1b"] and l["s2b"]:
        raise refuse('State PA Business', 'n/a', "RCT-101 Schedule C-1 takes the sales factor or special apportionment, not both.", "RCT-101 Schedule C-1 takes the sales factor or special apportionment, not both.")
    if not all_business_in_pennsylvania and not (l["s1b"] or l["s2b"]):
        raise refuse('State PA Business', 'n/a', "RCT-101 needs total sales in Schedule C-1, or choose all business in Pennsylvania.", "RCT-101 needs total sales in Schedule C-1, or choose all business in Pennsylvania.")
    l["2"] = total(l, *("2" + c for c in "abcdefg"))
    l["3"] = total(l, *("3" + c for c in "abcdef"))
    l["4"] = l["1"] - l["2"] + l["3"]
    if all_business_in_pennsylvania:
        if any(l[k] for k in ("5", "9", "s1b", "s2b")):
            raise refuse('State PA Business', '5', "RCT-101 lines 5 to 9 stay blank when all business is in Pennsylvania.", "RCT-101 lines 5 to 9 stay blank when all business is in Pennsylvania.")
        l["10"] = l["4"]
    else:
        l["6"] = l["4"] - l["5"]
        l["7"] = l["s2c"] if l["s2b"] else l["s1c"]
        l["8"] = whole(l["6"] * l["7"])
        l["10"] = l["8"] + l["9"]
    at_most("RCT-101", l, "11", whole(max(ZERO, l["10"]) * LOSS_LIMIT), "40 percent of line 10, see RCT-103")
    l["12"] = l["10"] - l["11"]
    at_most("RCT-101", l, "13", whole(max(ZERO, l["12"]) / 2), "it cannot lower the tax by more than half")
    l["14"] = whole(max(ZERO, l["12"] - l["13"]) * CORPORATE_RATE)
    l["15"] = min(l["15"], l["14"])
    l["16"] = l["p1"] = l["14"] - l["15"]
    at_most("RCT-101", l, "p4", l["16"], "the tax on Section C line 16")
    l["p5"] = l["p1"] - l["p2"] - l["p3"] - l["p4"]         # negative is an overpayment
    over = max(ZERO, -l["p5"])
    at_most("RCT-101", l, "p6", over, "the overpayment on Section D line 5")
    l["p7"] = over - l["p6"]


_PROPERTY = ("land and buildings", "machinery and equipment", "furniture and fixtures", "automobiles and trucks", "inventories", "other tangible property")
_PAYROLL = ("cost of goods sold", "officers", "sales staff", "other")
_SALES = ("sales net of returns", "interest dividends rents royalties", "other income", "gross price of assets sold")


def _table(letter, rows):
    return "; ".join(f"{letter}{i}a {r} everywhere; {letter}{i}b {r} pennsylvania" for i, r in enumerate(rows, 1))


@sheet("PA", "PA-20S/PA-65 Schedule H", "; ".join((_table("p", _PROPERTY), _table("w", _PAYROLL), _table("s", _SALES),
       "6 net business income everywhere schedule m; 8a special apportionment numerator; 8b special apportionment denominator")), signed="6")
def compute_schedule_h(l):
    """p property, w payroll, s sales. A factor whose everywhere total is zero is left out of the average. Line 7 goes to page 1 line 2e."""
    require_state_package("PA")
    factors = []
    for line, letter, rows in (("1", "p", _PROPERTY), ("2", "w", _PAYROLL), ("3", "s", _SALES)):
        everywhere, inside = (total(l, *(f"{letter}{i}{c}" for i in range(1, len(rows) + 1))) for c in "ab")
        if inside > everywhere:
            raise refuse('State PA Business', 'n/a', f"PA Schedule H table {line}: the Pennsylvania amount cannot be more than the total.", f"PA Schedule H table {line}: the Pennsylvania amount cannot be more than the total.")
        l[line + "a"], l[line + "b"], l[line + "c"] = everywhere, inside, ratio(inside, everywhere, 6)
        l[line] = l[line + "c"]
        if everywhere:
            factors.append(l[line])
    l["8c"] = ratio(l["8a"], l["8b"], 6)
    if l["8b"] and factors:
        raise refuse('State PA Business', 'n/a', "PA Schedule H takes the three factors or special apportionment, not both.", "PA Schedule H takes the three factors or special apportionment, not both.")
    if not l["8b"] and not factors:
        raise refuse('State PA Business', 'n/a', "PA Schedule H needs at least one everywhere total.", "PA Schedule H needs at least one everywhere total.")
    l["4"] = sum(factors, ZERO)
    l["5"] = l["8c"] if l["8b"] else (l["4"] / len(factors)).quantize(Decimal("0.000001"), rounding="ROUND_HALF_UP")
    l["7"] = whole(l["6"] * l["5"])


@sheet("PA", "PA-20S/PA-65", "1a business income everywhere schedule m; 1b business income from other entities rk1; 1d cni deductions disallowed earlier; "
       "2e business income pennsylvania schedule h or m; 2f business income from other entities nrk1; 2g cni deductions pennsylvania part; "
       "3 interest schedule a; 4 dividends schedule b; 5a net gain outside pa; 5b net gain pennsylvania; 6a rent royalty outside pa; "
       "6b rent royalty pennsylvania; 7a estate trust outside pa; 7b estate trust pennsylvania; 8a gambling outside pa; 8b gambling pennsylvania; "
       "10 income per books; 13a other credits schedule oc; 13b resident credit; 14a withholding paid in the year nw line b; 14b final withholding nw line d; "
       "15 partnership distributions; 16 guaranteed payments capital or other; 17 guaranteed payments services; 18 guaranteed payments retired; "
       "19 s corporation aaa distributions; 20 s corporation other distributions; a1 aaa beginning; a3 aaa other additions; a5 aaa other reductions; "
       "a7 aaa distributions; e1 accumulated earnings beginning; e3 earnings additions; e5 earnings reductions; e7 earnings distributions",
       signed="1a 1b 2e 2f 5a 5b 6a 6b 8a 8b 10 a1", s_corporation=False, only_nonresident_owners=False)
def compute_pa20s_pa65(l, s_corporation, only_nonresident_owners):
    """No tax is due with this return except the nonresident withholding on Schedule NW. a = AAA column, e = earnings and profits column."""
    require_state_package("PA")
    if s_corporation:
        if any(l[k] for k in ("15", "16", "17", "18")):
            raise refuse('State PA Business', '15', "PA-20S lines 15 to 18 are for partnerships only.", "PA-20S lines 15 to 18 are for partnerships only.")
    elif any(l[k] for k in ("1d", "2g", "19", "20", "a1", "a3", "a5", "a7", "e1", "e3", "e5", "e7")):
        raise refuse('State PA Business', '1d', "PA-65: lines 1d, 2g, 19, 20 and the AAA section are for S corporations only. Choose S corporation or clear them.", "PA-65: lines 1d, 2g, 19, 20 and the AAA section are for S corporations only. Choose S corporation or clear them.")
    if only_nonresident_owners and any(l[k] for k in ("3", "4", "5a", "6a", "7a", "8a")):
        raise refuse('State PA Business', '3', "PA-20S/PA-65 lines 3, 4 and the outside column must be zero when every owner is a full-year nonresident.", "PA-20S/PA-65 lines 3, 4 and the outside column must be zero when every owner is a full-year nonresident.")
    l["1c"] = l["1a"] + l["1b"]
    l["1e"] = l["1c"] - l["1d"]
    l["2a"], l["2b"], l["2c"] = l["1a"] - l["2e"], l["1b"] - l["2f"], l["1d"] - l["2g"]
    if l["2c"] < 0:
        raise refuse('State PA Business', '2g', "PA-20S line 2g cannot be more than line 1d.", "PA-20S line 2g cannot be more than line 1d.")
    l["2d"] = l["2a"] + l["2b"] - l["2c"]
    l["2h"] = l["2e"] + l["2f"] - l["2g"]
    l["9"] = total(l, "3", "4", "5a", "5b", "6a", "6b", "7a", "7b", "8a", "8b")
    l["11"] = l["9"] + (l["2h"] if only_nonresident_owners else l["1e"])
    l["12"] = l["10"] - l["11"]
    l["14c"] = l["14a"] + l["14b"]
    if s_corporation:
        l["a2"], l["a4"] = max(ZERO, l["11"]), max(ZERO, -l["11"])
        l["a6"] = l["a1"] + l["a2"] + l["a3"] - l["a4"] - l["a5"]
        l["a8"] = l["a6"] - l["a7"]
        l["e6"] = l["e1"] + l["e3"] - l["e5"]
        l["e8"] = l["e6"] - l["e7"]
        if l["e8"] < 0:
            raise refuse('State PA Business', '5', "PA-20S accumulated earnings and profits cannot be negative. Check lines 5 and 7 of that column.", "PA-20S accumulated earnings and profits cannot be negative. Check lines 5 and 7 of that column.")


def _owner_percent(value, what):
    share = Decimal(str(value))
    if not 0 <= share <= 100:
        raise refuse('State PA Business', 'n/a', f"PA {what} must be between 0 and 100 percent.", f"PA {what} must be between 0 and 100 percent.")
    return share / 100


def _shares(l, income, other, profit, loss):
    """The entity's amounts become the owner's: income lines by the profit or loss share, the rest by the profit share."""
    for k in income + other:
        l[k] = whole(l[k] * (loss if l[k] < 0 else profit))


@sheet("PA", "PA Schedule RK-1", "1 business income entity line 1e; 2 interest; 3 dividends; 4 net gain; 5 rent royalty; 6 estate trust; 7 gambling; "
       "8 resident credit; 9 other credits; 10 partnership distributions; 11 guaranteed payments capital or other; 12 guaranteed payments services; "
       "13 guaranteed payments retired; 14 aaa distributions; 15 other s corporation distributions; 16 nontaxable income or nondeductible expense; "
       "17 section 179; 18 straight line depreciation; 19 nonrecourse liabilities; 20 recourse liabilities", signed="1 4 5 7 16",
       profit_or_stock_percent="100", loss_percent="100")
def compute_rk1(l, profit_or_stock_percent, loss_percent):
    """Resident owner. Enter the whole entity's amounts; each prints as the owner's share. Guaranteed payments (11-13) are the owner's own amounts."""
    require_state_package("PA")
    profit, loss = _owner_percent(profit_or_stock_percent, "profit or stock percent"), _owner_percent(loss_percent, "loss percent")
    _shares(l, ["1", "4", "5", "7", "16"], ["2", "3", "6", "8", "9", "10", "14", "15", "17", "18", "19", "20"], profit, loss)


@sheet("PA", "PA Schedule NRK-1", "1 business income entity line 2h; 2 net gain line 5b; 3 rent royalty line 6b; 4 estate trust line 7b; 5 gambling line 8b; "
       "7 other credits; 8 partnership distributions; 9 guaranteed payments capital or other; 10 guaranteed payments services pennsylvania part; "
       "11 guaranteed payments retired; 12 aaa distributions; 13 other s corporation distributions; 14 nontaxable income or nondeductible expense; "
       "15 section 179; 16 straight line depreciation; 17 nonrecourse liabilities; 18 recourse liabilities", signed="1 2 3 5 14",
       profit_or_stock_percent="100", loss_percent="100", individual_estate_or_trust=True)
def compute_nrk1(l, profit_or_stock_percent, loss_percent, individual_estate_or_trust):
    """Nonresident owner. Line 6 is 3.07 percent of the owner's Pennsylvania income; losses do not offset other kinds of income, except that the
    line 10 payments for services may absorb the losses on lines 1 and 3. Nothing is withheld here for owners that are entities."""
    require_state_package("PA")
    profit, loss = _owner_percent(profit_or_stock_percent, "profit or stock percent"), _owner_percent(loss_percent, "loss percent")
    _shares(l, ["1", "2", "3", "5", "14"], ["4", "7", "8", "12", "13", "15", "16", "17", "18"], profit, loss)
    services = max(ZERO, l["10"] + min(ZERO, l["1"]) + min(ZERO, l["3"]))
    l["6x"] = services + sum((max(ZERO, l[k]) for k in "12345"), ZERO)       # taxable to the owner
    l["6"] = whole(l["6x"] * PERSONAL_RATE) if individual_estate_or_trust else ZERO


@sheet("PA", "PA Schedule NW", "x taxable income of all nonresident owners nrk1; " + "; ".join(f"b{i} payment" for i in range(1, 11)) + "; c paid with pa 40 nrc")
def compute_nw(l):
    """a = tax due on the nonresident owners' income. d goes to line 14b. o is an overpayment, which the entity reports to the owners."""
    require_state_package("PA")
    l["a"] = whole(l["x"] * PERSONAL_RATE)
    l["b"] = span(l, "b1", "b10")
    l["d"], l["o"] = max(ZERO, l["a"] - l["b"] - l["c"]), max(ZERO, l["b"] + l["c"] - l["a"])
