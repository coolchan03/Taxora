"""Missouri city earnings taxes for 2025: St. Louis E-1, E-1R and E-234 (official) and Kansas City RD-109 (UNVERIFIED).

St. Louis: forms E-1 (Nov 2021), E-1R (Rev 06/24), E-234 (Rev 11/21) and the E-234 instructions (Rev 11/23), pinned in data/mo-2025-sources-sha256.json.
  The city keeps one form with a blank year box; the files were posted for the 2026 season and carry no year of their own. Tax is 1%.
  Non-residency deduction = wages x days outside the city / work days (standard 260). Refunds under $1.00 are not paid.
  Payroll expense credit = the smaller of 20% of the P-10 tax paid and 25% of the earnings tax.
Kansas City: kcmo.gov refuses downloads, so RD-109 was not read. The line plan (2 total wages, 3 wages earned living and working outside, 4 taxable, 1% tax,
  6 extension payment, 7 city tax withheld) is a secondary source: search excerpts of the city's RD-109NR worksheet and form descriptions. Check it before use.
Refused: unreviewed input, more days outside than work days, a St. Louis resident business that allocates, credits above the tax.
Entered, not computed: penalty and interest, the credit from Form E-1CR, the partners' total of Section B-1.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_WAGES = "1a wages of w2 a; 1b wages of w2 b; 1c wages of w2 c; 1d wages of w2 d; 6 earnings tax withheld box 19; " \
         "d1 total work days; d2 whole days outside the city"


def _c(amount):
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _st_louis_wages(l, p):
    """Lines 2 to 5 with the non-residency formula. A blank work-day box means 260."""
    l["2"] = l["d4"] = total(l, "1a", "1b", "1c", "1d")
    l["d1"] = l["d1"] or Decimal(260)
    if l["d2"] > l["d1"]:
        raise refuse('State MO Local', 'n/a', f"{p}: the days outside the city cannot be more than the {l['d1']} work days.", f"{p}: the days outside the city cannot be more than the {l['d1']} work days.")
    l["d3"] = _c(l["d2"] * 100 / l["d1"])
    l["3"] = l["d5"] = _c(l["2"] * l["d2"] / l["d1"])
    l["4"] = l["2"] - l["3"]
    l["5"] = _c(l["4"] * Decimal("0.01"))


@sheet("MO", "St. Louis E-1", _WAGES + "; 7 credit from form e1cr; 10 penalty; 11 interest", cents=True)
def compute_st_louis_e1(l):
    """One return for each person; joint returns are not allowed. Full-year residents leave the day boxes blank."""
    require_state_package("MO")
    p = "St. Louis E-1"
    _st_louis_wages(l, p)
    if l["7"] > l["5"]:
        raise refuse('State MO Local', '7', f"{p} line 7: the credit for income tax paid to other states cannot be more than the earnings tax on line 5.", f"{p} line 7: the credit for income tax paid to other states cannot be more than the earnings tax on line 5.")
    difference = l["5"] - l["6"] - l["7"]
    l["8"] = l["9"] = max(ZERO, difference)
    l["12"] = l["9"] + l["10"] + l["11"]
    l["13"] = -difference if difference <= -1 else ZERO


@sheet("MO", "St. Louis E-1R", _WAGES, cents=True)
def compute_st_louis_e1r(l):
    """Nonresident refund request for days worked outside the city. The employer must sign the day count."""
    require_state_package("MO")
    p = "St. Louis E-1R"
    _st_louis_wages(l, p)
    if l["6"] < l["5"]:
        raise refuse('State MO Local', '5', f"{p}: tax is owed (line 5 is more than line 6). Use Form E-1.", f"{p}: tax is owed (line 5 is more than line 6). Use Form E-1.")
    refund = l["6"] - l["5"]
    l["7"] = refund if refund >= 1 else ZERO


@sheet("MO", "St. Louis E-234", "1 gross receipts less returns; 2 cost of goods sold; 4 other income or loss; "
       "a1 car and truck; a2 commissions; a3 depreciation; a4 dues and publications; a5 insurance; a6 legal and professional; a7 office expense; a8 rent; "
       "a9 repairs; a10 taxes except income taxes; a11 utilities and telephone; a12 wages and salaries; a13 other deductions; "
       "b1a property everywhere; b1b property in st louis; b2a receipts everywhere; b2b receipts in st louis; b3a wages everywhere; b3b wages in st louis; "
       "b4 partners taxable income total section b1; c2 payroll expense tax paid form p10; 13 extension payment and prepayments; 15 penalty; 16 interest",
       signed="4", st_louis_resident_business=False, allocates_income=False)
def compute_st_louis_e234(l, st_louis_resident_business, allocates_income):
    """Self-employed people, partnerships and corporations. A resident business (or one whose only place is in the city) pays on all profit."""
    require_state_package("MO")
    p = "St. Louis E-234"
    l["3"] = l["1"] - l["2"]
    l["5"] = l["3"] + l["4"]
    l["6"] = total(l, *(f"a{n}" for n in range(1, 14)))
    l["7"] = l["5"] - l["6"]
    profit = l["7"]
    if allocates_income:
        if st_louis_resident_business:
            raise refuse('State MO Local', 'n/a', f"{p}: a St. Louis resident business cannot allocate its profit.", f"{p}: a St. Louis resident business cannot allocate its profit.")
        shares = []
        for n, name in ((1, "property"), (2, "receipts"), (3, "wages")):
            everywhere, within = l[f"b{n}a"], l[f"b{n}b"]
            if within > everywhere:
                raise refuse('State MO Local', 'n/a', f"{p}: {name} in St. Louis cannot be more than {name} everywhere.", f"{p}: {name} in St. Louis cannot be more than {name} everywhere.")
            if everywhere:
                shares.append(within / everywhere)
                l[f"b{n}c"] = _c(shares[-1] * 100)
        if not shares:
            raise refuse('State MO Local', 'n/a', f"{p}: enter property, receipts or wages everywhere to find the allocation percent.", f"{p}: enter property, receipts or wages everywhere to find the allocation percent.")
        l["8a"] = _c(sum(shares) * 100 / len(shares))
        l["8b"] = profit = whole(l["7"] * l["8a"] / 100)
    l["9"] = max(ZERO, l["b4"] or profit)
    tax = l["9"] * Decimal("0.01")
    l["10"] = whole(tax) if tax >= 1 else ZERO
    l["c3"], l["c4"] = whole(l["c2"] * Decimal("0.20")), whole(l["10"] * Decimal("0.25"))
    l["c5"] = l["11"] = min(l["c3"], l["c4"])
    l["12"] = l["10"] - l["11"]
    l["14"] = l["12"] - l["13"]
    owed = l["14"] + l["15"] + l["16"]
    l["17"], l["18"] = max(ZERO, owed), max(ZERO, -owed)


@sheet("MO", "Kansas City RD-109", "2 total wages of the year; 3 wages earned living and working outside kansas city; 6 payment with extension; "
       "7 kansas city tax withheld; e penalty and interest", cents=True)
def compute_kansas_city_rd109(l):
    """UNVERIFIED line plan. The result is the 1% tax, less withholding and the extension payment; `9` is the balance and `10` the overpayment."""
    require_state_package("MO")
    p = "Kansas City RD-109"
    if l["3"] > l["2"]:
        raise refuse('State MO Local', '3', f"{p} line 3 cannot be more than the wages on line 2.", f"{p} line 3 cannot be more than the wages on line 2.")
    l["4"] = l["2"] - l["3"]
    l["5"] = _c(l["4"] * Decimal("0.01"))
    difference = l["5"] - l["6"] - l["7"] + l["e"]
    l["9"], l["10"] = max(ZERO, difference), max(ZERO, -difference)
