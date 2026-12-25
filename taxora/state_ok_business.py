"""Oklahoma business returns, 2025: Forms 512 (corporation), 512-S (S corporation), 514 (partnership) and the 514-PT composite schedule.

Official 2025 packets (forms and instructions together), hash-pinned in data/ok-2025-sources-sha256.json. Oklahoma prints these forms for information:
the returns themselves are filed electronically. Tax is 4 percent; individual and trust partners in a composite return pay 4.75 percent, prorated.
Unitary income is apportioned by the plain average of the property, payroll and sales percentages that have an amount everywhere.
Entered, not computed: the direct accounting column B, loss carryovers and their 80 percent limit, credits (Form 511-CR), late interest and penalties,
electing entity tax (Form 587-PTE). Refused: consolidated returns (Form 512-TI). Parts of the forms that list owners or balance sheets are not filled.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FOUR = Decimal("0.0001")
RATE = Decimal("0.04")


def _add(l, prefix, first, last, column=""):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


def _two(prefix, names):
    """Entered lines for column a (federal) and column b (Oklahoma); a name ending in ! exists only in column b, in ? only in column a."""
    out = []
    for line, name in names:
        columns = (("b", "oklahoma"),) if name.endswith("!") else (("a", "federal"),) if name.endswith("?") else (("a", "federal"), ("b", "oklahoma"))
        out += [f"{prefix}{line}{c} {name.rstrip('!?')} {words}" for c, words in columns]
    return "; ".join(out)


_FACTORS = ("; ".join(f"f{n}{c} {name} {where}" for n, name in ((1, "inventories"), (2, "depreciable property"), (3, "land"), (5, "net annual rent"),
                                                               (7, "payroll"), (8, "officer salaries")) for c, where in (("a", "oklahoma"), ("b", "everywhere")))
            + "; f10a sales shipped in from outside; f11a sales shipped within oklahoma; f12a sales to us government; f13a sales where not taxable; "
              "f14b sales everywhere")


def _apportion(l, form, unitary):
    """Rows: 4 owned total, 5 rent x 8, 6 property, 9 payroll, 14 sales; f15 total percent, f16 the average."""
    lines = [n for n in l if n[0] == "f"]
    if not unitary:
        if any(l[n] for n in lines):
            raise refuse('State OK Business', 'n/a', f"{form}: the apportionment formula is for a unitary business. Turn on unitary business or clear it.", f"{form}: the apportionment formula is for a unitary business. Turn on unitary business or clear it.")
        return ZERO
    for c in "ab":
        l["f5" + c] *= 8
        l["f4" + c] = _add(l, "f", 1, 3, c)
        l["f6" + c] = l["f4" + c] + l["f5" + c]
        l["f9" + c] = l["f7" + c] - l["f8" + c]
    l["f14a"] = _add(l, "f", 10, 13, "a")
    percents = []
    for row, words in (("f6", "property"), ("f9", "payroll"), ("f14", "sales")):
        if l[row + "a"] > l[row + "b"] or l[row + "a"] < 0:
            raise refuse('State OK Business', 'n/a', f"{form}: Oklahoma {words} has to be between zero and {words} everywhere.", f"{form}: Oklahoma {words} has to be between zero and {words} everywhere.")
        if l[row + "b"]:
            l[row + "c"] = (l[row + "a"] / l[row + "b"] * 100).quantize(FOUR)
            percents.append(l[row + "c"])
    if not percents:
        raise refuse('State OK Business', 'n/a', f"{form}: a unitary business needs property, payroll or sales everywhere.", f"{form}: a unitary business needs property, payroll or sales everywhere.")
    l["f15"] = sum(percents)
    l["f16"] = (l["f15"] / len(percents)).quantize(FOUR)
    return l["f16"]


_PAYMENTS = ("3 other credits from form 511cr; 5 estimated tax payments; 6 paid with extension; 7 oklahoma withholding; 8 refundable credit form 578; "
             "9 paid with original return; 10 refund or overpayment applied before; 13 credited to 2026; ")
_LATE = "18 underpayment interest; 19a late penalty; 19b late interest; 14 donations; "


def _settle(l, form, partnership=False):
    """Lines 2 to the end; `l['2']` holds the tax."""
    at_most(form, l, "3", l["2"], "the tax on line 2")
    l["4"] = l["2"] - l["3"]
    l["11"] = _add(l, "", 5, 9) - l["10"]
    l["12"] = max(ZERO, l["11"] - l["4"])
    due = max(ZERO, l["4"] - l["11"])
    if partnership:
        at_most(form, l, "13", l["12"], "the overpayment on line 12")
        l["14"], l["15"] = l["12"] - l["13"], due
        l["18"] = due + l["16"] + l["17a"] + l["17b"]
        return
    l["15"] = l["13"] + l["14"]
    if l["15"] > l["12"]:
        raise refuse('State OK Business', '13', f"{form} lines 13 and 14: the credit and donations cannot be more than the overpayment on line 12.", f"{form} lines 13 and 14: the credit and donations cannot be more than the overpayment on line 12.")
    l["16"], l["17"] = l["12"] - l["15"], due
    l["20"] = due + l["18"] + l["19a"] + l["19b"]


_CORPORATE = (("1", "net receipts"), ("2", "cost of goods sold"), ("4", "dividends"), ("5", "us obligation interest?"), ("6", "other interest"),
              ("7", "rents"), ("8", "royalties"), ("9", "net capital gains"), ("10", "other income"), ("11", "federal depreciation added back!"),
              ("13", "officers"), ("14", "salaries"), ("15", "repairs"), ("16", "bad debts"), ("17", "rent paid"), ("18", "taxes"), ("19", "interest paid"),
              ("20", "charitable"), ("21", "depreciation"), ("22", "depletion"), ("23", "advertising"), ("24", "pension plans"), ("25", "employee benefits"),
              ("26", "capital gain deduction!"), ("27", "other deductions"), ("28", "oklahoma bonus depreciation!"), ("31", "net operating loss deduction"))


@sheet("OK", "Form 512", _two("a", _CORPORATE) + "; b6b state and municipal interest oklahoma; " + _two("b", (("9", "ordinary gain"), ("31", "special deductions")))
       + "; c2a unitary depreciation added back; c2b unitary bonus depreciation; c3a taxes based on income; c3b federal net operating loss; "
       "c3c unallowable deductions; c3d other additions; c4a allocated item 1; c4b allocated item 2; c4c allocated item 3; c4d allocated item 4; "
       "c7a oklahoma allocated item 1; c7b oklahoma allocated item 2; c7c oklahoma allocated item 3; c7d unitary capital gain deduction; "
       "c7e unitary oklahoma loss deduction; " + _FACTORS + "; r housing credit recapture or section 965 installment; " + _PAYMENTS + _LATE.rstrip("; "),
       signed="a9a a9b a10a a10b b9a b9b c4a c4b c4c c4d c7a c7b c7c", unitary_business=False, consolidated=False)
def compute_512(l, unitary_business, consolidated):
    """a and b are Part 1 (b: second lettered line), c Part 2, f the apportionment formula. Column a federal, column b Oklahoma."""
    require_state_package("OK")
    form = "Form 512"
    if consolidated:
        raise refuse('State OK Business', 'n/a', f"{form}: a consolidated return needs Form 512-TI, which is not supported.", f"{form}: a consolidated return needs Form 512-TI, which is not supported.")
    percent = _apportion(l, form, unitary_business)
    part_2 = [n for n in l if n[0] == "c"]
    if not unitary_business and any(l[n] for n in part_2):
        raise refuse('State OK Business', 'n/a', f"{form}: Part 2 is for a unitary business. Turn on unitary business or clear it.", f"{form}: Part 2 is for a unitary business. Turn on unitary business or clear it.")
    if unitary_business and any(v for n, v in l.items() if n[0] in "ab" and n[-1] == "b"):
        raise refuse('State OK Business', 'n/a', f"{form}: a unitary business leaves Part 1 column B blank and uses Part 2.", f"{form}: a unitary business leaves Part 1 column B blank and uses Part 2.")
    for c in ("a",) if unitary_business else ("a", "b"):
        get = lambda *names: sum((l.get(n + c, ZERO) for n in names), ZERO)
        l["a3" + c] = get("a1") - get("a2")
        l["a12" + c] = get("a3", "a4", "a5", "a6", "b6", "a7", "a8", "a9", "b9", "a10", "a11")
        l["a29" + c] = get(*(f"a{n}" for n in range(13, 29)))
        l["a30" + c] = get("a12") - get("a29")
        if l["a31" + c] > max(ZERO, l["a30" + c]):
            raise refuse('State OK Business', '31(a)', f"{form} Part 1 line 31(a): the loss deduction cannot be more than the income on line 30.", f"{form} Part 1 line 31(a): the loss deduction cannot be more than the income on line 30.")
        l["a32" + c] = get("a30") - get("a31", "b31")
    if unitary_business:
        l["c1"] = l["a32a"]
        l["c2z"] = l["c2a"] - l["c2b"]
        l["c3e"], l["c4e"] = total(l, "c3a", "c3b", "c3c", "c3d"), total(l, "c4a", "c4b", "c4c", "c4d")
        l["c5"] = l["c1"] + l["c2z"] + l["c3e"] - l["c4e"]
        l["c6p"], l["c6"] = percent, whole(l["c5"] * percent / 100)
        before = l["c6"] + total(l, "c7a", "c7b", "c7c") - l["c7d"]
        if l["c7e"] > max(ZERO, before):
            raise refuse('State OK Business', '7(e)', f"{form} Part 2 line 7(e): the loss deduction cannot be more than the income before it.", f"{form} Part 2 line 7(e): the loss deduction cannot be more than the income before it.")
        l["c8"] = before - l["c7e"]
        # The accrued tax: income less the income covered by credits, divided by 26.
        l["c9"] = max(ZERO, whole((l["c8"] - l["3"] / RATE) / 26))
        l["c10"] = l["1"] = l["c8"] - l["c9"]
        l["n"] = l["c7e"]
    else:
        l["1"], l["n"] = l["a32b"], l["a31b"]
    l["2"] = whole(max(ZERO, l["1"]) * RATE) + l.pop("r")
    _settle(l, form)


def _entity(l, form, unitary, rows, owner):
    """Ordinary income (a), owner items (b, i for the interest and portfolio lines) and the unitary computation (c) of Forms 512-S and 514."""
    income, wages, ordinary = rows
    first_deduction, total_income, owner_deduction, net = owner
    percent = _apportion(l, form, unitary)
    if not unitary and any(v for n, v in l.items() if n[0] == "c"):
        raise refuse('State OK Business', 'n/a', f"{form}: Part 4 is for a unitary business. Turn on unitary business or clear it.", f"{form}: Part 4 is for a unitary business. Turn on unitary business or clear it.")
    if unitary and any(v for n, v in l.items() if n[0] in "abi" and n[-1] == "b"):
        raise refuse('State OK Business', 'n/a', f"{form}: a unitary business leaves column B blank and uses Part 4.", f"{form}: a unitary business leaves column B blank and uses Part 4.")
    for c in ("a",) if unitary else ("a", "b"):
        get = lambda *names: sum((l.get(n + c, ZERO) for n in names), ZERO)
        l["a3" + c] = get("a1") - get("a2")
        l[f"a{income}{c}"] = get(*(f"a{n}" for n in range(3, income)))
        l[f"a{wages}{c}"] = get(*(f"a{n}" for n in range(income + 1, wages)))
        l[f"a{ordinary}{c}"] = l["b1" + c] = get(f"a{income}") - get(f"a{wages}")
        l[f"b{total_income}{c}"] = get(*(f"b{n}" for n in range(1, total_income)), *(f"i{n}" for n in range(1, 10)))
        l[f"b{owner_deduction}{c}"] = get(*(f"b{n}" for n in range(first_deduction, owner_deduction)))
        l[f"b{net}{c}"] = get(f"b{total_income}") - get(f"b{owner_deduction}")
    if unitary:
        l["c1"] = l[f"b{net}a"]
        l["c2z"] = l["c2a"] - l["c2b"]
        l["c3e"] = total(l, *(n for n in ("c3a", "c3b", "c3c", "c3d") if n in l))
        l["c4d"], l["c7e"] = total(l, "c4a", "c4b", "c4c"), total(l, "c7a", "c7b", "c7c", "c7d")
        l["c5"] = l["c1"] + l["c2z"] + l["c3e"] - l["c4d"]
        l["c6p"], l["c6"] = percent, whole(l["c5"] * percent / 100)
        l["c8"] = l[f"b{net}b"] = l["c6"] + l["c7e"]


_UNITARY = ("c2a unitary depreciation added back; c2b unitary bonus depreciation; {adds}; c4a us obligation interest; c4b allocated item 2; "
            "c4c allocated item 3; c7a oklahoma allocated item 1; c7b oklahoma allocated item 2; c7c oklahoma allocated item 3; c7d oklahoma allocated item 4; ")
_S_TRADE = (("1", "net receipts"), ("2", "cost of goods sold"), ("4", "form 4797 gain"), ("5", "other income"), ("6", "federal depreciation added back!"),
            ("8", "officers"), ("9", "salaries"), ("10", "repairs"), ("11", "bad debts"), ("12", "rent paid"), ("13", "taxes"), ("14", "interest paid"),
            ("15", "depreciation"), ("16", "depletion"), ("17", "advertising"), ("18", "pension plans"), ("19", "employee benefits"),
            ("20", "other deductions"), ("21", "oklahoma bonus depreciation!"))
_S_OWNERS = (("2", "rental real estate"), ("3", "other rental"), ("5", "dividends"), ("6", "royalties"), ("7", "short term gain"), ("8", "long term gain"),
             ("9", "section 1231 gain"), ("10", "other items"), ("12", "section 179"), ("13", "contributions"), ("14", "portfolio deductions"),
             ("15", "drilling costs"), ("16", "other owner deductions"))
_INTEREST = (("1", "loan interest"), ("2", "state and municipal interest!"), ("3", "us interest?"), ("4", "other interest"))
_BOTH = " ".join


def _signs(prefix, *lines):
    return _BOTH(f"{prefix}{n}{c}" for n in lines for c in "ab")


@sheet("OK", "Form 512-S", "1a nonresident share of income; 1b nonresident capital gain deduction; 1c nonresident deductions; "
       "e1 electing entity income form 587pte; 2b electing entity tax part 1; 2c electing entity tax part 2; "
       "r housing credit recapture or section 965 installment; " + _two("a", _S_TRADE) + "; " + _two("b", _S_OWNERS) + "; " + _two("i", _INTEREST) + "; "
       + _UNITARY.format(adds="c3a taxes based on income; c3b unallowable deductions; c3c other income added; c3d other additions") + _FACTORS + "; " + _PAYMENTS
       + _LATE.rstrip("; "),
       signed="1a e1 " + _signs("a", 4, 5) + " " + _signs("b", 2, 3, 7, 8, 9, 10) + " c4b c4c c7a c7b c7c c7d", unitary_business=False, electing_entity=False)
def compute_512s(l, unitary_business, electing_entity):
    """a is Part 2, b Part 3 (i its line 4), c Part 4, f the apportionment formula. Column a federal, column b Oklahoma."""
    require_state_package("OK")
    form = "Form 512-S"
    _entity(l, form, unitary_business, (7, 22, 23), (12, 11, 17, 18))
    nonresident, elected = any(l[n] for n in ("1a", "1b", "1c")), any(l[n] for n in ("e1", "2b", "2c"))
    if (nonresident and electing_entity) or (elected and not electing_entity):
        raise refuse('State OK Business', '1a', f"{form} Part 1: an electing entity uses Form 587-PTE amounts; others use lines 1a to 1c for nonresidents without Form 512-SA.", f"{form} Part 1: an electing entity uses Form 587-PTE amounts; others use lines 1a to 1c for nonresidents without Form 512-SA.")
    income = l.pop("e1")
    l["1"] = income if electing_entity else l["1a"] - l["1b"] - l["1c"]
    if not electing_entity:
        l["2a"] = whole(max(ZERO, l["1"]) * RATE)
    l["2"] = (l["2b"] + l["2c"] if electing_entity else l["2a"]) + l.pop("r")
    _settle(l, form)


_P_TRADE = (("1", "net receipts"), ("2", "cost of goods sold"), ("4", "other partnerships"), ("5", "net farm profit"), ("6", "form 4797 gain"),
            ("7", "other income"), ("8", "federal depreciation added back!"), ("10", "salaries"), ("11", "guaranteed payments"), ("12", "repairs"),
            ("13", "bad debts"), ("14", "rent paid"), ("15", "taxes"), ("16", "interest paid"), ("17", "depreciation"), ("18", "depletion"),
            ("19", "retirement plans"), ("20", "employee benefits"), ("21", "other deductions"), ("22", "oklahoma bonus depreciation!"))
_P_OWNERS = (("2", "rental real estate"), ("3", "other rental"), ("5", "section 1231 gain"), ("6", "other items"), ("8", "contributions"),
             ("9", "section 179"), ("10", "portfolio deductions"), ("11", "depletion not oil and gas"), ("12", "drilling costs"), ("13", "other owner deductions"))
_PORTFOLIO = _INTEREST + (("5", "dividends"), ("6", "royalties"), ("7", "short term gain"), ("8", "long term gain"), ("9", "other portfolio income"))


@sheet("OK", "Form 514", "1 nonresident share of income or electing entity income; 2a composite tax from form 514pt; 2b electing entity tax part 1; "
       "2c electing entity tax part 2; r housing credit recapture or section 965 installment; " + _two("a", _P_TRADE) + "; " + _two("b", _P_OWNERS) + "; "
       + _two("i", _PORTFOLIO) + "; " + _UNITARY.format(adds="c3a other additions; c3b unallowable deductions; c3c other income added") + _FACTORS + "; " + _PAYMENTS
       + "16 underpayment interest; 17a late penalty; 17b late interest",
       signed="1 " + _signs("a", 4, 5, 6, 7) + " " + _signs("b", 2, 3, 5, 6) + " " + _signs("i", 7, 8, 9) + " c4b c4c c7a c7b c7c c7d", unitary_business=False)
def compute_514(l, unitary_business):
    """a is Part 2, b Part 3 (i its line 4), c Part 4, f the apportionment formula. Column a federal, column b Oklahoma."""
    require_state_package("OK")
    form = "Form 514"
    _entity(l, form, unitary_business, (9, 23, 24), (8, 7, 14, 15))
    if l["2a"] and (l["2b"] or l["2c"]):
        raise refuse('State OK Business', '2a', f"{form} Part 1: enter line 2a for a composite return, or lines 2b and 2c for an electing entity, not both.", f"{form} Part 1: enter line 2a for a composite return, or lines 2b and 2c for an electing entity, not both.")
    l["2"] = l["2a"] + l["2b"] + l["2c"] + l.pop("r")
    _settle(l, form, partnership=True)


@sheet("OK", "Form 514-PT", "; ".join(f"b{n} partner {n} federal income; c{n} partner {n} oklahoma additions and subtractions; f{n} partner {n} oklahoma income"
                                      for n in range(1, 16)), signed=" ".join(f"{c}{n}" for n in range(1, 16) for c in "bcf"), entity_partners="")
def compute_514pt(l, entity_partners):
    """entity_partners lists the rows that are corporations, S corporations or partnerships, such as 2, 5: they pay 4 percent of column F."""
    require_state_package("OK")
    form = "Form 514-PT"
    listed = [t.strip() for t in str(entity_partners).split(",") if t.strip()]
    if any(not t.isdigit() or not 1 <= int(t) <= 15 for t in listed):
        raise refuse('State OK Business', 'n/a', f"{form}: list the entity partners by row number, such as 2, 5.", f"{form}: list the entity partners by row number, such as 2, 5.")
    entities = {int(t) for t in listed}
    l["j"] = l["k"] = ZERO
    for n in range(1, 16):
        b, c, f = (l[f"{x}{n}"] for x in "bcf")
        if n in entities:
            if b or c:
                raise refuse('State OK Business', 'n/a', f"{form} row {n}: a corporation or partnership uses only column F.", f"{form} row {n}: a corporation or partnership uses only column F.")
            tax = whole(max(ZERO, f) * RATE)
        elif not (b or c or f):
            continue
        else:
            d = l[f"d{n}"] = b + c
            l[f"e{n}"] = whole(max(ZERO, d) * Decimal("0.0475"))
            share = min(Decimal(100), max(ZERO, f) / d * 100) if d > 0 else ZERO
            l[f"g{n}"] = share.quantize(Decimal("0.01"))
            tax = whole(l[f"e{n}"] * l[f"g{n}"] / 100)
        l[f"h{n}"] = tax
        l["j"] += f
        l["k"] += tax
