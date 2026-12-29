"""Pennsylvania 2025 local earned income tax (Act 32, form CLGS-32-1) and the local services tax.

Sources: CLGS-32-1 (04/2024) with its instructions, the current form on dced.pa.gov, pinned in data/pa-2025-sources-sha256.json, and the DCED page
"Local Services Tax" (dced.pa.gov, Act 7 of 2007). The form has a blank tax year box and one column for each spouse; income is never combined.
  Line 9 = line 8 x the local rate. The rate is typed from the DCED tax register (munstats) or the tax collector, and the source must be named.
  Withholding above the home rate because of a higher nonresident rate at work is not credited: wages x (work rate - home rate).
  Another state's tax: credit = tax paid - 3.07% of the income taxed there, never below zero or above the local tax on that income. Reciprocal states give no
  credit (Maryland, New Jersey, Ohio, Virginia, West Virginia, Indiana). Philadelphia wage tax counts in full, but line 12 never exceeds line 9.
Philadelphia: rates and rules from the city's tax pages (phila.gov/services/payments-assistance-taxes/taxes, read December 2026): earnings tax 3.75%/3.44% to
  June 30, 2025 and 3.74%/3.43% after; net profits tax 3.74%/3.43%; school income tax 3.74%; business income and receipts tax 1.410 mills on receipts and
  5.71% on net income with no $100,000 exemption; 1.5% for people approved for Pennsylvania tax forgiveness. The 2025 NPT, SIT, BIRT and Earnings return
  PDFs are now pinned from phila.gov; the official-form SIT and Earnings calculations and print maps are in state_pa_philadelphia. The worksheets here
  (including NPT and BIRT, whose returns have no official-form calculation or map yet) give the tax; the credit of business income tax against net profits
  tax is entered.
Whole dollars; refunds and balances of less than $1 are dropped by the rounding.
Refused: unreviewed input, a rate without its source, rates above 5 percent, credit splits above the overpayment.
Entered, not computed: penalty and interest, collection costs, city tax paid outside Pennsylvania.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RECIPROCAL = ("Indiana", "Maryland", "New Jersey", "Ohio", "Virginia", "West Virginia")
_COLUMN = ("1{c} w2 compensation {w}; 2{c} employee business expenses {w}; 3{c} other earned income {w}; 5{c} net profit {w}; 6{c} net loss {w}; "
           "10{c} local tax withheld {w}; 11{c} estimated payments and prior credit {w}; 12{c} out of state or philadelphia credit {w}; "
           "15{c} credit to next year or spouse {w}; 17{c} penalty {w}; 18{c} interest {w}")


def _rate(p, percent, source):
    try:
        rate = Decimal(str(percent).strip() or "0")
    except ArithmeticError:
        raise refuse('State PA Local', 'n/a', f"{p}: type the local rate as a percent, for example 1.25.", f"{p}: type the local rate as a percent, for example 1.25.") from None
    if not 0 <= rate <= 5:
        raise refuse('State PA Local', 'n/a', f"{p}: the local rate must be from 0 to 5 percent.", f"{p}: the local rate must be from 0 to 5 percent.")
    if rate and not str(source).strip():
        raise refuse('State PA Local', 'n/a', f"{p}: name the source of the rate (the DCED tax register entry or the tax collector).", f"{p}: name the source of the rate (the DCED tax register entry or the tax collector).")
    return rate / 100


@sheet("PA", "CLGS-32-1", _COLUMN.format(c="a", w="taxpayer") + "; " + _COLUMN.format(c="b", w="spouse"), local_rate_percent=REQUIRED, rate_source="")
def compute_clgs_32_1(l, local_rate_percent, rate_source):
    """Resident or nonresident return for one tax collector. Moved during the year: one return for each place, with the prorated amounts."""
    require_state_package("PA")
    p = "CLGS-32-1"
    rate = _rate(p, local_rate_percent, rate_source)
    for c in "ab":
        l["4" + c] = max(ZERO, l["1" + c] - l["2" + c] + l["3" + c])
        l["7" + c] = max(ZERO, l["5" + c] - l["6" + c])
        l["8" + c] = l["4" + c] + l["7" + c]
        l["9" + c] = whole(l["8" + c] * rate)
        l["12" + c] = min(l["12" + c], l["9" + c])
        l["13" + c] = total(l, "10" + c, "11" + c, "12" + c)
        over = max(ZERO, l["13" + c] - l["9" + c])
        if l["15" + c] > over:
            raise refuse('State PA Local', '15', f"{p} line 15 cannot be more than the overpayment of {over}.", f"{p} line 15 cannot be more than the overpayment of {over}.")
        l["14" + c] = over - l["15" + c]
        l["16" + c] = max(ZERO, l["9" + c] - l["13" + c])
        l["19" + c] = total(l, "16" + c, "17" + c, "18" + c)


@sheet("PA", "CLGS-32-1 worksheets", "; ".join(f"{n}a job {n} local wages; {n}b job {n} tax withheld; {n}d job {n} work place nonresident rate percent"
                                               for n in (1, 2, 3))
       + "; n1 income taxed in the other state; n3 tax paid to the other state; p1 income of the year; p2 months at this residence; p3 local tax withheld",
       cents=True, home_rate_percent=REQUIRED, rate_source="", other_state="")
def compute_clgs_32_1_worksheets(l, home_rate_percent, rate_source, other_state):
    """Withholding worksheet (total goes to line 10), nonreciprocal state worksheet (n5 goes to line 12), and one part-year proration by months."""
    require_state_package("PA")
    p = "CLGS-32-1 worksheets"
    rate = _rate(p, home_rate_percent, rate_source)
    allowed = ZERO
    for n in "123":
        if not l[n + "a"]:
            continue
        l[n + "c"] = rate * 100
        l[n + "e"] = max(ZERO, l[n + "d"] - rate * 100)
        l[n + "f"] = (l[n + "a"] * l[n + "e"] / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l[n + "g"] = max(ZERO, l[n + "b"] - l[n + "f"])
        allowed += l[n + "g"]
    l["g4"] = allowed
    if l["n1"]:
        if " ".join(str(other_state).split()).title() in RECIPROCAL:
            raise refuse('State PA Local', 'n/a', f"{p}: {other_state} has a reciprocal agreement with Pennsylvania, so there is no credit. Ask that state for the refund.", f"{p}: {other_state} has a reciprocal agreement with Pennsylvania, so there is no credit. Ask that state for the refund.")
        l["n2"] = whole(l["n1"] * rate)
        l["n4"] = whole(l["n1"] * Decimal("0.0307"))
        l["n5"] = min(l["n2"], max(ZERO, l["n3"] - l["n4"]))
    if l["p2"] > 12:
        raise refuse('State PA Local', 'n/a', f"{p}: months at this residence cannot be more than 12.", f"{p}: months at this residence cannot be more than 12.")
    l["p4"], l["p5"] = whole(l["p1"] * l["p2"] / 12), whole(l["p3"] * l["p2"] / 12)


@sheet("PA", "Local services tax", "1 combined municipal and school lst rate for the year; 2 earned income and net profit inside the municipality; "
       "3 lst already withheld or paid this year", cents=True, exempt_military_or_disabled_veteran=False, grants_low_income_exemption=False)
def compute_local_services_tax(l, exempt_military_or_disabled_veteran, grants_low_income_exemption):
    """The low-income exemption (under $12,000) is required above a $10 rate; at $10 or less, tick the box if the municipality grants it."""
    require_state_package("PA")
    if l["1"] > 52:
        raise refuse('State PA Local', 'n/a', "Local services tax: the combined rate cannot be more than $52 a year.", "Local services tax: the combined rate cannot be more than $52 a year.")
    low = l["2"] < 12000 and (l["1"] > 10 or grants_low_income_exemption)
    l["4"] = ZERO if low or exempt_military_or_disabled_veteran else l["1"]
    l["5"] = max(ZERO, l["4"] - l["3"])
    l["6"] = max(ZERO, l["3"] - l["4"])


def _split(l, owed, paid):
    l["8"], l["9"] = max(ZERO, owed - paid), max(ZERO, paid - owed)


@sheet("PA", "Philadelphia earnings tax worksheet", "1 taxable pay january to june; 2 taxable pay july to december; 5 philadelphia wage tax withheld; "
       "6 quarterly earnings tax payments", cents=True, philadelphia_resident=True, approved_for_state_tax_forgiveness=False)
def compute_philadelphia_earnings(l, philadelphia_resident, approved_for_state_tax_forgiveness):
    """Residents: all pay. Nonresidents: pay for work in Philadelphia. Tax paid to other places gives no credit."""
    require_state_package("PA")
    rates = ("0.0375", "0.0374") if philadelphia_resident else ("0.0344", "0.0343")
    if approved_for_state_tax_forgiveness:
        rates = ("0.015", "0.015")
    for n, rate in zip("12", rates):
        l["3" + "ab"[int(n) - 1]] = (l[n] * Decimal(rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l["4"] = l["3a"] + l["3b"]
    l["7"] = l["5"] + l["6"]
    _split(l, l["4"], l["7"])


@sheet("PA", "Philadelphia net profits tax worksheet", "1 net profit subject to tax; 3 credit for business income tax; 5 estimated and extension payments; "
       "6 credit from 2024", signed="1", philadelphia_resident=True, approved_for_state_tax_forgiveness=False)
def compute_philadelphia_npt(l, philadelphia_resident, approved_for_state_tax_forgiveness):
    """Residents: profit everywhere. Nonresidents: profit from business done in Philadelphia. Corporations do not pay this tax. Line 10 is each 2026 estimate."""
    require_state_package("PA")
    rate = "0.015" if approved_for_state_tax_forgiveness else "0.0374" if philadelphia_resident else "0.0343"
    l["2"] = whole(max(ZERO, l["1"]) * Decimal(rate))
    l["3"] = min(l["3"], l["2"])
    l["4"] = l["2"] - l["3"]
    l["7"] = l["5"] + l["6"]
    _split(l, l["4"], l["7"])
    l["10"] = whole(l["4"] / 4)


@sheet("PA", "Philadelphia school income tax worksheet", "1a dividends; 1b taxable interest; 1c s corporation income; 1d limited partnership income; "
       "1e gains on property held six months or less; 1f rents and royalties not taxed as a business; 1g other unearned income; 2 expenses allowed; "
       "5 payments")
def compute_philadelphia_school_income(l):
    """Residents only. Losses in one kind of income are entered as zero."""
    require_state_package("PA")
    l["3"] = max(ZERO, total(l, *("1" + c for c in "abcdefg")) - l["2"])
    l["4"] = whole(l["3"] * Decimal("0.0374"))
    _split(l, l["4"], l["5"])


@sheet("PA", "Philadelphia BIRT worksheet", "1 philadelphia taxable receipts; 3 net income apportioned to philadelphia; 4 loss carryforward; 7a tax credits; "
       "7b estimated and other payments", signed="3")
def compute_philadelphia_birt(l):
    """Business income and receipts tax. 6 is the income part, which can be credited in part on the net profits tax. 10 is the 2026 estimate (100%)."""
    require_state_package("PA")
    if l["4"] > max(ZERO, l["3"]):
        raise refuse('State PA Local', 'n/a', "Philadelphia BIRT: the loss carryforward cannot be more than the net income.", "Philadelphia BIRT: the loss carryforward cannot be more than the net income.")
    l["2"] = whole(l["1"] * Decimal("0.00141"))
    l["5"] = max(ZERO, l["3"] - l["4"])
    l["6"] = whole(l["5"] * Decimal("0.0571"))
    l["7"] = max(ZERO, l["2"] + l["6"] - l["7a"])
    _split(l, l["7"], l["7b"])
    l["10"] = l["7"]
