"""Philadelphia 2025 School Income Tax and Employee Earnings Tax returns on the official city forms.

Built from the official 2025 forms posted on phila.gov, pinned in data/pa-2025-sources-sha256.json:
  School Income Tax (SIT 08-06-2025, 1 page): lines 1 to 8 are the taxable unearned income kinds (enter zero
  for a loss on lines 4, 6 and 7 as the form says), line 9 adds lines 1 to 8, line 10 is the deductible
  expenses (not more than line 9), line 11 is line 9 less line 10, line 12 is 3.74% of line 11, line 13 is
  the credit from a prior-year overpayment or extension payment. When line 12 is more than line 13, line 14
  is the tax due; otherwise the overpayment is refunded on line 15a or applied to 2026 on line 15b.
  Employee Earnings Tax (EARN 08-13-2025, page 1): line 3 is line 1 less line 2. For residents the January to
  June pay on line 4 is taxed at 3.75% (line 6) and the July to December pay on line 7 at 3.74% (line 9); for
  nonresidents the same halves on lines 10 and 13 are taxed at 3.44% (line 12) and 3.43% (line 15). When
  income_based_rate_claimed is true, the eligible part of each half (lines 5, 8, 11, 14) is taxed at 1.5% and
  the rest at the half-year rate; without the claim those lines must be blank. Line 16 adds lines 6, 9, 12 and
  15; line 17 is Philadelphia wage tax withheld or a credit for local tax paid outside Pennsylvania; line 18
  is line 16 less line 17; line 19 is tax the taxpayer paid for 2025 that is not on a W-2; line 20 is line 18
  less line 19; any overpayment goes to the refund on line 21a after the amount applied to 2026 on line 21b.
Whole cents. Refused: line 2 above line 1, line 10 above line 9, an eligible part above its gross pay,
income-based amounts without the claim, line 15b above the overpayment, line 21b above the overpayment.
Not built here: the Net Profits Tax and BIRT returns; their worksheets stay in state_pa_local.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CENT = Decimal("0.01")


def _c(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


@sheet("PA", "Philadelphia SIT",
       "1 net taxable dividends; 2 taxable interest; 3 subchapter s corporation income distribution; "
       "4 limited partnership income or zero if a loss; 5 taxable income received by a beneficiary of an estate or trust; "
       "6 net short term capital gains held six months or less or zero if a loss; 7 net rental income or zero if a loss; "
       "8 other taxable income; 10 deductible expenses; 13 credit from overpayment of prior year or tax previously paid with an extension coupon; "
       "15b overpayment applied to the 2026 school income tax",
       cents=True)
def compute_philadelphia_sit(l):
    """Line 12 is 3.74% of line 11; line 14 tax due, line 15a refunded, line 15b applied to 2026."""
    require_state_package("PA")
    form = "Philadelphia SIT"
    l["9"] = total(l, "1", "2", "3", "4", "5", "6", "7", "8")
    at_most(form, l, "10", l["9"], "line 9 total taxable income")
    l["11"] = l["9"] - l["10"]
    l["12"] = _c(l["11"] * Decimal("0.0374"))
    due = l["12"] - l["13"]
    over = l["13"] - l["12"]
    l["14"] = max(ZERO, due)
    over = max(ZERO, over)
    at_most(form, l, "15b", over, "line 13 overpayment less line 12")
    l["15a"] = over - l["15b"]


@sheet("PA", "Philadelphia Earnings",
       "1 gross compensation received in 2025; 2 non-taxable gross compensation from page 2 line 5; "
       "4 resident gross taxable compensation january 1 to june 30 2025; 5 resident compensation eligible for income-based rate january 1 to june 30 2025; "
       "7 resident gross taxable compensation july 1 to december 31 2025; 8 resident compensation eligible for income-based rate july 1 to december 31 2025; "
       "10 non-resident gross taxable compensation january 1 to june 30 2025; 11 non-resident compensation eligible for income-based rate january 1 to june 30 2025; "
       "13 non-resident gross taxable compensation july 1 to december 31 2025; 14 non-resident compensation eligible for income-based rate july 1 to december 31 2025; "
       "17 philadelphia wage tax withheld or credit for taxes paid to local jurisdictions outside of pa; "
       "19 tax that you not your employer previously paid for 2025; 21b overpayment applied to the 2026 earnings tax return",
       cents=True, income_based_rate_claimed=False)
def compute_philadelphia_earnings(l, income_based_rate_claimed):
    """Half-year resident and nonresident rates, optional 1.5% income-based rate, withholding and overpayment."""
    require_state_package("PA")
    form = "Philadelphia Earnings"
    if type(income_based_rate_claimed) is not bool:
        raise refuse("State PA Philadelphia", "n/a", f"{form}: income_based_rate_claimed must be true or false.",
                     f"{form}: income_based_rate_claimed must be true or false.")
    at_most(form, l, "2", l["1"], "line 1 gross compensation")
    l["3"] = l["1"] - l["2"]
    bands = (("6", "4", "5", "0.0375"), ("9", "7", "8", "0.0374"),
             ("12", "10", "11", "0.0344"), ("15", "13", "14", "0.0343"))
    if income_based_rate_claimed:
        if any(l[k] for k in ("4", "7", "10", "13")):
            message = (f"{form}: lines 4, 7, 10 and 13 must be zero when the income-based rate is claimed; "
                       "enter the eligible compensation on lines 5, 8, 11 and 14 instead.")
            raise refuse("State PA Philadelphia", "4", message, message)
        if total(l, "5", "8", "11", "14") > l["3"]:
            message = f"{form}: lines 5, 8, 11 and 14 cannot add to more than line 3 gross taxable compensation."
            raise refuse("State PA Philadelphia", "5", message, message)
        for due, _gross, eligible, _rate in bands:
            l[due] = _c(l[eligible] * Decimal("0.015"))
    else:
        if any(l[k] for k in ("5", "8", "11", "14")):
            message = f"{form}: lines 5, 8, 11 and 14 are used only when income_based_rate_claimed is true."
            raise refuse("State PA Philadelphia", "5", message, message)
        if total(l, "4", "7", "10", "13") > l["3"]:
            message = f"{form}: lines 4, 7, 10 and 13 cannot add to more than line 3 gross taxable compensation."
            raise refuse("State PA Philadelphia", "7", message, message)
        for due, gross, _eligible, rate in bands:
            l[due] = _c(l[gross] * Decimal(rate))
    l["16"] = total(l, "6", "9", "12", "15")
    l["18"] = max(ZERO, l["16"] - l["17"])
    l["20"] = max(ZERO, l["18"] - l["19"])
    over = max(ZERO, l["19"] - l["18"])
    at_most(form, l, "21b", over, "line 19 overpayment less line 18")
    l["21a"] = over - l["21b"]
