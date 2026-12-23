"""Pennsylvania 2025 local earned income tax (Act 32, form CLGS-32-1) and the local services tax.

Sources: CLGS-32-1 (04/2024) with its instructions, the current form on dced.pa.gov, pinned in data/pa-2025-sources-sha256.json, and the DCED page
"Local Services Tax" (dced.pa.gov, Act 7 of 2007). The form has a blank tax year box and one column for each spouse; income is never combined.
  Line 9 = line 8 x the local rate. The rate is typed from the DCED tax register (munstats) or the tax collector, and the source must be named.
  Withholding above the home rate because of a higher nonresident rate at work is not credited: wages x (work rate - home rate).
  Another state's tax: credit = tax paid - 3.07% of the income taxed there, never below zero or above the local tax on that income. Reciprocal states give no
  credit (Maryland, New Jersey, Ohio, Virginia, West Virginia, Indiana). Philadelphia wage tax counts in full, but line 12 never exceeds line 9.
Whole dollars; refunds and balances of less than $1 are dropped by the rounding.
Refused: unreviewed input, a rate without its source, rates above 5 percent, credit splits above the overpayment.
Entered, not computed: penalty and interest, collection costs, city tax paid outside Pennsylvania.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, sheet, total
from taxora.release_scope import require_state_package

RECIPROCAL = ("Indiana", "Maryland", "New Jersey", "Ohio", "Virginia", "West Virginia")
_COLUMN = ("1{c} w2 compensation {w}; 2{c} employee business expenses {w}; 3{c} other earned income {w}; 5{c} net profit {w}; 6{c} net loss {w}; "
           "10{c} local tax withheld {w}; 11{c} estimated payments and prior credit {w}; 12{c} out of state or philadelphia credit {w}; "
           "15{c} credit to next year or spouse {w}; 17{c} penalty {w}; 18{c} interest {w}")


def _rate(p, percent, source):
    try:
        rate = Decimal(str(percent).strip() or "0")
    except ArithmeticError:
        raise ValueError(f"{p}: type the local rate as a percent, for example 1.25.") from None
    if not 0 <= rate <= 5:
        raise ValueError(f"{p}: the local rate must be from 0 to 5 percent.")
    if rate and not str(source).strip():
        raise ValueError(f"{p}: name the source of the rate (the DCED tax register entry or the tax collector).")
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
            raise ValueError(f"{p} line 15 cannot be more than the overpayment of {over}.")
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
            raise ValueError(f"{p}: {other_state} has a reciprocal agreement with Pennsylvania, so there is no credit. Ask that state for the refund.")
        l["n2"] = whole(l["n1"] * rate)
        l["n4"] = whole(l["n1"] * Decimal("0.0307"))
        l["n5"] = min(l["n2"], max(ZERO, l["n3"] - l["n4"]))
    if l["p2"] > 12:
        raise ValueError(f"{p}: months at this residence cannot be more than 12.")
    l["p4"], l["p5"] = whole(l["p1"] * l["p2"] / 12), whole(l["p3"] * l["p2"] / 12)


@sheet("PA", "Local services tax", "1 combined municipal and school lst rate for the year; 2 earned income and net profit inside the municipality; "
       "3 lst already withheld or paid this year", cents=True, exempt_military_or_disabled_veteran=False, grants_low_income_exemption=False)
def compute_local_services_tax(l, exempt_military_or_disabled_veteran, grants_low_income_exemption):
    """The low-income exemption (under $12,000) is required above a $10 rate; at $10 or less, tick the box if the municipality grants it."""
    require_state_package("PA")
    if l["1"] > 52:
        raise ValueError("Local services tax: the combined rate cannot be more than $52 a year.")
    low = l["2"] < 12000 and (l["1"] > 10 or grants_low_income_exemption)
    l["4"] = ZERO if low or exempt_military_or_disabled_veteran else l["1"]
    l["5"] = max(ZERO, l["4"] - l["3"])
    l["6"] = max(ZERO, l["3"] - l["4"])
