"""Oregon business returns, 2025: Forms OR-20, OR-20-INC, OR-20-S and OR-65 with Schedules OR-AP and OR-ASC-CORP.

Official forms and instructions, hash-pinned in data/or-2025-sources-sha256.json. Tax is 6.6 percent to $1 million and 7.6 percent above; the minimum
tax follows Oregon sales (C corporations) or is $150 (S corporations and partnerships). Percentages have four decimals. OR-FCG-20, OR-37, OR-PI and
OR-24 are not built; their amounts are entered or left out. Form OR-21 is calculated from its instructions and has no blank to print.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, brackets, ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATES = ((0, "0", "0.066"), (1000000, "66000", "0.076"))
SMALL_MINIMUM = Decimal(150)
MINIMUM_TAX = ((100000000, 100000), (75000000, 75000), (50000000, 50000), (25000000, 30000), (10000000, 15000), (7000000, 7500), (5000000, 4000),
               (3000000, 2000), (2000000, 1500), (1000000, 1000), (500000, 500), (0, 150))


def _add(l, prefix, first, last):
    return total(l, *(f"{prefix}{i}" for i in range(first, last + 1)))


def _tax(income):
    return whole(brackets(max(ZERO, income), RATES))


def _percent(value, apportioned, form):
    share = Decimal(str(value or "0")).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP")
    if not 0 <= share <= 100:
        raise refuse('State OR Business', 'n/a', f"{form}: the apportionment percentage is between 0 and 100.", f"{form}: the apportionment percentage is between 0 and 100.")
    if not apportioned and share not in (0, 100):
        raise refuse('State OR Business', 'n/a', f"{form}: enter the Schedule OR-AP percentage only when income is apportioned.", f"{form}: enter the Schedule OR-AP percentage only when income is apportioned.")
    return share if apportioned else Decimal(100)


_PAYMENTS = "; ".join(f"e{i} schedule es quarter {i}" for i in range(1, 5)) + "; e5 overpayment from another year; e6 extension and other prepayments"


def _prepaid(l):
    l["e8"] = _add(l, "e", 1, 6) + l.get("e7", ZERO)
    return l["e8"]


def _finish(l, tax, paid, first, form):
    """Ten lines in a row: due, over, penalty, interest, underpayment interest, their total, total due, refund, applied, net refund."""
    due, over, p1, p2, p3, charges, owed, refund, applied, net = (str(first + i) for i in range(10))
    l[due], l[over] = max(ZERO, l[tax] - paid), max(ZERO, paid - l[tax])
    l[charges] = total(l, p1, p2, p3)
    balance = l[due] - l[over] + l[charges]
    l[owed], l[refund] = max(ZERO, balance), max(ZERO, -balance)
    at_most(form, l, applied, l[refund], "the refund available")
    l[net] = l[refund] - l[applied]


_PROPERTY = ("inventories", "buildings and depreciable assets", "land", "other assets", "construction in progress to subtract",
             "rented property at 8 times rent", "net income real property insurance only", "interest on real property loans insurance only")
_SALES = ("shipped from outside oregon", "shipped from inside oregon", "shipped to us government", "shipped to purchasers where not taxable",
          "partnership sales schedule or pi", "other business receipts", "direct premiums insurance only", "annuity considerations insurance only",
          "finance and service charges insurance only")


@sheet("OR", "Schedule OR-AP", "; ".join(f"{i}{c} {w} {p}" for c, p in (("a", "oregon"), ("b", "everywhere")) for i, w in enumerate(_PROPERTY, 1)) +
       "; 10a officers pay oregon; 11a other wages oregon; 10b officers pay everywhere; 11b other wages everywhere; " +
       "; ".join(f"{i} {w}" for i, w in enumerate(_SALES, 13)) + "; 22b total sales everywhere; t1 income from the return; "
       "t2 net nonapportionable income; t3 prior year installment gains; t7 nonapportionable income to oregon; t8 installment gains to oregon; "
       "t10a oregon net loss from prior years; t10b net capital loss from other years", signed="t1 t2 t3 t7 t8",
       utility_or_telecommunications_election=False)
def compute_or_ap(l, utility_or_telecommunications_election):
    """t1-t12 are Part 2. The utility and telecommunications election uses the double-weighted sales worksheet of the instructions."""
    require_state_package("OR")
    for c in "ab":
        l["9" + c] = total(l, *(f"{i}{c}" for i in (1, 2, 3, 4, 6, 7, 8))) - l["5" + c]
        l["12" + c] = l["10" + c] + l["11" + c]
        if l["9" + c] < 0:
            raise refuse('State OR Business', '5', "Schedule OR-AP line 5 cannot be more than the property on lines 1 to 8.", "Schedule OR-AP line 5 cannot be more than the property on lines 1 to 8.")
    l["22a"] = _add(l, "", 13, 21)
    for line in ("9", "12", "22"):
        at_most("Schedule OR-AP", l, line + "a", l[line + "b"], f"line {line}b")
    sales = ratio(l["22a"] * 100, l["22b"], 4, cap=False)
    if utility_or_telecommunications_election:
        parts = [ratio(l[f + "a"] * 100, l[f + "b"], 4, cap=False) for f in ("9", "12")] + [sales, sales]
        used = sum(1 for f in ("9", "12", "22", "22") if l[f + "b"])
        if not used:
            raise refuse('State OR Business', 'n/a', "Schedule OR-AP needs property, payroll or sales everywhere.", "Schedule OR-AP needs property, payroll or sales everywhere.")
        l["23"] = (sum(parts) / used).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP")
    elif not l["22b"]:
        raise refuse('State OR Business', '22b', "Schedule OR-AP needs total sales everywhere on line 22b.", "Schedule OR-AP needs total sales everywhere on line 22b.")
    else:
        l["23"] = sales
    l["t4"] = l["t1"] - l["t2"] - l["t3"]
    l["t5"] = l["23"]
    l["t6"] = whole(l["t4"] * l["23"] / 100)
    l["t9"] = total(l, "t6", "t7", "t8")
    l["t11"] = l["t10a"] + l["t10b"]
    l["t12"] = l["t9"] - l["t11"]


@sheet("OR", "Form OR-20", "n oregon sales; 1 federal taxable income; 2 additions or asc corp; 4 subtractions or asc corp; 6 net loss deduction; "
       "7 net capital loss deduction; 9 oregon taxable income from or ap; 11 farm gain adjustment or fcg 20; 15 tax adjustments; 17 standard credits; "
       "19 carryforward credits; 21 lifo recapture subtraction; 24 withholding on your behalf; 27 penalty; 28 interest; 29 underpayment interest or 37; "
       "33 refund credited to estimated tax; " + _PAYMENTS + "; e7 refundable credits", signed="1 9", apportioned=False, oregon_percent="0",
       exempt_from_minimum_tax=False)
def compute_or_20(l, apportioned, oregon_percent, exempt_from_minimum_tax):
    """n is question N. Credits never bring the tax under the minimum tax."""
    require_state_package("OR")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["8"] = _percent(oregon_percent, apportioned, "Form OR-20")
    if apportioned:
        if l["6"] or l["7"]:
            raise refuse('State OR Business', '6', "Form OR-20 lines 6 and 7 go on Schedule OR-AP lines 10a and 10b when income is apportioned.", "Form OR-20 lines 6 and 7 go on Schedule OR-AP lines 10a and 10b when income is apportioned.")
    elif l["9"]:
        raise refuse('State OR Business', '9', "Form OR-20 line 9 is entered only from Schedule OR-AP.", "Form OR-20 line 9 is entered only from Schedule OR-AP.")
    else:
        l["9"] = l["5"] - l["6"] - l["7"]
    l["10"] = _tax(l["9"])
    at_most("Form OR-20", l, "11", l["10"], "line 10")
    l["12"] = l["10"] - l["11"]
    l["13"] = ZERO if exempt_from_minimum_tax else next(Decimal(tax) for floor, tax in MINIMUM_TAX if l["n"] >= floor)
    l["14"] = max(l["12"], l["13"])
    l["16"] = l["14"] + l["15"]
    l["18"] = max(l["13"], l["16"] - l["17"])
    l["20"] = max(l["13"], l["18"] - l["19"])
    l["22"] = max(l["13"], l["20"] - l["21"])
    l["23"] = _prepaid(l)
    _finish(l, "22", l["23"] + l["24"], 25, "Form OR-20")


@sheet("OR", "Form OR-20-INC", "m oregon sales; 1 federal taxable income; 2 additions or asc corp; 4 subtractions or asc corp; "
       "7 oregon taxable income from or ap; 9 tax adjustments; 11 standard credits; 13 carryforward credits; 15 lifo recapture subtraction; "
       "18 withholding on your behalf; 21 penalty; 22 interest; 23 underpayment interest or 37; 27 refund credited to estimated tax; " + _PAYMENTS +
       "; e7 refundable credits", signed="1 7", apportioned=True, oregon_percent="0")
def compute_or_20_inc(l, apportioned, oregon_percent):
    """For corporations with Oregon-source income that do no business in Oregon. There is no minimum tax."""
    require_state_package("OR")
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"] = _percent(oregon_percent, apportioned, "Form OR-20-INC")
    if not apportioned:
        if l["7"]:
            raise refuse('State OR Business', '7', "Form OR-20-INC line 7 is entered only from Schedule OR-AP.", "Form OR-20-INC line 7 is entered only from Schedule OR-AP.")
        l["7"] = l["5"]
    l["8"] = _tax(l["7"])
    l["10"] = l["8"] + l["9"]
    l["12"] = max(ZERO, l["10"] - l["11"])
    l["14"] = max(ZERO, l["12"] - l["13"])
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17"] = _prepaid(l)
    _finish(l, "16", l["17"] + l["18"], 19, "Form OR-20-INC")


@sheet("OR", "Form OR-20-S", "j ordinary business income form 1120s; k oregon sales; 1a built in gains; 1b excess net passive income; "
       "2 additions or asc corp; 3 subtractions or asc corp; 5 net loss from c corporation years; 7 oregon taxable income from or ap; "
       "9 farm gain adjustment or fcg 20; 13 installment sales interest; 15 carryforward credits; 17 lifo recapture addition; 22 penalty; 23 interest; "
       "24 underpayment interest or 37; 28 refund credited to estimated tax; s1 other states bond interest; s2 depreciable property addition; "
       "s3 other addition; s5 us government interest; s6 depreciable property subtraction; s7 work opportunity wage reduction; s8 other subtraction; " +
       _PAYMENTS, signed="j 7 s2 s6", apportioned=False, oregon_percent="0", income_tax_filer=False)
def compute_or_20_s(l, apportioned, oregon_percent, income_tax_filer):
    """s is Schedule SM. Income tax filers (no business done in Oregon) have no minimum tax. The net loss comes off built-in gains only."""
    require_state_package("OR")
    l["1c"] = l["1a"] + l["1b"]
    l["4"] = l["1c"] + l["2"] - l["3"]
    l["6"] = _percent(oregon_percent, apportioned, "Form OR-20-S")
    at_most("Form OR-20-S", l, "5", l["1a"], "line 1a, the built-in gains")
    if apportioned:
        if l["5"]:
            raise refuse('State OR Business', '5', "Form OR-20-S line 5 goes on Schedule OR-AP line 10a when income is apportioned.", "Form OR-20-S line 5 goes on Schedule OR-AP line 10a when income is apportioned.")
    elif l["7"]:
        raise refuse('State OR Business', '7', "Form OR-20-S line 7 is entered only from Schedule OR-AP.", "Form OR-20-S line 7 is entered only from Schedule OR-AP.")
    else:
        l["7"] = max(ZERO, l["4"] - l["5"])
    l["8"] = _tax(l["7"]) if l["1c"] else ZERO
    at_most("Form OR-20-S", l, "9", l["8"], "line 8")
    l["10"] = l["8"] - l["9"]
    l["11"] = ZERO if income_tax_filer else SMALL_MINIMUM
    l["12"] = max(l["10"], l["11"])
    l["14"] = l["12"] + l["13"]
    at_most("Form OR-20-S", l, "15", l["12"] - l["11"], "the tax above the minimum tax")
    l["16"] = l["14"] - l["15"]
    l["18"] = l["16"] + l["17"]
    l["19"] = _prepaid(l)
    _finish(l, "18", l["19"], 20, "Form OR-20-S")
    l["s4"] = _add(l, "s", 1, 3)
    l["s9"] = _add(l, "s", 5, 8)


@sheet("OR", "Form OR-65", "p prepayments already made; " + "; ".join(f"{i}{c} {kind} {w}" for r, kind in ((range(8, 12), "addition"), (range(12, 16), "subtraction"),
       (range(16, 20), "credit")) for i in r for c, w in (("a", "code"), ("b", "amount"))), did_business_in_oregon=False, oregon_income_or_resident_partners=False)
def compute_or_65(l, did_business_in_oregon, oregon_income_or_resident_partners):
    """Line 3 is the $150 partnership minimum tax: question 1 yes, and 2A or 2B yes. Lines 8 to 19 are Schedule I."""
    require_state_package("OR")
    _codes(l, [(f"{i}a", (f"{i}b",)) for i in range(8, 20)], "Form OR-65")
    l["3a"] = SMALL_MINIMUM if did_business_in_oregon and oregon_income_or_resident_partners else ZERO
    l["3b"] = l.pop("p")
    l["3c"], l["3d"] = max(ZERO, l["3a"] - l["3b"]), max(ZERO, l["3b"] - l["3a"])


def _codes(l, pairs, form):
    for code, amounts in pairs:
        if any(l[a] for a in amounts) != bool(l[code]):
            raise refuse('State OR Business', 'see message', f"{form} line {code}: a code and an amount go together.", f"{form} line {code}: a code and an amount go together.")
        if l[code] and not 100 <= l[code] <= 999:
            raise refuse('State OR Business', 'see message', f"{form} line {code}: Oregon codes have three digits.", f"{form} line {code}: Oregon codes have three digits.")


@sheet("OR", "Schedule OR-ASC-CORP", "; ".join(f"{p}{i} {w} code; {p}{i + 1} {w} amount" for p, last, w in
       (("a", 19, "addition"), ("b", 19, "subtraction"), ("c", 5, "standard credit"), ("e", 3, "refundable credit")) for i in range(1, last + 1, 2)) + "; " +
       "; ".join(f"d{i} carryforward credit code; d{i + 1} amount from prior year; d{i + 2} awarded this year; d{i + 3} used this year" for i in range(1, 18, 4)))
def compute_or_asc_corp(l):
    require_state_package("OR")
    form = "Schedule OR-ASC-CORP"
    for prefix, last, result in (("a", 19, "a21"), ("b", 19, "b21"), ("c", 5, "c7"), ("e", 3, "e5")):
        _codes(l, [(f"{prefix}{i}", (f"{prefix}{i + 1}",)) for i in range(1, last + 1, 2)], form)
        l[result] = total(l, *(f"{prefix}{i + 1}" for i in range(1, last + 1, 2)))
    _codes(l, [(f"d{i}", (f"d{i + 1}", f"d{i + 2}")) for i in range(1, 18, 4)], form)
    for i in range(1, 18, 4):
        at_most(form, l, f"d{i + 3}", l[f"d{i + 1}"] + l[f"d{i + 2}"], "the credit available")
    l["d21"] = total(l, *(f"d{i + 3}" for i in range(1, 18, 4)))


@sheet("OR", "Form OR-21", "6 ordinary business income; 7 net rental real estate income; 8 other net rental income; 9 guaranteed payments; 10 interest income; "
       "11 ordinary dividends; 12 royalties; 13 net gain from dispositions of property; 14 net section 1231 gain; 15 other income; "
       "17 nonapportionable income; 21 nonapportionable income allocated to oregon; 24 pte e payments made before april 15 2026; "
       "27 penalty and interest; 28 underpayment interest; 32 applied to next year", signed="6 7 8 13 14 15 17 21",
       apportioned=False, oregon_percent="0")
def compute_or_21(l, apportioned, oregon_percent):
    """Elective pass-through entity tax. Filed on Revenue Online or by e-file only, so Oregon posts no blank to print; lines follow the instructions."""
    require_state_package("OR")
    l["16"] = _add(l, "", 6, 15)
    l["18"] = l["16"] - l["17"]
    l["19"] = _percent(oregon_percent, apportioned, "Form OR-21")
    l["20"] = whole(l["18"] * l["19"] / 100)
    if not apportioned and l["21"] != l["17"]:
        raise refuse('State OR Business', '21', "Form OR-21 line 21 equals line 17 when all business is done in Oregon.", "Form OR-21 line 21 equals line 17 when all business is done in Oregon.")
    l["22"] = l["20"] + l["21"]
    if l["22"] <= 0:
        raise refuse('State OR Business', '22', "Form OR-21 is not filed when line 22 is zero or a loss. Request a refund of the payments on Revenue Online.", "Form OR-21 is not filed when line 22 is zero or a loss. Request a refund of the payments on Revenue Online.")
    l["23"] = whole(brackets(l["22"], ((0, "0", "0.09"), (250000, "22500", "0.099"))))
    l["25"], l["26"] = max(ZERO, l["23"] - l["24"]), max(ZERO, l["24"] - l["23"])
    l["29"] = l["27"] + l["28"]
    balance = l["25"] - l["26"] + l["29"]
    l["30"], l["31"] = max(ZERO, balance), max(ZERO, -balance)
    at_most("Form OR-21", l, "32", l["31"], "the refund on line 31")
    l["33"] = l["31"] - l["32"]
