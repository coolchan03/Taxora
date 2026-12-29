"""Ohio 2025 IT/SD 2210: interest penalty on underpayment of estimated tax (Part I and Part II, pages 1-2).

Official pinned source (data/oh-2025-sources-sha256.json; references/state-local/US-OH/2025/):
  itsd2210-fi.pdf (2025 Ohio IT/SD 2210, four pages).

Part I (page 2) tests the safe harbors in the printed order: line 1 taxes paid, line 2 current-year tax
liability, line 3 prior-year liability, line 4 = 90% of line 2, line 6 prior-year return timely filed, line 8 =
line 2 less withholding is $500 or less, line 9 = the lesser of line 3 and line 4 when line 6 is yes, otherwise
line 4. If any stop rule is met there is no interest penalty. Part II uses the four printed columns:
  A 4/15/25 25% rate 0.019932; B 6/16/25 50% rate 0.026311; C 9/15/25 75% rate 0.017248; D 1/15/26 100% rate 0.013580.
Line 10 = line 9 times the column percentage; line 11 = tax withheld from compensation times the percentage;
line 12 = cumulative estimated tax paid by the column date; line 13 = lines 11 + 12; line 14 = line 10 less
line 13, not below zero; line 16 = line 14 times the printed rate; line 17 = the sum of line 16.
Amounts are whole dollars, as on the form.
Refused: unreviewed input, negative amounts, a fiscal-year filer (the printed due dates and rates are for
calendar-year filers and the instructions say to adjust them) and the farmers and fishermen exception (its
payment-date conditions are not on pages 1-2).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

COLUMNS = "abcd"
PERCENTS = {"a": Decimal("0.25"), "b": Decimal("0.50"), "c": Decimal("0.75"), "d": Decimal("1.00")}
RATES = {"a": Decimal("0.019932"), "b": Decimal("0.026311"), "c": Decimal("0.017248"), "d": Decimal("0.013580")}


def _whole(form, label, value, *, negative=False):
    try:
        raw = money("0" if value in (None, "") else str(value))
    except Exception:
        raise refuse(form, label, f"{form} line {label} is not a dollar amount.", "Enter a dollar amount.") from None
    amount = whole(raw)
    if amount < 0 and not negative:
        raise refuse(form, label, f"{form} line {label} cannot be negative.", f"Enter line {label} as zero or more.")
    return amount


def compute_ohio_2210(*, line_1_taxes_paid="0", line_2_current_tax_liability="0",
                      line_3_prior_year_tax_liability="0", line_6_prior_year_return_timely_filed=True,
                      withholding="0", estimated_paid_a="0", estimated_paid_b="0", estimated_paid_c="0",
                      estimated_paid_d="0", fiscal_year=False, farmer_or_fisherman=False, reviewed=False):
    """2025 Ohio IT/SD 2210 Part I and Part II for a calendar-year filer. Returns the line values and `penalty_due`."""
    require_state_package("OH")
    form = "IT/SD 2210"
    if not reviewed:
        raise refuse(form, "Review", "IT/SD 2210 input must be reviewed.", "Review every entered amount before calculating.")
    if fiscal_year:
        raise refuse(form, "Fiscal year", "IT/SD 2210: the printed due dates and rates are for calendar-year filers.",
                     "Use the fiscal-year columns and rates printed on page 4 of the form.")
    if farmer_or_fisherman:
        raise refuse(form, "Farmers and fishermen", "IT/SD 2210: the farmers and fishermen exception depends on the payment and filing dates.",
                     "Check the exception on page 4 of the form and pay by the printed date, or leave this box clear.")
    l = {}
    l["1"] = _whole(form, "1", line_1_taxes_paid)
    l["2"] = _whole(form, "2", line_2_current_tax_liability)
    l["3"] = _whole(form, "3", line_3_prior_year_tax_liability)
    l["4"] = whole(l["2"] * Decimal("0.90"))
    l["withholding"] = _whole(form, "withholding", withholding)
    stop = l["1"] >= l["4"]
    if not stop and line_6_prior_year_return_timely_filed and l["1"] >= l["3"]:
        stop = True
    if not stop and l["2"] - l["withholding"] <= 500:
        stop = True
    l["penalty_due"] = not stop
    if stop:
        l["9"] = ZERO
        for column in COLUMNS:
            for line in ("10", "11", "12", "13", "14", "16"):
                l[line + column] = ZERO
        l["17"] = ZERO
        return l
    l["9"] = min(l["3"], l["4"]) if line_6_prior_year_return_timely_filed else l["4"]
    paid = {"a": estimated_paid_a, "b": estimated_paid_b, "c": estimated_paid_c, "d": estimated_paid_d}
    total = ZERO
    for column in COLUMNS:
        l["10" + column] = whole(l["9"] * PERCENTS[column])
        l["11" + column] = whole(l["withholding"] * PERCENTS[column])
        l["12" + column] = _whole(form, "12" + column.upper(), paid[column])
        l["13" + column] = l["11" + column] + l["12" + column]
        l["14" + column] = max(ZERO, l["10" + column] - l["13" + column])
        l["16" + column] = whole(l["14" + column] * RATES[column])
        total += l["16" + column]
    l["17"] = total
    return l
