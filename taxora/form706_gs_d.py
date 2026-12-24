"""Form 706-GS(D) (2025), Generation-Skipping Transfer Tax Return for Distributions: Part III line 11
and Part II lines 3-10a.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f706gsd--2025.pdf (Rev. December 2025): Part II lines 3-10a, Part III line 11 columns (a)-(c).
  i706gsd--2025.pdf: Line 4 (adjusted allowable expenses = total allowable expenses x inclusion
    ratio, prorated among ratios by the relative value of each distribution), Line 6 table of maximum
    tax rates ("After December 31, 2012 ... 40%"), "Report all the taxable distributions with
    inclusion ratios greater than zero", column (c) = inclusion ratio x value, value reduced by
    consideration provided by the distributee.

Line 4 is figured per distribution (value / total value x expenses x ratio) and rounded half-up to
the cent, or to whole dollars with whole_dollars=True as in the instructions' example (8 + 22 + 50 =
80). The proration covers the Part III distributions (ratio above zero) only. Line 7 = line 5 x 40%,
half-up to the cent; line 9 and line 10a are the two differences from the Form 7004 payment.

Refused (DiagnosticError): distributions outside 2025 (the rate table for other years is not built),
a ratio that is not exactly three decimals, and a negative taxable amount.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.diagnostics import refuse
from taxora.form706_gs_d1 import entered_ratio
from taxora.money import arithmetic_context, money

FORM = "Form 706-GS(D)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
DOLLAR = Decimal("1")
MAX_RATE = Decimal("0.40")
SOURCES = {
    "f706gsd--2025.pdf": "942c8c6014149d380134d2f8a77ae3b9caf54fff104d139fcc1e7549a03da46c",
    "i706gsd--2025.pdf": "1b8a11b11f6b8c4670e0b834a16f5095c010627c73dddff38ac75efd77ff403d",
}


def _amount(value, line, label):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, f"{label} is not a dollar amount with at most two cents.",
                     f"Enter {label}.")
    if v < ZERO:
        raise refuse(FORM, line, f"{label} cannot be negative.", f"Correct {label}.")
    return v


def distribution_return(*, distributions, reviewed, expenses="0.00", payment_7004="0.00",
                        whole_dollars=False):
    """distributions: list of {"trust_tin", "item", "date", "value", "inclusion_ratio"} taken from
    Forms 706-GS(D-1), with optional "consideration" paid by the distributee."""
    if reviewed is not True:
        raise refuse(FORM, "3", "Inputs are not reviewed.", "Review the Forms 706-GS(D-1) and set reviewed.")
    if not distributions:
        raise refuse(FORM, "11", "No distribution was entered.", "Enter the Forms 706-GS(D-1) items.")
    total_expenses = _amount(expenses, "4", "total allowable expenses")
    paid = _amount(payment_7004, "8", "payment made with Form 7004")
    rows, omitted = [], []
    with localcontext(arithmetic_context()):
        for d in distributions:
            tin, item = str(d.get("trust_tin") or "").strip(), d.get("item")
            if not tin or item in (None, ""):
                raise refuse(FORM, "11(a)", "Trust TIN or item number is blank.",
                             "Copy them from Form 706-GS(D-1) lines 2b and 3(a).")
            try:
                when = datetime.date.fromisoformat(str(d.get("date")))
            except ValueError:
                raise refuse(FORM, "6", "Distribution date must be YYYY-MM-DD.", "Enter the date.")
            if when.year != 2025:
                raise refuse(FORM, "6", "Only 2025 distributions are built.",
                             "Use the Taxora version for that year.")
            ratio = entered_ratio(d.get("inclusion_ratio"), FORM, "11(c)")
            value = _amount(d.get("value"), "11(c)", "value of the distribution")
            consideration = _amount(d.get("consideration", "0"), "11(c)", "consideration")
            if consideration > value:
                raise refuse(FORM, "11(c)", "Consideration is more than the value.",
                             "Correct the value or consideration.")
            if ratio == 0:
                omitted.append({"trust_tin": tin, "item": item})
                continue
            net = value - consideration
            rows.append({"a": tin, "b": item, "value": net, "ratio": ratio,
                         "c": (net * ratio).quantize(CENT, rounding=ROUND_HALF_UP)})
        line3 = sum((r["c"] for r in rows), ZERO)
        total_value = sum((r["value"] for r in rows), ZERO)
        unit = DOLLAR if whole_dollars else CENT
        line4 = ZERO
        if total_expenses and rows:
            if total_value == 0:
                raise refuse(FORM, "4", "Expenses cannot be prorated over a zero total value.",
                             "Check the distribution values.")
            for r in rows:
                line4 += (r["value"] * total_expenses * r["ratio"] / total_value).quantize(
                    unit, rounding=ROUND_HALF_UP)
        line5 = line3 - line4
        if line5 < ZERO:
            raise refuse(FORM, "5", "Line 4 is more than line 3.", "Check the allowable expenses.")
        line7 = (line5 * MAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"filing_required": bool(rows), "part3_line11": rows, "zero_ratio_omitted": omitted,
            "3": line3, "4": line4, "5": line5, "6": MAX_RATE, "7": line7, "8": paid,
            "9": max(line7 - paid, ZERO), "10a": max(paid - line7, ZERO), "sources": dict(SOURCES)}
