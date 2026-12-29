"""Ohio 2025 fiduciary income tax return (Form IT 1041).

Official pinned sources (data/oh-2025-sources-sha256.json; references/state-local/US-OH/2025/):
  it-1041.pdf (Rev. 4/21/25), it1041-instructions.pdf (Rev. 12/25).

Schedule I additions (lines 24-33) and deductions (lines 35-44) are entered for the entity; line 34, line 45 and
line 46 follow. An estate uses line 3 = line 1 plus line 2 and pays tax on line 3. A trust enters Schedule II
line 47 and the Schedule II ratio on line 48 (line 49 = 47 x 48), Schedule III line 50 (line 52 = 50 x line 51,
where line 51 is the Schedule V ratio on line 59) and Schedule IV lines 53 and 54 (line 55 = 53 + 54). Line 7 is
the sum of lines 4 through 6, not below zero, and the tax is on line 7 for a trust (Form IT 1041 instructions,
lines 1-8). The 2025 estate and trust tax table is printed in the instructions (Table 2, p. 11):
  $0 to $26,050: 1.31287% of Ohio taxable income
  $26,051 to $100,000: $342.00 plus 2.75% of the amount over $26,050
  over $100,000: $2,394.32 plus 3.125% of the amount over $100,000
rounded to whole dollars. Schedule V uses property (owned plus annual rent times 8), payroll and sales, weighted
20/20/60 and rebalanced when a factor has nothing everywhere, carried to six decimals (instructions p. 17).
Page 1 lines 8-23 follow the printed order; trust-only schedules are refused for an estate.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")
WEIGHTS = (("property", Decimal("0.2")), ("payroll", Decimal("0.2")), ("sales", Decimal("0.6")))


def _tax_on_income(amount):
    """2025 estates and trusts tax (IT 1041 instructions Table 2), rounded to whole dollars."""
    x = Decimal(amount)
    if x <= 0:
        return ZERO
    if x <= 26050:
        tax = x * Decimal("0.0131287")
    elif x <= 100000:
        tax = Decimal("342.00") + (x - 26050) * Decimal("0.0275")
    else:
        tax = Decimal("2394.32") + (x - 100000) * Decimal("0.03125")
    return whole(tax)


def _apportion(form, l):
    """Schedule V lines 56-59, weighted 20/20/60 with the weights rebalanced when a factor is zero everywhere."""
    for col in "we":
        l["56b" + col] *= 8
        l["56c" + col] = l["56a" + col] + l["56b" + col]
    inside = {"property": l["56cw"], "payroll": l["57w"], "sales": l["58w"]}
    everywhere = {"property": l["56ce"], "payroll": l["57e"], "sales": l["58e"]}
    used = sum(weight for name, weight in WEIGHTS if everywhere[name] > 0)
    if not used:
        raise refuse(form, "59", f"{form}: enter property, payroll or sales everywhere so the Schedule V ratio can be figured.",
                     "Fill Schedule V total everywhere for at least one factor.")
    l["59"] = ZERO
    for name, weight in WEIGHTS:
        prefix = {"property": "56c", "payroll": "57", "sales": "58"}[name]
        part, all_amount = inside[name], everywhere[name]
        if part > all_amount:
            raise refuse(form, "59", f"{form}: {name} within Ohio cannot be more than {name} everywhere.",
                         f"Check Schedule V {name} within Ohio and everywhere.")
        if all_amount:
            l[prefix + "r"] = (part / all_amount).quantize(SIX)
            l[prefix + "g"] = (weight / used).quantize(SIX).normalize()
            l[prefix + "x"] = (l[prefix + "r"] * weight / used).quantize(SIX)
            l["59"] += l[prefix + "x"]


@sheet("OH", "IT 1041",
       "24 federal and non-ohio government interest; 25 pass-through entity taxes paid; 26 taxes paid to another state; "
       "27 esbt income; 28 loss on ohio public obligations; 29 reimbursement of expenses; "
       "30a bonus depreciation add back at two thirds; 30b bonus depreciation add back at five sixths; "
       "30c bonus depreciation add back at six sixths; 31 federal personal exemption estates only; 32 federal conformity additions; "
       "33 expenses claimed on ohio estate return; 35 federal interest and dividends exempt from state tax; "
       "36 municipal and state income tax overpayments; 37 esbt losses; 38 wages not deducted for work opportunity credit; "
       "39 ohio public obligation interest and gains; 40 refunds of prior year itemized deductions; 41 federal conformity deductions; "
       "42 farm income from a farm of at least 10 acres; 43 prior year bonus depreciation deduction; 44 repayment of prior year income; "
       "47 certain capital gains in ohio taxable income; 50 business income less line 47; "
       "56aw property owned within ohio; 56ae property owned everywhere; 56bw rent paid within ohio; 56be rent paid everywhere; "
       "57w payroll within ohio; 57e payroll everywhere; 58w sales within ohio; 58e sales everywhere; "
       "53 resident trust modified nonbusiness income; 54 nonresident trust ohio nonbusiness income; "
       "1 federal taxable income; 9 nonrefundable business credits; 11 interest penalty; 13 estimated payments; "
       "14 ohio income tax withheld; 15 refundable business credits; 16 overpayment previously requested; "
       "19 credit carryforward; 22 late payment interest",
       signed="1 47 50", schedule_ii_ratio="0", trust=False)
def compute_it1041(l, schedule_ii_ratio, trust):
    """Form IT 1041. `trust` is False for an estate (tax on line 3) and True for a trust (tax on line 7)."""
    require_state_package("OH")
    form = "IT 1041"
    try:
        ratio = Decimal(str(schedule_ii_ratio).strip() or "0")
    except Exception:
        raise refuse(form, "48", f"{form} line 48 ratio is not a number.", "Enter the ratio from 0 to 1, for example 0.250000.") from None
    if not ratio.is_finite() or ratio < 0 or ratio > 1:
        raise refuse(form, "48", f"{form} line 48 ratio must be between 0 and 1.", "Enter the ratio from 0 to 1, for example 0.250000.")
    l["48"] = ratio
    l["34"] = total(l, *(str(n) for n in range(24, 30)), "30a", "30b", "30c", "31", "32", "33")
    l["45"] = total(l, *(str(n) for n in range(35, 45)))
    l["46"] = l["34"] - l["45"]
    l["2"] = l["46"]
    l["3"] = l["1"] + l["2"]
    trust_schedules = [l["47"], l["50"], l["53"], l["54"], l["56aw"], l["56ae"], l["56bw"], l["56be"],
                       l["57w"], l["57e"], l["58w"], l["58e"]]
    if trust:
        l["49"] = whole(l["47"] * ratio)
        l["4"] = l["49"]
        _apportion(form, l)
        l["51"] = l["59"]
        l["52"] = whole(l["50"] * l["51"])
        l["5"] = l["52"]
        l["55"] = l["53"] + l["54"]
        l["6"] = l["55"]
        l["7"] = max(ZERO, l["4"] + l["5"] + l["6"])
        l["8"] = _tax_on_income(l["7"])
    else:
        if ratio or any(trust_schedules):
            raise refuse(form, "48", f"{form}: Schedules II to V are for a trust. An estate uses line 3; clear the trust schedules.",
                         "Set trust to estate and clear lines 47-59, or change the filer to a trust.")
        l["8"] = _tax_on_income(l["3"])
    l["10"] = max(ZERO, l["8"] - l["9"])
    l["12"] = l["10"] + l["11"]
    if l["16"] > l["13"] + l["14"] + l["15"]:
        raise refuse(form, "16", f"{form} line 16 cannot be more than lines 13, 14 and 15 added.",
                     "Enter an amount already requested on an original or amended return no larger than lines 13 through 15.")
    l["17"] = l["13"] + l["14"] + l["15"] - l["16"]
    l["18"] = max(ZERO, l["17"] - l["12"])
    at_most(form, l, "19", l["18"], "the overpayment on line 18")
    l["20"] = l["18"] - l["19"]
    l["21"] = max(ZERO, l["12"] - l["17"])
    l["23"] = l["21"] + l["22"]
