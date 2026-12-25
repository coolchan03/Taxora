"""Kentucky local occupational license fee return, Form OL-D (the Secretary of State's standard form, KRS 67.767), for one tax district at a time.

Source: Form OL-D (rev. 02/11/2016, the current standard form on web.sos.ky.gov) and its instructions, pinned in data/ky-2025-sources-sha256.json. The form has
a blank year and two district columns; this screen fills the first column, one copy for each city or county. Whole dollars.
  Schedule N (net profit) or Schedule G (gross receipts), apportionment by sales and payroll, the district's rate, minimum and maximum fee, and Schedule W for
  wages from which no occupational tax was withheld. The rate, minimum and maximum come from the district's instructions
  (app.sos.ky.gov/occupationaltax) and the source must be named.
Cities with their own form (Louisville OL-3) can use this form for the figures only; louisvilleky.gov refuses downloads, so OL-3 is not built.
Refused: unreviewed input, both schedules at once, a rate without its source, shares above 100 percent, Schedule W for a business entity.
Entered, not computed: penalty, interest, additional local fees, nonrefundable district credits.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ENTITIES = ("Individual resident", "Individual non-resident", "Corporation", "Partnership", "S corporation", "Other")
ENTRY_CHOICES = {"entity": ENTITIES}
_N = ("n1 other compensation from 1099; n2 schedule c profit; n3 capital gain on business property; n4 schedule e rental income; n5 schedule f farm profit; "
      "n6 form 4797 ordinary gain; n7 partnership ordinary income; n8 corporation taxable income; n9 state and local income taxes deducted; "
      "n10 schedule k additions; n11 net operating loss deducted; n13 schedule k subtractions; n15 other adjustments")
_G = ("g1 other compensation from 1099; g2 schedule c receipts; g3 capital gain on business property; g4 rental receipts; g5 farm receipts; "
      "g6 partnership receipts; g7 corporation receipts; g8 corporation gross rents; g9 form 8825 rental receipts; g11 alcoholic beverage sales; "
      "g12 sales and excise tax included; g13 returns and allowances")


def _percent(top, bottom, name):
    if top > bottom:
        raise refuse('State KY Local', 'n/a', f"Form OL-D: {name} in the district cannot be more than {name} everywhere.", f"Form OL-D: {name} in the district cannot be more than {name} everywhere.")
    return (top * 100 / bottom).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP) if bottom else ZERO


@sheet("KY", "Form OL-D", _N + "; " + _G + "; a1 alcoholic beverage sales in kentucky; a2 total sales; "
       "s1a receipts in the district; s1b receipts everywhere; s2a payroll in the district; s2b payroll everywhere; "
       "5 minimum fee of the district; 6 maximum fee of the district; 8 nonrefundable credits; 12 estimated payments and prior credit; 14 penalty; 15 interest; "
       "16 additional local fees; 18a credit to next year; w1 wages without occupational tax withheld; w2 employee business expenses; "
       "w3a days worked in the district; w3b days worked everywhere",
       signed="n2 n3 n4 n5 n6 n7 n8 n15 g3", entity=REQUIRED, fee_rate_percent=REQUIRED, rate_source="", all_business_in_district=True)
def compute_ol_d(l, entity, fee_rate_percent, rate_source, all_business_in_district):
    """One copy for each city or county. Fill Schedule N or Schedule G, whichever the district uses."""
    require_state_package("KY")
    p = "Form OL-D"
    if entity not in ENTITIES:
        raise refuse('State KY Local', 'n/a', f"{p}: choose the entity: {', '.join(ENTITIES)}.", f"{p}: choose the entity: {', '.join(ENTITIES)}.")
    try:
        rate = Decimal(str(fee_rate_percent).strip())
    except ArithmeticError:
        raise refuse('State KY Local', 'n/a', f"{p}: type the district rate as a percent, for example 2.0.", f"{p}: type the district rate as a percent, for example 2.0.") from None
    if not 0 < rate <= 5 or not str(rate_source).strip():
        raise refuse('State KY Local', 'n/a', f"{p}: enter the district rate (above 0, at most 5 percent) and name its source.", f"{p}: enter the district rate (above 0, at most 5 percent) and name its source.")
    net = any(l[f"n{n}"] for n in range(1, 16) if f"n{n}" in l)
    gross = any(l[f"g{n}"] for n in range(1, 14) if f"g{n}" in l)
    if net and gross:
        raise refuse('State KY Local', 'n/a', f"{p}: complete Schedule N or Schedule G, not both.", f"{p}: complete Schedule N or Schedule G, not both.")
    if entity in ENTITIES[2:] and l["w1"]:
        raise refuse('State KY Local', 'n/a', f"{p}: Schedule W is only for individuals.", f"{p}: Schedule W is only for individuals.")
    l["n12"] = total(l, *(f"n{n}" for n in range(1, 12)))
    l["a3"] = _percent(l["a1"], l["a2"], "alcoholic beverage sales")
    l["a4"] = l["n12"] - l["n13"] - l["n15"]
    l["a5"] = l["n14"] = whole(max(ZERO, l["a4"]) * l["a3"] / 100)
    l["n16"] = l["n13"] + l["n14"] + l["n15"]
    l["n17"] = l["n12"] - l["n16"]
    l["g10"] = total(l, *(f"g{n}" for n in range(1, 10)))
    l["g14"] = l["g11"] + l["g12"] + l["g13"]
    l["g15"] = l["g10"] - l["g14"]
    l["1"] = l["g15"] if gross else l["n17"]
    if all_business_in_district:
        l["2"] = Decimal("100.00000")
    else:
        l["s1c"], l["s2c"] = _percent(l["s1a"], l["s1b"], "receipts"), _percent(l["s2a"], l["s2b"], "payroll")
        factors = [l[c] for c, everywhere in (("s1c", "s1b"), ("s2c", "s2b")) if l[everywhere]]
        if not factors:
            raise refuse('State KY Local', 'n/a', f"{p}: enter receipts or payroll everywhere to find the apportionment percentage.", f"{p}: enter receipts or payroll everywhere to find the apportionment percentage.")
        l["s3"] = sum(factors)
        l["s4"] = l["2"] = (l["s3"] / len(factors)).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
    l["3"] = max(ZERO, whole(l["1"] * l["2"] / 100))
    l["4a"], l["4"] = rate, whole(l["3"] * rate / 100)
    l["7"] = max(l["4"], l["5"])
    if l["6"]:
        if l["6"] < l["5"]:
            raise refuse('State KY Local', 'n/a', f"{p}: the maximum fee cannot be less than the minimum fee.", f"{p}: the maximum fee cannot be less than the minimum fee.")
        l["7"] = min(l["7"], l["6"])
    l["9"] = max(ZERO, l["7"] - l["8"])
    if l["w1"]:
        l["w3"] = max(ZERO, l["w1"] - l["w2"])
        l["w4"] = _percent(l["w3a"], l["w3b"], "days worked") if l["w3b"] else Decimal("100.00000")
        l["w5"] = whole(l["w3"] * l["w4"] / 100)
        l["w6"] = l["10"] = whole(l["w5"] * rate / 100)
    l.setdefault("10", ZERO)
    l["11"] = l["9"] + l["10"]
    l["13"] = l["11"] - l["12"]
    l["17"] = total(l, "13", "14", "15", "16")
    over = max(ZERO, -l["17"])
    if l["18a"] > over:
        raise refuse('State KY Local', 'n/a', f"{p}: the credit to next year cannot be more than the overpayment of {over}.", f"{p}: the credit to next year cannot be more than the overpayment of {over}.")
    l["18b"] = over - l["18a"]
