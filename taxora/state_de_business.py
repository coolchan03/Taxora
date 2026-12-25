"""Delaware business returns, 2025: Forms CIT-TAX, SCT-RTN, SCT-SSA, SCT-SSR and PRT-RTN.

Official forms and instructions, hash-pinned in data/de-2025-sources-sha256.json. Corporations pay 8.7 percent on income apportioned by gross receipts;
an S corporation pays 6.6 percent on behalf of its nonresident shareholders; partnerships file an information return. Percentages are carried to six
decimals and never rounded up. The credit form BUS-CRS, the net operating loss schedule and Delaware Schedule K-1 are not built; amounts are entered.
"""
from decimal import ROUND_DOWN, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")


def _add(l, prefix, first, last, column=""):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


def _share(top, bottom):
    return (top * 100 / bottom).quantize(SIX, rounding=ROUND_DOWN)


def _percent(value, form):
    share = Decimal(str(value))
    if not 0 <= share <= 100:
        raise refuse('State DE Business', 'n/a', f"{form}: a percentage is between 0 and 100.", f"{form}: a percentage is between 0 and 100.")
    return share.quantize(SIX, rounding=ROUND_DOWN)


_WHEN = ("delaware beginning", "delaware end", "everywhere beginning", "everywhere end")
_PROPERTY = "; ".join(f"p{r}{c} {w} {t}" for r, w in ((1, "property owned"), (2, "property rented at 8 times rent"), (4, "separately allocated property"))
                      for c, t in zip("abcd", _WHEN))
_WAGES = "w1a all wages delaware; w1b all wages everywhere; w2a executive officers delaware; w2b executive officers everywhere"
_RECEIPTS = ("g1a tangible property sales delaware; g1b tangible property sales everywhere; g2a other gross income delaware; "
             "g2b other gross income everywhere")


def _property(l, form):
    for c in "abcd":
        l["p3" + c] = l["p1" + c] + l["p2" + c]
        at_most(form, l, "p4" + c, l["p3" + c], "the property owned and rented")
        l["p5" + c] = l["p3" + c] - l["p4" + c]


def _wages_and_receipts(l, form):
    for c in "ab":
        at_most(form, l, "w2" + c, l["w1" + c], "all wages")
        l["w3" + c] = l["w1" + c] - l["w2" + c]
        l["g3" + c] = l["g1" + c] + l["g2" + c]
    at_most(form, l, "g3a", l["g3b"], "gross receipts everywhere")


def _factors(pairs, form):
    """The percent of each factor with an amount everywhere, their sum, and their average."""
    shares = []
    for inside, everywhere in pairs:
        if inside > everywhere:
            raise refuse('State DE Business', 'n/a', f"{form}: a Delaware factor is more than the amount everywhere.", f"{form}: a Delaware factor is more than the amount everywhere.")
        shares.append(_share(inside, everywhere) if everywhere else None)
    used = [s for s in shares if s is not None]
    if not used:
        raise refuse('State DE Business', 'n/a', f"{form}: the apportionment percentage needs property, wages or receipts everywhere.", f"{form}: the apportionment percentage needs property, wages or receipts everywhere.")
    return [s if s is not None else ZERO for s in shares], sum(used), (sum(used) / len(used)).quantize(SIX, rounding=ROUND_DOWN)


_INTEREST = ("foreign", "us securities", "affiliated companies", "state obligations", "other")


