"""West Virginia business returns, 2025: Forms CIT-120 and PTE-100 with their allocation (APT) and credit (TC) schedules.

Official forms and instructions, hash-pinned in data/wv-2025-sources-sha256.json. Corporation net income tax is 6.5 percent; nonresident owners are
withheld on at 4.82 percent. Combined reports (Schedules UB and UB-CR) and the separate credit schedules are not built; their amounts are entered.
Schedules C, D, NOL and SP are lists written on the form by hand.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")


def _add(l, prefix, first, last, column=""):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


def _factor(value, multistate, form):
    factor = Decimal(str(value)).quantize(SIX, rounding="ROUND_HALF_UP")
    if not 0 <= factor <= 1:
        raise refuse('State WV Business', 'n/a', f"{form}: the West Virginia factor is a decimal between 0 and 1, such as 0.250000.", f"{form}: the West Virginia factor is a decimal between 0 and 1, such as 0.250000.")
    if not multistate and factor != 1:
        raise refuse('State WV Business', 'n/a', f"{form}: the factor from the APT schedule applies only to multistate activity.", f"{form}: the factor from the APT schedule applies only to multistate activity.")
    return factor


_OBLIGATIONS = ("g1 average federal obligations; g2 average west virginia obligations; g3 average residential mortgages; g4 average mobile home loans; "
                "g6 total assets")


def _allowance(l, form):
    """Schedule B-1 from line g8 on."""
    l["g5"] = _add(l, "g", 1, 4)
    at_most(form + " Schedule B-1", l, "g5", l["g6"] if l["g5"] else ZERO, "total assets")
    l["g7"] = ratio(l["g5"], l["g6"], 6)
    l["g9"] = whole(abs(l["g7"] * l["g8"]))


@sheet("WV", "Form CIT-120", "1 federal taxable income; b1 state and municipal interest; b2 taxable us interest; b3 income taxes deducted; "
       "b4 pollution facility depreciation wholly wv only; b5 unrelated business income; b6 federal net operating loss deduction; "
       "b7 neighborhood investment contributions; b8 foreign source net operating loss; b9 foreign taxes deducted; b10 reit and intangible add back; "
       "b11 other increasing; b13 refunds of income taxes; b14 state bond interest expense; b15 exempt us interest; b16 federal jobs credit wages; "
       "b17 section 78 gross up; b18 subpart f income; b19 foreign source income; b20 pollution facility cost wholly wv only; b21 medical savings accounts; "
       "b22 other decreasing; " + _OBLIGATIONS + "; n net of cit 120apt schedule a2 lines 10 to 12; "
       "o nonbusiness income everywhere; w nonbusiness income west virginia; l net operating loss carryforward; r reit inclusion; k tax credits; "
       "10 underpayment penalty; 11 overpayment previously refunded; 13 prior year credit; 14 estimated and extension payments; 15 paid with original return; "
       "16 withholding; 17 build wv credit; 18a motor vehicle property tax credit; 18b small business property tax credit; 21 interest; 22 additions to tax; "
       "25 credited to next year", signed="1 n o w", multistate=False, wv_factor="1", losses_from_before_2018="0")
def compute_cit_120(l, multistate, wv_factor, losses_from_before_2018):
    """b is Schedule B, g Schedule B-1, s Schedule 1 (West Virginia only) and t Schedule 2 (multistate)."""
    require_state_package("WV")
    form = "Form CIT-120"
    income, everywhere, inside, loss, reit, credits, net = (l.pop(k) for k in ("1", "o", "w", "l", "r", "k", "n"))
    factor = _factor(wv_factor, multistate, form)
    if multistate and (l["b4"] or l["b20"]):
        raise refuse('State WV Business', '4', "Form CIT-120 Schedule B lines 4 and 20 are for wholly West Virginia corporations; use Form CIT-120APT Schedule A2.", "Form CIT-120 Schedule B lines 4 and 20 are for wholly West Virginia corporations; use Form CIT-120APT Schedule A2.")
    if not multistate and (everywhere or inside or net):
        raise refuse('State WV Business', 'n/a', "Form CIT-120: nonbusiness income is allocated only with multistate activity.", "Form CIT-120: nonbusiness income is allocated only with multistate activity.")
    l["b12"] = _add(l, "b", 1, 11)
    l["g8"] = income + l["b12"] - _add(l, "b", 13, 22) + net
    _allowance(l, form)
    l["b23"] = l["g9"]
    l["b24"] = _add(l, "b", 13, 23)
    adjusted = income + l["b12"] - l["b24"]
    if multistate:
        p, after = "t", (11, 12, 13, 14, 16, 17, 18)
        l["t5"], l["t6"], l["t7"] = everywhere, adjusted - everywhere, factor
        l["t8"], l["t9"] = whole(l["t6"] * factor), inside
        base = l["t10"] = l["t8"] + inside
    else:
        p, after, base = "s", (5, 6, 7, 8, 10, 11, 12), adjusted
    l[p + "1"], l[p + "2"], l[p + "3"], l[p + "4"] = income, l["b12"], l["b24"], adjusted
    nol, subtotal, inclusion, taxable, tax, used, result = (f"{p}{i}" for i in after)
    old = min(Decimal(str(losses_from_before_2018 or "0")), max(ZERO, base))
    l[nol] = loss
    at_most(form, l, nol, whole(old + (max(ZERO, base) - old) * Decimal("0.8")), "80 percent of taxable income, plus losses from before 2018")
    l[subtotal], l[inclusion] = base - loss, reit
    l[taxable] = max(ZERO, l[subtotal]) + reit
    l[tax] = whole(l[taxable] * Decimal("0.065"))
    l[used] = credits
    at_most(form, l, used, l[tax], "the tax")
    l["9"] = l[result] = l[tax] - credits
    l["12"] = l["9"] + l["10"] + l["11"]
    l["18c"] = l["18a"] + l["18b"]
    l["19"] = _add(l, "", 13, 17) + l["18c"]
    _settle(l, form, "12", "19", 20)


def _settle(l, form, tax, paid, first):
    """Tax due, interest, additions, total due, overpayment, credited, refunded."""
    due, interest, additions, owed, over, credit, refund = (str(first + i) for i in range(7))
    l[due], l[over] = max(ZERO, l[tax] - l[paid]), max(ZERO, l[paid] - l[tax])
    l[owed] = l[due] + l[interest] + l[additions]
    at_most(form, l, credit, l[over], f"the overpayment on line {over}")
    l[refund] = l[over] - l[credit]


_NONBUSINESS = ("rents", "royalties", "capital gains", "interest", "dividends", "patent and copyright royalties", "natural resource sales")
_APT = ("; ".join(f"{s}{r}{c} {w} {k} {where}" for s, where in (("e", "everywhere"), ("v", "west virginia")) for r, w in enumerate(_NONBUSINESS, 1)
                  for c, k in (("a", "gross"), ("b", "expenses"))) +
        "; e8 nonunitary k 1 income everywhere; v8 nonunitary k 1 income west virginia; f1a sales west virginia; f1b sales everywhere; "
        "f2a motor carrier miles west virginia; f2b motor carrier miles everywhere; f3a financial receipts west virginia; f3b financial receipts everywhere")


def _allocate(l, form):
    for s in "ev":
        for r in range(1, 8):
            l[f"{s}{r}c"] = l[f"{s}{r}a"] - l[f"{s}{r}b"]
        l[s + "8c"] = l.pop(s + "8")
        l[s + "9c"] = _add(l, s, 1, 8, "c")
    used = [r for r in (1, 2, 3) if l[f"f{r}b"]]
    if len(used) != 1:
        raise refuse('State WV Business', 'n/a', f"{form} Schedule B: use one part, with an everywhere amount: sales, motor carrier miles or financial receipts.", f"{form} Schedule B: use one part, with an everywhere amount: sales, motor carrier miles or financial receipts.")
    for r in (1, 2, 3):
        at_most(form, l, f"f{r}a", l[f"f{r}b"], "the everywhere amount")
    l[f"f{used[0]}c"] = ratio(l[f"f{used[0]}a"], l[f"f{used[0]}b"], 6)


@sheet("WV", "Form CIT-120APT", _APT + "; v10 pollution facility cost; v11 pollution facility depreciation this year; "
       "v12 depreciation on facilities expensed before", signed="e3a v3a e8 v8")
def compute_cit_120apt(l):
    """e is Schedule A1, v Schedule A2 and f Schedule B. e9c, v13 and the factor f1c, f2c or f3c go to Form CIT-120 Schedule 2."""
    require_state_package("WV")
    _allocate(l, "Form CIT-120APT")
    l["v13"] = l["v9c"] - l["v10"] + l["v11"] + l["v12"]


@sheet("WV", "Form PTE-100APT", _APT, signed="e3a v3a e8 v8")
def compute_pte_100apt(l):
    """The same schedule for Form PTE-100 Schedule A lines 8, 10 and 12."""
    require_state_package("WV")
    _allocate(l, "Form PTE-100APT")


_CREDITS = {
    "CIT": ("economic opportunity", "high technology manufacturing", "manufacturing investment", "historic buildings", "residential buildings",
            "neighborhood investment", "agricultural equipment", "utilities rate reduction", "military incentive", "apprentice training",
            "manufacturing property tax", "mine safety", "farm to food bank", "post coal mine site", "downstream natural gas", "natural gas liquids",
            "vehicle to charity", "small arms", "jumpstart savings", "child care property", "child care operating", "industrial advancement",
            "film industry", "build wv"),
    "PTE": ("economic opportunity", "high technology manufacturing", "agricultural equipment", "neighborhood investment", "apprentice training",
            "historic buildings", "residential buildings", "military incentive", "farm to food bank", "post coal mine site", "downstream natural gas",
            "natural gas liquids", "vehicle to charity", "small arms", "jumpstart savings", "child care property", "child care operating",
            "industrial advancement", "film industry", "build wv")}


def _credit_lines(kind):
    return "; ".join(f"{i}{c} {w} {t}" for i, w in enumerate(_CREDITS[kind], 1) for c, t in (("a", "calculated"), ("b", "used")))


def _credit_total(l, last, form):
    for i in range(1, last):
        at_most(form, l, f"{i}b", l[f"{i}a"], "the credit calculated")
    for c in "ab":
        l[f"{last}{c}"] = _add(l, "", 1, last - 1, c)


@sheet("WV", "Form CIT-120TC", _credit_lines("CIT"))
def compute_cit_120tc(l):
    require_state_package("WV")
    _credit_total(l, 25, "Form CIT-120TC")


@sheet("WV", "Form PTE-100TC", _credit_lines("PTE"))
def compute_pte_100tc(l):
    require_state_package("WV")
    _credit_total(l, 21, "Form PTE-100TC")


@sheet("WV", "Form PTE-100", "a1 federal income; a2 other schedule k income; a3 schedule k deductions; a8 nonbusiness income everywhere; "
       "a12 nonbusiness income west virginia; b1 taxable federal interest; b2 other state bond interest; b3 interest to buy exempt bonds; "
       "b4 lump sum income; b5 other increasing; b7 exempt us and wv interest; b8 state tax refunds; b9 other decreasing; " + _OBLIGATIONS +
       "; 7a composite nonresidents income; 8a other nonresidents income; 9 nrw 4 and exempt owners income; 12 prior year credit; "
       "13 estimated and extension payments; 14 paid with original return; 15 withholding; 16a motor vehicle property tax credit; "
       "16b small business property tax credit; 18 overpayment previously refunded; 21 interest; 22 additions to tax; 25 credited to next year",
       signed="a1 a2 a8 a12 7a 8a 9", multistate=False, wv_factor="1")
def compute_pte_100(l, multistate, wv_factor):
    """a is Schedule A, b Schedule B, g Schedule B-1. Line 6 is the residents' share: the income left after lines 7a, 8a and 9."""
    require_state_package("WV")
    form = "Form PTE-100"
    factor = _factor(wv_factor, multistate, form)
    l["a4"] = l["a1"] + l["a2"] - l["a3"]
    l["b6"] = _add(l, "b", 1, 5)
    l["g8"] = l["a4"] + l["b6"] - _add(l, "b", 7, 9)
    _allowance(l, form)
    l["b10"] = l["g9"]
    l["b11"] = _add(l, "b", 7, 10)
    l["a5"], l["a6"] = l["b6"], l["b11"]
    l["a7"] = l["a4"] + l["a5"] - l["a6"]
    if multistate:
        l["a9"] = l["a7"] - l["a8"]
        l["a10"] = factor
        l["a11"] = whole(l["a9"] * factor)
        l["a13"] = l["a11"] + l["a12"]
    else:
        if l["a8"] or l["a12"]:
            raise refuse('State WV Business', 'n/a', "Form PTE-100: nonbusiness income is allocated only with multistate activity.", "Form PTE-100: nonbusiness income is allocated only with multistate activity.")
        l["a13"] = l["a7"]
    l["10"] = l["a13"]
    l["6"] = l["10"] - l["7a"] - l["8a"] - l["9"]
    if l["6"] * l["10"] < 0:
        raise refuse('State WV Business', '7', "Form PTE-100 lines 7 to 9 are more than the West Virginia income on Schedule A line 13.", "Form PTE-100 lines 7 to 9 are more than the West Virginia income on Schedule A line 13.")
    l["7b"], l["8b"] = (whole(max(ZERO, l[k]) * Decimal("0.0482")) for k in ("7a", "8a"))
    l["11"] = l["7b"] + l["8b"]
    l["16c"] = l["16a"] + l["16b"]
    l["17"] = _add(l, "", 12, 15) + l["16c"]
    at_most(form, l, "18", l["17"], "the payments on line 17")
    l["19"] = l["17"] - l["18"]
    _settle(l, form, "11", "19", 20)
