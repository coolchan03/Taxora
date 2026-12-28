"""Kansas property tax refund claims K-40H, K-40PT and K-40SVR and the underpayment schedule K-210, 2025.

Official forms and the homestead booklet, hash-pinned in data/ks-2025-sources-sha256.json. A household may file only one of the three claims.
A claim for a person who died in 2025 is refused: its refund is prorated by the booklet's decedent worksheet, which is not built.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ENTRY_CHOICES = {"qualification": ("none", "age", "disabled_or_blind", "child_under_18", "surviving_spouse")}
# Percent by household income: up to 6,000 dollars 100 percent, then one step for each 1,000 dollars, and 5 percent up to 43,389.
_STEPS = (96, 92, 88, 84, 80, 76, 72, 68, 64, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 10)
_INCOME = ("4a wages or kansas agi; 4b federal earned income credit received; 5 taxable income not on line 4; 6a social security and ssi; "
           "7 railroad retirement and pensions; 8 public assistance and scholarships; 9 all other household income; ")
_EXCLUDED = ("; x1 food stamps; x2 nongovernmental gifts; x3 child support; x4 lump sum settlements; x5 personal and student loans; "
             "x6 disability benefits; x7 other excluded income")


def refund_percent(income):
    require_state_package("KS")
    if income <= 6000:
        return 100
    if income > 26000:
        return 5 if income <= 43389 else 0
    return _STEPS[int((income - 6001) // 1000)]


def _check(form, qualification, allowed, full_year_kansas_homeowner, other_refund_claimed, died_in_2025):
    if other_refund_claimed:
        raise refuse('State KS Homestead', 'n/a', f"{form}: only one of K-40H, K-40PT and K-40SVR may be claimed for 2025.", f"{form}: only one of K-40H, K-40PT and K-40SVR may be claimed for 2025.")
    if died_in_2025:
        raise refuse('State KS Homestead', 'n/a', f"{form}: a claim for a person who died in 2025 is prorated by the booklet's decedent worksheet, which is not supported.", f"{form}: a claim for a person who died in 2025 is prorated by the booklet's decedent worksheet, which is not supported.")
    if qualification not in allowed or not full_year_kansas_homeowner:
        raise refuse('State KS Homestead', 'n/a', f"{form}: the claimant must own the home, live in Kansas all year and qualify by {', '.join(allowed)}.", f"{form}: the claimant must own the home, live in Kansas all year and qualify by {', '.join(allowed)}.")


def _income(l, form, limit):
    l["4"] = l["4a"] + l["4b"]
    l["10"] = total(l, "4", "5", "6", "7", "8", "9")
    if l["10"] > limit:
        raise refuse('State KS Homestead', '10', f"{form} line 10: household income over {limit:,} does not qualify for this refund.", f"{form} line 10: household income over {limit:,} does not qualify for this refund.")


@sheet("KS", "K-40H", _INCOME + "12 general property tax" + _EXCLUDED, qualification="none", full_year_kansas_homeowner=False, other_refund_claimed=False,
       died_in_2025=False, business_percent="0")
def compute_k40h(l, qualification, full_year_kansas_homeowner, other_refund_claimed, died_in_2025, business_percent):
    require_state_package("KS")
    form = "K-40H"
    _check(form, qualification, ("age", "disabled_or_blind", "child_under_18", "surviving_spouse"), full_year_kansas_homeowner, other_refund_claimed, died_in_2025)
    try:
        business = Decimal(str(business_percent) or "0")
    except ArithmeticError:
        business = Decimal(-1)
    if not business.is_finite() or not 0 <= business <= 100:
        raise refuse('State KS Homestead', '11', f"{form} line 11: enter the rental or business percent as a number from 0 to 100.", f"{form} line 11: enter the rental or business percent as a number from 0 to 100.")
    l["6"] = whole(l["6a"] / 2)
    _income(l, form, 43389)
    l["11"] = business
    l["12"] = whole(l["12"] * (100 - business) / 100)
    l["13"] = min(l["12"], Decimal(700))
    l["14"] = Decimal(refund_percent(l["10"]))
    l["15"] = whole(l["13"] * l["14"] / 100)
    if l["15"] < 5:
        l["15"] = ZERO  # The booklet: a refund under 5 dollars is not paid.


@sheet("KS", "K-40PT", _INCOME + "11 general property tax paid on time" + _EXCLUDED, age_65_all_year=False, full_year_kansas_homeowner=False,
       other_refund_claimed=False, died_in_2025=False)
def compute_k40pt(l, age_65_all_year, full_year_kansas_homeowner, other_refund_claimed, died_in_2025):
    require_state_package("KS")
    form = "K-40PT"
    _check(form, "age" if age_65_all_year else "none", ("age",), full_year_kansas_homeowner, other_refund_claimed, died_in_2025)
    l["6"] = l["6a"]
    _income(l, form, 25380)
    l["12"] = whole(l["11"] * Decimal("0.75"))


@sheet("KS", "K-40SVR", "4 kansas agi of the claimant; 5 kansas agi of others in the home; 7 general property tax 2025; 8b base year appraised value; "
       "8c base year property tax", signed="4 5", qualification="none", base_year="", full_year_kansas_homeowner=False, other_refund_claimed=False, died_in_2025=False)
def compute_k40svr(l, qualification, base_year, full_year_kansas_homeowner, other_refund_claimed, died_in_2025):
    """The base year is the first year the claimant qualified for the whole year, 2021 at the earliest."""
    require_state_package("KS")
    form = "K-40SVR"
    _check(form, qualification, ("age", "disabled_or_blind", "surviving_spouse"), full_year_kansas_homeowner, other_refund_claimed, died_in_2025)
    if str(base_year) not in ("2021", "2022", "2023", "2024"):
        raise refuse('State KS Homestead', '8a', f"{form} line 8a: the base year is from 2021 to 2024.", f"{form} line 8a: the base year is from 2021 to 2024.")
    if l["8b"] > 350000:
        raise refuse('State KS Homestead', '8b', f"{form} line 8b: a home valued over 350,000 in the base year does not qualify.", f"{form} line 8b: a home valued over 350,000 in the base year does not qualify.")
    l["6"] = max(ZERO, l["4"] + l["5"])
    if l["6"] > 58041:
        raise refuse('State KS Homestead', '6', f"{form} line 6: household income over 58,041 does not qualify for this refund.", f"{form} line 6: household income over 58,041 does not qualify for this refund.")
    l["8a"] = Decimal(base_year)
    l["9"] = max(ZERO, l["7"] - l["8c"])


@sheet("KS", "Schedule K-210", "1 tax form k40 line 18; 3 tax of 2024 form k40 line 19; 4 kansas tax withheld; 6a timely estimates by april 15; "
       "6b timely estimates by june 15; 6c timely estimates by september 15; 6d timely estimates by january 15; 7 credit for tax paid by an s corporation; "
       + "; ".join(f"t{i} tax on annualized income column {i}" for i in range(1, 5)),
       farmer_or_fisher=False, uses_annualized_income=False, paid_an_installment_late=False, days_from_january_15="90")
def compute_k210(l, farmer_or_fisher, uses_annualized_income, paid_an_installment_late, days_from_january_15):
    """Columns a to d are the four installments. Days on lines 13 and 14 are the ones printed on the schedule for timely payers."""
    require_state_package("KS")
    form = "Schedule K-210"
    if paid_an_installment_late:
        raise refuse('State KS Homestead', 'n/a', f"{form}: an installment paid late needs its own day count, which is not supported. Complete the schedule by hand.", f"{form}: an installment paid late needs its own day count, which is not supported. Complete the schedule by hand.")
    if farmer_or_fisher and uses_annualized_income:
        raise refuse('State KS Homestead', '10b', f"{form} line 10b: the annualized exception of farmers and fishers is not supported.", f"{form} line 10b: the annualized exception of farmers and fishers is not supported.")
    if not str(days_from_january_15).isdigit() or int(days_from_january_15) > 90:
        raise refuse('State KS Homestead', '14', f"{form} line 14: enter the days from January 15 to the payment date, at most 90 (April 15).", f"{form} line 14: enter the days from January 15 to the payment date, at most 90 (April 15).")
    if not l["6a"] <= l["6b"] <= l["6c"] <= l["6d"]:
        raise refuse('State KS Homestead', '6', f"{form} line 6: enter the running total, so each column is at least the one before.", f"{form} line 6: enter the running total, so each column is at least the one before.")
    annual = [l.pop(f"t{i}") for i in range(1, 5)]
    if any(annual) and not uses_annualized_income:
        raise refuse('State KS Homestead', '10a', f"{form} line 10a: turn on uses annualized income, or clear the annualized tax.", f"{form} line 10a: turn on uses annualized income, or clear the annualized tax.")
    credit = l.pop("7")
    l["2"] = whole(l["1"] * (Decimal(2) / 3 if farmer_or_fisher else Decimal("0.9")))
    base = min(l["2"], l["3"])
    small = l["1"] - l["4"] - credit < 500
    l["18"] = ZERO
    for i, (c, days) in enumerate(zip("abcd", (61, 92, 107, 0), strict=True), 1):
        part = Decimal(i) / 4
        l["5" + c], l["7" + c] = whole(l["4"] * part), whole(credit * part)
        l["8" + c] = l["5" + c] + l["6" + c] + l["7" + c]
        l["9" + c] = whole(base * part)
        short = l["9" + c] - l["8" + c]
        if uses_annualized_income:
            l["10" + c] = whole(annual[i - 1] * part * Decimal("0.9"))
            short = min(short, l["10" + c] - l["8" + c])
        if small or short <= 0:
            continue
        l["11" + c] = short
        after = Decimal(15 if i == 3 else int(days_from_january_15) if i == 4 else 0)
        l["15" + c] = whole(short * days * Decimal("0.09") / 365)
        l["16" + c] = whole(short * after * Decimal("0.08") / 365)
        l["17" + c] = l["15" + c] + l["16" + c]
        l["18"] += l["17" + c]
        if i == 4:
            l["14d"] = after