@sheet("DE", "Form CIT-TAX", "1 federal taxable income; 14 nonrefundable credits; 16 tentative tax paid; 17 credit carryover; 18 other payments; "
       "19 refundable credits; 22c credited to 2026; " +
       "; ".join(f"i{r}{c} interest row {r} {w}" for r in range(1, 6) for c, w in zip("abcde", _INTEREST)) + "; " +
       "; ".join(f"n{r}{c} {w} {t}" for r, w in enumerate(("rents and royalties", "patent and copyright royalties", "real property gains",
                                                         "depreciable property gains"), 1) for c, t in (("a", "within delaware"), ("b", "without delaware"))) +
       "; n5a interest within delaware; n7a expenses within delaware; n7b expenses without delaware; " + _RECEIPTS + "; " + _PROPERTY + "; " + _WAGES +
       "; s1 foreign dividends interest and royalties; s4 gain on us or delaware securities; s5 jobs credit wages; s6 accessibility deduction; "
       "s7 net operating loss carryover; s8 nonbusiness income cit sch; s9 licensed marijuana business expenses; a1 state income taxes deducted; "
       "a2 loss on us or delaware securities; a4 depletion and decoupling; a5 interest paid affiliated companies; a6 donations with delaware credits",
       signed="1 n3a n3b n4a n4b s8 a4", income_from_other_states=False)
def compute_cit_tax(l, income_from_other_states):
    """i is Schedule 1, n Schedule 2, g 3A, p 3C, w 3D, s 4A, a 4B; b1 to b3 are Schedule 3B. The rate applies to the smaller of lines 5 and 11."""
    require_state_package("DE")
    form = "Form CIT-TAX"
    for c in "abcde":
        l["i6" + c] = _add(l, "i", 1, 5, c)
    l["s2"], l["s3"], l["a3"] = l["i6b"], l["i6c"], l["i6d"]
    l["s10"] = _add(l, "s", 1, 9)
    l["a7"] = _add(l, "a", 1, 6)
    if not 0 <= l["s6"] <= 5000:
        raise refuse('State DE Business', '6', "Form CIT-TAX Schedule 4A line 6 is limited to $5,000.", "Form CIT-TAX Schedule 4A line 6 is limited to $5,000.")
    l["2"], l["4"] = l["s10"], l["a7"]
    l["3"] = l["1"] - l["2"]
    l["5"] = l["3"] + l["4"]
    if income_from_other_states:
        l["n5c"] = l["i6d"] + l["i6e"]
        at_most(form, l, "n5a", l["n5c"], "the Schedule 1 totals of columns 4 and 5")
        l["n5b"] = l["n5c"] - l["n5a"]
        for c in "ab":
            l["n6" + c] = _add(l, "n", 1, 5, c)
            l["n8" + c] = l["n6" + c] - l["n7" + c]
        for r in (1, 2, 3, 4, 6, 7, 8):
            l[f"n{r}c"] = l[f"n{r}a"] + l[f"n{r}b"]
        _property(l, form)
        l["p6a"] = whole((l["p5a"] + l["p5b"]) / 2)
        l["p6b"] = whole((l["p5c"] + l["p5d"]) / 2)
        _wages_and_receipts(l, form)
        if not l["g3b"]:
            raise refuse('State DE Business', 'n/a', "Form CIT-TAX Schedule 3A needs gross receipts within and without Delaware.", "Form CIT-TAX Schedule 3A needs gross receipts within and without Delaware.")
        l["b1"], l["b2"] = l["g3a"], l["g3b"]
        l["b3"] = _share(l["b1"], l["b2"])
        l["6"], l["10"] = l["n8c"], l["n8a"]
        l["7"] = l["5"] - l["6"]
        l["8"] = l["b3"]
        l["9"] = whole(l["7"] * l["8"] / 100)
        l["11"] = l["9"] + l["10"]
    else:
        if any(l[k] for k in l if k[0] in "ngpw"):
            raise refuse('State DE Business', 'n/a', "Form CIT-TAX Schedules 2 and 3 are only for income from other states; clear them or choose that option.", "Form CIT-TAX Schedules 2 and 3 are only for income from other states; clear them or choose that option.")
        l["11"] = l["5"]
    l["12"] = min(l["5"], l["11"])
    l["13"] = whole(max(ZERO, l["12"]) * Decimal("0.087"))
    l["15"] = max(ZERO, l["13"] - l["14"])
    l["20"] = _add(l, "", 16, 19)
    l["21"], l["22a"] = max(ZERO, l["15"] - l["20"]), max(ZERO, l["20"] - l["15"])
    at_most(form, l, "22c", l["22a"], "the overpayment on line 22a")
    l["22b"] = l["22a"] - l["22c"]


