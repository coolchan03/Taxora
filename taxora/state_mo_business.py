"""Missouri business returns, 2025: MO-1120, MO-MS and MO-C, MO-1120S, MO-1065, MO-MSS, MO-NRS, MO-NRP and the elective MO-PTE with MO-MS PTE.

Official forms and instructions (Revised 12-2025, MO-C 03-2026), hash-pinned in data/mo-2025-sources-sha256.json. Corporate tax 4 percent, pass-through
entity tax 4.7 percent. Percentages have three decimals. Schedule PTE-BD, MO-TC, MO-NAI and MO-2220 are entered as amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CORPORATE_RATE, PTE_RATE, FEDERAL_TAX_SHARE = Decimal("0.04"), Decimal("0.047"), Decimal("0.5")
_EXPENSE = "Missouri related expenses under $500 are left out. Clear line {}."


def _percent(top, bottom):
    return ratio(top * 100, bottom, 3, cap=False) if top > 0 else ZERO


def _entered(value, what):
    share = Decimal(str(value or "0")).quantize(Decimal("0.001"), rounding="ROUND_HALF_UP")
    if not 0 <= share <= 100:
        raise refuse('State MO Business', 'n/a', f"{what} is a percentage between 0 and 100.", f"{what} is a percentage between 0 and 100.")
    return share


def _net(l, line, *, expenses=True):
    """Line 1a less 1b. Related expenses count only from $500."""
    if expenses and 0 < l[line + "b"] < 500:
        raise refuse('State MO Business', 'n/a', _EXPENSE.format(line + "b"), _EXPENSE.format(line + "b"))
    l[line] = max(ZERO, l[line + "a"] - l[line + "b"])


def _add(l, prefix, first, last):
    return total(l, *(f"{prefix}{i}" for i in range(first, last + 1)))


def _factor(l):
    """Missouri miles (mp) for methods three to six, otherwise receipts (line 3)."""
    if (l["m1"] or l["m2"]) and (l["1"] or l["2"]):
        raise refuse('State MO Business', 'n/a', "Enter either the miles or the receipts for the Missouri percentage, not both.", "Enter either the miles or the receipts for the Missouri percentage, not both.")
    for top, bottom, result in (("m1", "m2", "mp"), ("1", "2", "3")):
        at_most("The Missouri percentage", l, top, l[bottom], f"line {bottom}")
        if l[bottom]:
            l[result] = _percent(l[top], l[bottom])
    if "3" not in l:
        l["3"] = l.get("mp", ZERO)


_RECEIPTS = "m1 missouri miles; m2 total miles; 1 receipts in missouri; 2 receipts everywhere"


@sheet("MO", "MO-MS", _RECEIPTS + "; 4 taxable income all sources mo 1120 line 8; 5 net operating loss form 1120 line 29a; "
       "7 nonapportionable income everywhere; 9 nonapportionable income to missouri; 10 apportioned net operating loss", signed="4 7 9")
def compute_mo_ms(l):
    require_state_package("MO")
    _factor(l)
    if not any(l[k] for k in ("5", "7", "9", "10")):
        del l["5"], l["7"], l["9"], l["10"]
        return
    if l["4"] <= 0:
        raise refuse('State MO Business', '4', "MO-MS lines 4 to 12 need the MO-1120 line 8 income above zero. Work out the Missouri percentage by hand.", "MO-MS lines 4 to 12 need the MO-1120 line 8 income above zero. Work out the Missouri percentage by hand.")
    at_most("MO-MS", l, "10", l["5"], "line 5")
    l["6"] = l["4"] + l["5"]
    l["8"] = whole((l["6"] - l["7"]) * l["3"] / 100)
    l["11"] = l["8"] + l["9"] - l["10"]
    l["12"] = _percent(l["11"], l["4"])


@sheet("MO", "MO-MS PTE", _RECEIPTS + "; 4 balance mo pte line 4; 5 nonapportionable income everywhere; 7 nonapportionable income to missouri", signed="4 5 7")
def compute_mo_ms_pte(l):
    require_state_package("MO")
    _factor(l)
    if not (l["5"] or l["7"]):
        del l["5"], l["7"]
        return
    if l["4"] <= 0:
        raise refuse('State MO Business', '4', "MO-MS PTE lines 4 to 9 need the MO-PTE line 4 balance above zero. Work out the Missouri percentage by hand.", "MO-MS PTE lines 4 to 9 need the MO-PTE line 4 balance above zero. Work out the Missouri percentage by hand.")
    l["6"] = whole((l["4"] - l["5"]) * l["3"] / 100)
    l["8"] = l["6"] + l["7"]
    l["9"] = _percent(l["8"], l["4"])


@sheet("MO", "MO-MSS", _RECEIPTS)
def compute_mo_mss(l):
    require_state_package("MO")
    _factor(l)


_DIVIDENDS = {"1": "50", "2": "65", "4": "23.3", "5": "26.7", "6": "50", "7": "65", "8": "100", "9": "100", "10": "100", "11": "100", "12": "100", "15a": "100"}
_DIVIDEND_ROWS = [str(n) for n in range(1, 15)] + ["15a", "15b", "15c", "16", "17", "18", "19"]


@sheet("MO", "MO-C", "; ".join(f"{r}a dividends received; {r}b eligible dividends" for r in _DIVIDEND_ROWS) +
       "; 3d deduction debt financed stock; 14d deduction reserved line; 20 preferred utility dividends paid deduction; 21 section 250 deduction; "
       "25 nonapportionable dividends mo nai; 29 nonapportionable dividends to missouri", missouri_percent="100")
def compute_mo_c(l, missouri_percent):
    """Column B is entered. Column D is B times the printed percentage; lines 3 and 14 follow the federal instructions and are entered."""
    require_state_package("MO")
    for row in _DIVIDEND_ROWS:
        at_most("MO-C", l, row + "b", l[row + "a"], f"line {row} column A")
    for row, share in _DIVIDENDS.items():
        l[row + "d"] = whole(l[row + "b"] * Decimal(share) / 100)
    l["22"] = total(l, *(r + "b" for r in _DIVIDEND_ROWS))
    l["23"] = total(l, *(r + "d" for r in _DIVIDENDS), "3d", "14d", "20", "21")
    l["24"] = max(ZERO, l["22"] - l["23"])
    at_most("MO-C", l, "25", l["24"], "line 24")
    l["26"] = l["24"] - l["25"]
    l["27"] = _entered(missouri_percent, "The MO-C line 27 factor")
    l["28"] = whole(l["26"] * l["27"] / 100)
    at_most("MO-C", l, "29", l["25"], "line 25")
    l["30"] = l["28"] + l["29"]


_FUNDS = ("medal of honor", "childrens trust", "veterans trust", "elderly home meals", "national guard trust", "workers memorial", "childhood lead testing",
          "military family relief", "general revenue", "organ donor", "kansas city law enforcement", "soldiers memorial museum", "additional fund 1",
          "additional fund 2")


@sheet("MO", "MO-1120", "1 federal taxable income; 2 state income taxes deducted; 10 missouri dividends deduction mo c; 11 enterprise zone modification; "
       "15 low income housing credit recapture; 17 tax credits mo tc; 18 estimated payments; 19 payments with mo 7004; 20 amended paid with original; "
       "22 amended overpayment from original; 26 overpayment applied to 2026; 29a interest; 29b penalty; 29c mo 2220 addition; "
       "a1a other states bond interest; a1b related expenses; a2 fiduciary and partnership addition; a3 net operating loss modification; "
       "a4 food pantry donations; a5 business interest carryforward; b1a federal obligation interest; b1b related expenses; "
       "b2 missouri exempt obligations; b3 agriculture disaster relief; b4 previously taxed income; b5 state tax refund; b6 housing project gain; "
       "b7 fiduciary partnership and other; b8 depreciation basis adjustment; b9 net operating loss offset; b10 depreciation recovery; "
       "b11 build america bond interest; b12 transportation act; b13 disallowed business interest; c1 federal tax schedule j line 12; "
       "c2 foreign tax credit; c4 separate company income; c5 positive separate company income; " +
       "; ".join(f"g{i} {name}" for i, name in enumerate(_FUNDS, 1)), signed="1", multistate=False, missouri_percent="0")
def compute_mo_1120(l, multistate, missouri_percent):
    """a = page 3 Part 1, b = Part 2, c = page 4 Part 3, g = the contribution boxes under line 25."""
    require_state_package("MO")
    _net(l, "a1")
    _net(l, "b1")
    l["a6"] = l["3"] = _add(l, "a", 1, 5)
    l["b14"] = l["5"] = _add(l, "b", 1, 13)
    l["c3"] = whole((l["c1"] + l["c2"]) * FEDERAL_TAX_SHARE)
    if l["c4"] or l["c5"]:
        at_most("MO-1120 Part 3", l, "c4", l["c5"], "line 5")
        l["c6r"] = ratio(l["c4"], l["c5"], 4)
        l["c6"] = whole(l["c3"] * l["c6r"])
    l["7"] = l.get("c6", l["c3"])
    l["4"] = l["2"] + l["3"]
    l["6"] = l["1"] + l["4"] - l["5"]
    l["8"] = l["6"] - l["7"]
    share = _entered(missouri_percent, "The MO-1120 line 9 percentage")
    if share and not multistate:
        raise refuse('State MO Business', '9', "The MO-1120 line 9 percentage is only for income from more than one state.", "The MO-1120 line 9 percentage is only for income from more than one state.")
    l["9"] = whole(l["8"] * share / 100) if multistate else l["8"]
    if multistate:
        l["9p"] = share
    l["13"] = max(ZERO, l["9"] - l["10"] - l["11"])
    l["14"] = whole(l["13"] * CORPORATE_RATE)
    l["16"] = l["14"] + l["15"]
    l["21"] = _add(l, "", 17, 20)
    at_most("MO-1120", l, "22", l["21"], "line 21")
    l["23"] = l["21"] - l["22"]
    l["24"], l["28"] = max(ZERO, l["23"] - l["16"]), max(ZERO, l["16"] - l["23"])
    l["25"] = _add(l, "g", 1, 14)
    if l["24"] and l["25"] + l["26"] > l["24"]:
        raise refuse('State MO Business', '25', "MO-1120 lines 25 and 26 cannot be more than the overpayment.", "MO-1120 lines 25 and 26 cannot be more than the overpayment.")
    if l["26"] and not l["24"]:
        raise refuse('State MO Business', '26', "MO-1120 line 26 needs an overpayment.", "MO-1120 line 26 needs an overpayment.")
    if l["25"] and not l["24"]:
        raise refuse('State MO Business', 'n/a', "MO-1120 contributions without an overpayment are sent as a separate remittance. Clear the fund boxes.", "MO-1120 contributions without an overpayment are sent as a separate remittance. Clear the fund boxes.")
    l["27"] = l["24"] - l["25"] - l["26"]
    l["29"] = total(l, "29a", "29b", "29c")
    l["30"] = l["28"] + l["29"]


_ADJUSTMENTS = ("1a state income taxes deducted; 1b kansas city and st louis earnings taxes; 2a other states bond interest; 2b related expenses; "
                "3 partnership fiduciary and other; 4 food pantry donations; 6a federal obligation interest; 6b related expenses; 7 state tax refund")


def _adjust(l, last):
    """Additions 1-5, subtractions 6 up to `last`, then the net addition or subtraction on the next two lines."""
    at_most("The Missouri adjustment", l, "1b", l["1a"], "line 1a")
    _net(l, "1", expenses=False)
    _net(l, "2")
    _net(l, "6")
    l["5"] = _add(l, "", 1, 4)
    l[str(last)] = _add(l, "", 6, last - 1)
    l[str(last + 1)] = max(ZERO, l["5"] - l[str(last)])
    l[str(last + 2)] = max(ZERO, l[str(last)] - l["5"])


@sheet("MO", "MO-1120S", _ADJUSTMENTS + "; 8 missouri exempt obligations; 9 partnership fiduciary bonds and other; 10 depreciation basis adjustment; "
       "11 depreciation recovery; 15 agriculture disaster relief")
def compute_mo_1120s(l):
    require_state_package("MO")
    _adjust(l, 12)


@sheet("MO", "MO-1065", _ADJUSTMENTS + "; 8 partnership fiduciary and other; 9 depreciation basis adjustment; 13 agriculture disaster relief")
def compute_mo_1065(l):
    require_state_package("MO")
    _adjust(l, 10)


@sheet("MO", "Missouri owner adjustment page", "t net addition or subtraction from the return; " + "; ".join(f"p{i} owner {i} whole percent" for i in range(1, 20)))
def compute_owner_adjustments(l):
    """MO-1120S and MO-1065 page 3, lines a to s in entry order. Owners past nineteen go on an attachment. The last owner entered takes the rounding."""
    require_state_package("MO")
    owners = [i for i in range(1, 20) if l[f"p{i}"]]
    l["pt"] = _add(l, "p", 1, 19)
    if l["pt"] != 100:
        raise refuse('State MO Business', 'n/a', "The owner percentages must add up to 100 whole percent.", "The owner percentages must add up to 100 whole percent.")
    for i in owners:
        l[f"a{i}"] = whole(l["t"] * l[f"p{i}"] / 100)
    l[f"a{owners[-1]}"] += l["t"] - total(l, *(f"a{i}" for i in owners))


def _nonresident(l, rows, percent, owner_rows):
    """Column c is the Missouri percent; b = a x c unless b is entered, then c = b / a; e = d x c."""
    for r in rows:
        a, b, c = r + "a", r + "b", r + "c"
        if l[b]:
            if abs(l[b]) > abs(l[a]) or l[a] * l[b] < 0:
                raise refuse('State MO Business', 'n/a', f"Missouri source amount {b} cannot be more than the total in column a.", f"Missouri source amount {b} cannot be more than the total in column a.")
            l[c] = ratio(l[b] * 100, l[a], 3, cap=False) if l[a] > 0 else ratio(-l[b] * 100, -l[a], 3, cap=False)
        elif l[a] or l.get(r + "d"):
            l[c] = percent
            l[b] = whole(l[a] * percent / 100)
        else:
            continue
        if r in owner_rows:
            l[r + "e"] = whole(l[r + "d"] * l[c] / 100)


_NRS_ROWS = ("1 ordinary income", "2 rental real estate", "3 other rental", "4 interest", "5 ordinary dividends 5a", "6 qualified dividends 5b", "7 royalties line 6",
             "8 short term gain line 7", "9 long term gain 8a", "10 collectibles gain 8b", "11 unrecaptured 1250 gain 8c", "12 section 1231 gain line 9",
             "13 other income line 10", "14 section 179 line 11", "15 cash contributions 12a", "16 noncash contributions 12b",
             "17 investment interest 12c", "18 section 59e 12d", "19 other deductions 12e")
_COLUMNS = (("a", "schedule k total"), ("b", "missouri source total"), ("d", "schedule k 1 share"))


def _owner_spec(prefix, rows):
    return "; ".join(f"{prefix}{r.split()[0]}{c} {r.split(' ', 1)[1]} {word}" for r in rows for c, word in _COLUMNS)


def _adjustment_spec(count, owner):
    return "; ".join(f"q{i}{c} adjustment line {i} {word}" for i in range(1, count + 1) for c, word in
                     (("a", "total"), ("b", "missouri source"), ("d", "owner share")) if c != "d" or i in owner)


def _signed(prefix, count):
    return " ".join(f"{prefix}{i}{c}" for i in range(1, count + 1) for c in "abd")


@sheet("MO", "MO-NRS", _owner_spec("p", _NRS_ROWS) + "; " + _adjustment_spec(15, (13, 14, 15)), signed=_signed("p", 19), missouri_percent="0")
def compute_mo_nrs(l, missouri_percent):
    """p1-p19 are the Part 1 rows from top to bottom (the form line is in each name), q1-q15 the Part 2 lines."""
    require_state_package("MO")
    share = _entered(missouri_percent, "The MO-MSS percentage")
    _nonresident(l, [f"p{i}" for i in range(1, 20)], share, {f"p{i}" for i in range(1, 20)})
    _nonresident(l, [f"q{i}" for i in range(1, 16)], share, {"q13", "q14", "q15"})


_NRP_ROWS = ("1 ordinary income", "2 rental real estate", "3 other rental 3c", "4 guaranteed payments services 4a", "5 portfolio income lines 5 to 9a",
             "6 section 1231 gain line 10", "7 other income line 11", "8 section 179 line 12", "9 contributions 13a and 13b", "10 other deductions 13e")


@sheet("MO", "MO-NRP", _owner_spec("p", _NRP_ROWS) + "; " + _adjustment_spec(13, (11, 12, 13)) +
       "; r1a gross receipts; r1b returns and allowances; r1m balance from missouri; " +
       "; ".join(f"r{n}a {w}; r{n}m {w} from missouri" for n, w in ((2, "cost of goods sold"), (4, "income from other partnerships"), (5, "net farm profit"),
                 (6, "form 4797 gain"), (7, "other income"), (9, "form 1065 line 22"), (10, "form 1065 line 10"))),
       signed=_signed("p", 10) + " r4a r4m r5a r5m r6a r6m r7a r7m", missouri_percent="0")
def compute_mo_nrp(l, missouri_percent):
    """p = Part 1 rows, q = Part 2 lines, r = Part 3 (a: federal return, m: Missouri sources)."""
    require_state_package("MO")
    share = _entered(missouri_percent, "The Missouri percentage")
    _nonresident(l, [f"p{i}" for i in range(1, 11)], share, {f"p{i}" for i in range(1, 11)})
    _nonresident(l, [f"q{i}" for i in range(1, 14)], share, {"q11", "q12", "q13"})
    if any(l[k] for k in l if k[0] == "r"):
        at_most("MO-NRP Part 3", l, "r1b", l["r1a"], "line 1a")
        l["r1ca"] = l["r1a"] - l["r1b"]
        for c, first in (("a", "r1ca"), ("m", "r1m")):
            at_most("MO-NRP Part 3", l, "r10" + c, l["r9" + c], "line 9")
            l["r3" + c] = l[first] - l["r2" + c]
            l["r8" + c] = total(l, *(f"r{n}{c}" for n in range(3, 8)))
            l["r11" + c] = l["r9" + c] - l["r10" + c]
        l["r12"] = l["r8a"] - l["r11a"]
        l["r13"] = l["r8m"] - l["r11m"]


_PTE_FUNDS = ("childrens trust", "veterans trust", "elderly home meals", "national guard trust", "workers memorial", "childhood lead testing",
              "military family relief", "general revenue", "organ donor", "kansas city law enforcement", "soldiers memorial museum", "medal of honor",
              "additional fund m", "additional fund n")


@sheet("MO", "MO-PTE", "1 separately and nonseparately computed items; 6 business income deduction pte bd; 7 lower tier net income; "
       "8 net loss from prior years; 11 tax credits mo tc; 13 excess refundable credits; 14 anticipated tax payments; 15 payments with mo 7004; "
       "16 amended paid with original; 18 amended overpayment from original; 21 overpayment applied to 2026; "
       "a1a state income taxes deducted; a1b kansas city and st louis earnings taxes; a2a other states bond interest; a2b related expenses; "
       "a3 partnership fiduciary and other; a4 business interest carryforward; a6a federal obligation interest; a6b related expenses; "
       "a7 state tax refund; a8 missouri exempt obligations; a9 partnership fiduciary bonds and other; a10 agriculture disaster relief; "
       "a11 disallowed business interest; " + "; ".join(f"g{i} {name}" for i, name in enumerate(_PTE_FUNDS, 1)), signed="1 7",
       multistate=False, missouri_percent="0")
def compute_mo_pte(l, multistate, missouri_percent):
    """a = page 3 Part A, g = the contribution boxes 22a to 22n. Leave the opt-out members' items out of line 1."""
    require_state_package("MO")
    at_most("MO-PTE Part A", l, "a1b", l["a1a"], "line 1a")
    _net(l, "a1", expenses=False)
    _net(l, "a2")
    _net(l, "a6")
    l["a5"] = l["2"] = _add(l, "a", 1, 4)
    l["a12"] = l["3"] = _add(l, "a", 6, 11)
    l["4"] = l["1"] + l["2"] - l["3"]
    share = _entered(missouri_percent, "The MO-PTE line 5 percentage")
    if share and not multistate:
        raise refuse('State MO Business', '5', "The MO-PTE line 5 percentage is only for income from more than one state.", "The MO-PTE line 5 percentage is only for income from more than one state.")
    l["5"] = whole(l["4"] * share / 100) if multistate else l["4"]
    if multistate:
        l["5p"] = share
    before = l["5"] - l["6"] - l["7"]
    at_most("MO-PTE", l, "8", max(ZERO, before), "the income left after line 7")
    l["9"] = before - l["8"]
    l["10"] = max(ZERO, whole(l["9"] * PTE_RATE))
    l["12"] = max(ZERO, l["10"] - l["11"])
    l["17"] = _add(l, "", 13, 16)
    at_most("MO-PTE", l, "18", l["17"], "line 17")
    l["19"] = l["17"] - l["18"]
    l["20"], l["24"] = max(ZERO, l["19"] - l["12"]), max(ZERO, l["12"] - l["19"])
    l["22"] = _add(l, "g", 1, 14)
    if l["21"] + l["22"] > l["20"]:
        raise refuse('State MO Business', '21', "MO-PTE lines 21 and 22 cannot be more than the overpayment.", "MO-PTE lines 21 and 22 cannot be more than the overpayment.")
    l["23"] = l["20"] - l["21"] - l["22"]
