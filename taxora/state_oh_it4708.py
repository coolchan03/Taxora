"""Ohio 2025 composite return (Form IT 4708) and investor schedule (Form IT K-1).

Official pinned sources (data/oh-2025-sources-sha256.json; references/state-local/US-OH/2025/):
  it4708-fi.pdf (Rev. 08/14/25), it4708-instructions.pdf (Rev. 11/25), it-k1.pdf (Rev. 09/30/25).

IT 4708: Schedule I lines 24-38 and Schedule II lines 39-44 are entered; lines 1-3 follow. Lines 4 and 8 are
entered (the instructions ask for a narrative and schedule for nonbusiness income). Schedule III uses property
(owned plus annual rent times 8), payroll and sales, weighted 20/20/60; when a factor has nothing everywhere the
other weights are raised in proportion (the instructions' example: no payroll gives 25% property and 75% sales).
Ratios and weighted ratios are carried to six decimals. Line 7 is line 5 times line 6 in whole dollars. The 2025
rate on line 9 is 3.125% (IT 4708 instructions, Highlights for 2025 and Line 10), rounded to a whole dollar.
Page 2 lines 10-23 follow the printed order; a credit carryforward above the overpayment and an overpayment
previously requested above payments plus refundable credits are refused. A financial institution uses a
different Schedule III and is refused.

IT K-1: the investor's total amounts on lines 1a, 1b, 2a and 2b are entered. The Ohio column is the total times
the apportionment ratio (line 2a may also add a non-apportioned amount allocated to Ohio), line 2c is line 1a
minus line 1b in each column, and line 2d adds lines 2a through 2c in each column, as the IT K-1 instructions
direct. Part V credits are entered amounts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")
RATE = Decimal("0.03125")
WEIGHTS = (("property", Decimal("0.2")), ("payroll", Decimal("0.2")), ("sales", Decimal("0.6")))


def _apportion(form, l):
    """Schedule III lines 45-48: property, payroll and sales ratios weighted 20/20/60 (IT 4708 instructions p. 13-17)."""
    for col in "we":
        l["45b" + col] *= 8
        l["45c" + col] = l["45a" + col] + l["45b" + col]
    inside = {"property": l["45cw"], "payroll": l["46w"], "sales": l["47w"]}
    everywhere = {"property": l["45ce"], "payroll": l["46e"], "sales": l["47e"]}
    used = sum(weight for name, weight in WEIGHTS if everywhere[name] > 0)
    if not used:
        raise refuse(form, "48", f"{form}: enter property, payroll or sales everywhere so the Ohio apportionment ratio can be figured.",
                     "Fill Schedule III total everywhere for at least one factor.")
    l["48"] = ZERO
    for name, weight in WEIGHTS:
        prefix = {"property": "45c", "payroll": "46", "sales": "47"}[name]
        part, all_amount = inside[name], everywhere[name]
        if part > all_amount:
            raise refuse(form, "48", f"{form}: {name} within Ohio cannot be more than {name} everywhere.",
                         f"Check Schedule III {name} within Ohio and everywhere.")
        if all_amount:
            l[prefix + "r"] = (part / all_amount).quantize(SIX)
            l[prefix + "g"] = (weight / used).quantize(SIX).normalize()
            l[prefix + "x"] = (l[prefix + "r"] * weight / used).quantize(SIX)
            l["48"] += l[prefix + "x"]


@sheet("OH", "IT 4708",
       "24 ordinary business income; 25 related member adjustments; 26 guaranteed payments to 20 percent owners; "
       "27 compensation to 20 percent owners; 28 rental income; 29 interest income; 30 dividends; 31 royalties; "
       "32 net short term capital gain; 33 net long term capital gain; 34 section 1231 gain; "
       "35a bonus depreciation add back at two thirds; 35b bonus depreciation add back at five sixths; "
       "35c bonus depreciation add back at six sixths; 36 other income or deduction; 37 federal conformity additions; "
       "39 section 179 not deducted; 40 prior year add back deduction; 41 exempt federal interest and dividends; "
       "42 federal conformity deductions; 43 exempt ohio bond gains; 4 net allocable nonbusiness income; "
       "8 nonbusiness income allocated to ohio; "
       "45aw property owned within ohio; 45ae property owned everywhere; 45bw rent paid within ohio; 45be rent paid everywhere; "
       "46w payroll within ohio; 46e payroll everywhere; 47w sales within ohio; 47e sales everywhere; "
       "11 nonrefundable business credits; 13 interest penalty; 14 estimated payments and prior overpayments; "
       "15 refundable business credits; 16 overpayment previously requested; 19 credit carryforward; 22 late payment interest",
       signed="24 25 28 32 33 34 36 37 4 8", financial_institution=False)
def compute_it4708(l, financial_institution):
    """Form IT 4708 composite return. `l` holds whole-dollar lines; Schedule I lines 24-37, Schedule II 39-43,
    line 4, line 8, Schedule III factors and the page 2 payment lines are entered."""
    require_state_package("OH")
    form = "IT 4708"
    if financial_institution:
        raise refuse(form, "Schedule III", f"{form}: a financial institution uses a different apportionment worksheet, which is not supported.",
                     "Complete the financial institution Schedule III on the printed form by hand.")
    l["38"] = l["1"] = total(l, *(str(n) for n in range(24, 35)), "35a", "35b", "35c", "36", "37")
    l["44"] = l["2"] = total(l, *(str(n) for n in range(39, 44)))
    l["3"] = l["1"] - l["2"]
    l["5"] = l["3"] - l["4"]
    _apportion(form, l)
    l["6"] = l["48"]
    l["7"] = whole(l["5"] * l["6"])
    l["9"] = max(ZERO, l["7"] + l["8"])
    l["10"] = whole(l["9"] * RATE)
    l["12"] = max(ZERO, l["10"] - l["11"])
    if l["16"] > l["14"] + l["15"]:
        raise refuse(form, "16", f"{form} line 16 cannot be more than the payments and refundable credits on lines 14 and 15.",
                     "Enter an amount already requested on an original or amended return no larger than lines 14 and 15.")
    l["17"] = l["14"] + l["15"] - l["16"]
    l["18"] = max(ZERO, l["17"] - l["12"] - l["13"])
    at_most(form, l, "19", l["18"], "the overpayment on line 18")
    l["20"] = l["18"] - l["19"]
    l["21"] = max(ZERO, l["12"] + l["13"] - l["17"])
    l["23"] = l["21"] + l["22"]


def _whole(form, label, value, *, negative=False):
    amount = whole(money("0" if value in (None, "") else str(value)))
    if amount < 0 and not negative:
        raise refuse(form, label, f"{form} {label} cannot be negative.", f"Enter {label} as zero or a positive amount.")
    return amount


def compute_it_k1(*, apportionment_ratio="0",
                  line_1a_current_year_addback_total="0", line_1b_prior_year_addback_total="0",
                  line_2a_income_total="0", line_2a_nonapportioned_ohio="0", line_2b_guaranteed_payments_total="0",
                  line_3_direct_pte_credit="0", line_3a_it4738_addback="0", line_3b_other_state_addback="0",
                  line_4_indirect_pte_credit="0", line_4a_indirect_it4738_addback="0",
                  line_4b_indirect_other_state_addback="0", line_5_refundable_credits="0",
                  line_6_nonrefundable_credits="0", reviewed=False):
    """2025 Form IT K-1 investor schedule: Part III lines 1a/1b, Part IV lines 2a-2d and entered credits."""
    require_state_package("OH")
    form = "IT K-1"
    if not reviewed:
        raise refuse(form, "Review", "IT K-1 input must be reviewed.", "Review every entered amount before calculating.")
    try:
        ratio = Decimal(str(apportionment_ratio).strip() or "0")
    except Exception:
        raise refuse(form, "Apportionment", "IT K-1 apportionment ratio is not a number.", "Enter the ratio as a decimal from 0 to 1, for example 0.250000.") from None
    if not ratio.is_finite() or ratio < 0 or ratio > 1:
        raise refuse(form, "Apportionment", "IT K-1 apportionment ratio must be between 0 and 1.",
                     "Enter the ratio as a decimal from 0 to 1, for example 0.250000.")
    ratio = ratio.quantize(SIX, rounding=ROUND_HALF_UP)
    l = {"ratio": ratio}
    l["1a_total"] = _whole(form, "line 1a total", line_1a_current_year_addback_total)
    l["1b_total"] = _whole(form, "line 1b total", line_1b_prior_year_addback_total)
    l["1a_ohio"] = whole(l["1a_total"] * ratio)
    l["1b_ohio"] = whole(l["1b_total"] * ratio)
    l["2a_total"] = _whole(form, "line 2a total", line_2a_income_total, negative=True)
    non_apportioned = _whole(form, "line 2a non-apportioned Ohio amount", line_2a_nonapportioned_ohio, negative=True)
    l["2a_ohio"] = whole(l["2a_total"] * ratio) + non_apportioned
    l["2b_total"] = _whole(form, "line 2b total", line_2b_guaranteed_payments_total)
    l["2b_ohio"] = whole(l["2b_total"] * ratio)
    l["2c_total"] = l["1a_total"] - l["1b_total"]
    l["2c_ohio"] = l["1a_ohio"] - l["1b_ohio"]
    l["2d_total"] = l["2a_total"] + l["2b_total"] + l["2c_total"]
    l["2d_ohio"] = l["2a_ohio"] + l["2b_ohio"] + l["2c_ohio"]
    for key, label in (("3", "line 3"), ("3a", "line 3a"), ("3b", "line 3b"), ("4", "line 4"), ("4a", "line 4a"),
                       ("4b", "line 4b"), ("5", "line 5"), ("6", "line 6")):
        parameter = {"3": line_3_direct_pte_credit, "3a": line_3a_it4738_addback, "3b": line_3b_other_state_addback,
                     "4": line_4_indirect_pte_credit, "4a": line_4a_indirect_it4738_addback,
                     "4b": line_4b_indirect_other_state_addback, "5": line_5_refundable_credits,
                     "6": line_6_nonrefundable_credits}[key]
        l[key] = _whole(form, label, parameter)
    return l