_FLOW = ("rental real estate", "other rentals", "interest", "dividends", "royalties", "short term capital gain", "long term capital gain", "section 1231 gain",
         "other income")
_DEDUCT = ("section 179", "charitable contributions", "other deductions", "depletion", "licensed marijuana business expenses")


def _columns(pairs):
    return "; ".join(f"{c}{r} {w} {t}" for r, w in pairs for c, t in (("a", "total"), ("b", "delaware")))


@sheet("DE", "Form SCT-SSA", "1 ordinary income; " + _columns(list(enumerate(_FLOW, 4)) + list(enumerate(_DEDUCT, 14))),
       signed="1 " + " ".join(f"{c}{r}" for c in "ab" for r in (4, 5, 9, 10, 11, 12)), delaware_percent="100")
def compute_sct_ssa(l, delaware_percent):
    """a lines are the total column and b lines the Delaware column. b20 goes to Form SCT-RTN line 1."""
    require_state_package("DE")
    l["2"] = _percent(delaware_percent, "Form SCT-SSA")
    l["3"] = whole(l["1"] * l["2"] / 100)
    l["a3"], l["b3"] = l["1"], l["3"]
    for c in "ab":
        l[c + "13"] = _add(l, c, 3, 12)
        l[c + "19"] = _add(l, c, 14, 18)
        l[c + "20"] = l[c + "13"] - l[c + "19"]


@sheet("DE", "Form SCT-RTN", "1 total net income from sct ssa; 2a us securities interest; 2b jobs credit wages; 4a other states interest; 4b depletion; "
       "4c donations with delaware credits; 9 estimated tax paid; 10 other payments; 11 nonrefundable credits; 12 refundable credits; " + _PROPERTY + "; " +
       _WAGES + "; " + _RECEIPTS, signed="1", nonresident_stock_percent="0", income_from_other_states=False)
def compute_sct_rtn(l, nonresident_stock_percent, income_from_other_states):
    """p is Schedule 1A, w 1B, g 1C, d 1D with the percentages q1, q2, q3 and the totals d7 and d8. Payments over the tax go to the shareholders."""
    require_state_package("DE")
    form = "Form SCT-RTN"
    l["2c"] = l["2a"] + l["2b"]
    l["3"] = l["1"] - l["2c"]
    l["4d"] = total(l, "4a", "4b", "4c")
    l["5"] = l["3"] + l["4d"]
    l["6"] = _percent(nonresident_stock_percent, form)
    l["7"] = whole(l["5"] * l["6"] / 100)
    l["8"] = whole(max(ZERO, l["7"]) * Decimal("0.066"))
    at_most(form, l, "11", l["8"], "the tax on line 8")
    l["13"] = _add(l, "", 9, 12)
    l["14"] = max(ZERO, l["8"] - l["13"])
    if income_from_other_states:
        _property(l, form)
        l["p6a"] = whole((l["p5a"] + l["p5b"]) / 2)
        l["p6b"] = whole((l["p5c"] + l["p5d"]) / 2)
        _wages_and_receipts(l, form)
        l["d1"], l["d2"], l["d3"], l["d4"], l["d5"], l["d6"] = (l[k] for k in ("p6a", "p6b", "w3a", "w3b", "g3a", "g3b"))
        (l["q1"], l["q2"], l["q3"]), l["d7"], l["d8"] = _factors([(l["d1"], l["d2"]), (l["d3"], l["d4"]), (l["d5"], l["d6"])], form)
    elif any(l[k] for k in l if k[0] in "pwg"):
        raise refuse('State DE Business', 'n/a', "Form SCT-RTN Schedule 1 is only for income from other states; clear it or choose that option.", "Form SCT-RTN Schedule 1 is only for income from other states; clear it or choose that option.")


@sheet("DE", "Form SCT-SSR", "; ".join(f"x{i} {w}" for i, w in list(enumerate(("ordinary income",) + _FLOW, 1)) + list(enumerate(_DEDUCT, 12)) +
       [(19, "us securities interest"), (20, "jobs credit wages"), (21, "other states interest"), (22, "oil and gas depletion"),
        (23, "donations with delaware credits"), (24, "nonrefundable credits"), (25, "refundable credits"), (26, "estimated tax paid for nonresident")]),
       signed="x1 x2 x3 x7 x8 x9 x10", delaware_resident=True)
def compute_sct_ssr(l, delaware_resident):
    """One shareholder's share. A resident prints in column A and a nonresident in column B; only a nonresident has line 26."""
    require_state_package("DE")
    if delaware_resident and l["x26"]:
        raise refuse('State DE Business', '26', "Form SCT-SSR line 26 is only for a nonresident shareholder.", "Form SCT-SSR line 26 is only for a nonresident shareholder.")
    l["x11"] = _add(l, "x", 1, 10)
    l["x17"] = _add(l, "x", 12, 16)
    l["x18"] = l["x11"] - l["x17"]
    column = "a" if delaware_resident else "b"
    for i in range(1, 27):
        value = l.pop(f"x{i}")
        if i < 26 or not delaware_resident:
            l[f"{column}{i}"] = value


_PRT = [(5, "rental real estate"), (6, "other rentals"), (7, "guaranteed payments"), (8, "interest"), (9, "dividends"), (10, "royalties"),
        (11, "short term capital gain"), (12, "long term capital gain"), (13, "section 1231 gain"), (14, "other income"), (16, "charitable contributions"),
        (17, "section 179"), (18, "investment expenses"), (19, "other deductions"), (20, "licensed marijuana business expenses")]


@sheet("DE", "Form PRT-RTN", "1 ordinary income; " + _columns(_PRT) + "; 12b collectible gain; 12c unrecaptured section 1250 gain; " + _PROPERTY +
       "; w8a wages delaware; w8b wages everywhere; g9a tangible property sales delaware; g9b tangible property sales everywhere; "
       "g10a other gross income delaware; g10b other gross income everywhere",
       signed="1 12b " + " ".join(f"{c}{r}" for c in "ab" for r in (5, 6, 11, 12, 13, 14)), income_from_other_states=False)
def compute_prt_rtn(l, income_from_other_states):
    """a lines are the total column and b lines the Delaware column; a12 and b12 are line 12a. p, w, g, d and q lines are Schedule 2."""
    require_state_package("DE")
    form = "Form PRT-RTN"
    if income_from_other_states:
        _property(l, form)
        for c, (start, end) in (("a", "ab"), ("b", "cd")):
            l["p6" + c] = l["p5" + start] + l["p5" + end]
            l["p7" + c] = whole(l["p6" + c] / 2)
            l["g11" + c] = l["g9" + c] + l["g10" + c]
        for d, k in ((12, "p7"), (13, "w8"), (14, "g11")):
            l[f"d{d}a"], l[f"d{d}b"] = l[k + "a"], l[k + "b"]
        (l["q12"], l["q13"], l["q14"]), l["d15"], l["d16"] = _factors([(l[f"d{d}a"], l[f"d{d}b"]) for d in (12, 13, 14)], form)
        l["2"] = l["d16"]
    else:
        if any(l[k] for k in l if k[0] in "pwg"):
            raise refuse('State DE Business', 'n/a', "Form PRT-RTN Schedule 2 is only for income from other states; clear it or choose that option.", "Form PRT-RTN Schedule 2 is only for income from other states; clear it or choose that option.")
        for row, _ in _PRT:
            if l[f"b{row}"] not in (ZERO, l[f"a{row}"]):
                raise refuse('State DE Business', 'see message', f"Form PRT-RTN line {row}: both columns are the same when all income is from Delaware.", f"Form PRT-RTN line {row}: both columns are the same when all income is from Delaware.")
            l[f"b{row}"] = l[f"a{row}"]
        l["2"] = Decimal(100)
    l["3"] = whole(l["1"] * l["2"] / 100)
    l["a4"], l["b4"] = l["1"], l["3"]
    for c in "ab":
        l[c + "15"] = _add(l, c, 4, 14)
