"""2025 Form 8949 sales entered on a Form 1065, 1120 or 1120-S: checks and Schedule D line totals.

Rows are the ones `form8949_print.sheets` prints: box, description, acquired, sold, proceeds, cost,
adjustment, code and reviewed. Boxes go to Schedule D lines 1b, 2, 3, 8b, 9 and 10 (f8949--2025.pdf,
line 2 of Parts I and II). A sale is long-term when it was held more than one year. Not built:
qualified opportunity fund deferrals and inclusions (codes Z and Y), and looking up adjustments.
"""
from datetime import datetime

from .diagnostics import refuse
from .form8949 import LONG, SHORT
from .money import money

FIELDS = {"box", "description", "acquired", "sold", "proceeds", "cost", "adjustment", "code", "reviewed"}
WORDS = ("VARIOUS", "INHERITED")  # what column (b) takes instead of a date


def _refuse(message, fix):
    return refuse("Form 8949", "transactions", message, fix)


def _date(value, what):
    try:
        day = datetime.strptime(value, "%m/%d/%Y").date()
    except (TypeError, ValueError):
        day = None
    if day is None or day.strftime("%m/%d/%Y") != value:
        raise _refuse(f"{what} must be a date as MM/DD/YYYY.", f"Enter {what.lower()} as MM/DD/YYYY.")
    return day


def _check(row):
    if type(row) is not dict or set(row) != FIELDS:
        raise _refuse("A Form 8949 sale has missing or unknown fields.", "Give " + ", ".join(sorted(FIELDS)) + ".")
    if row["reviewed"] is not True:
        raise _refuse("Every Form 8949 sale must be reviewed.", "Review the sale and mark it reviewed.")
    box = row["box"]
    if type(box) is not str or box not in {**SHORT, **LONG}:
        raise _refuse("Unknown Form 8949 box.", "Choose box A to L.")
    if type(row["description"]) is not str or not row["description"].strip():
        raise _refuse("A Form 8949 sale has no description.", "Describe the property sold.")
    sold = _date(row["sold"], "Date sold")
    if sold.year != 2025:
        raise _refuse("A sale on a 2025 return must be dated in 2025.", "Correct the date sold or remove the sale.")
    if row["acquired"] not in WORDS:
        acquired = _date(row["acquired"], "Date acquired")
        if acquired > sold:
            raise _refuse("The date acquired must be on or before the date sold.", "Correct the two dates.")
        try:
            year_later = acquired.replace(year=acquired.year + 1)
        except ValueError:  # February 29
            year_later = acquired.replace(year=acquired.year + 1, day=28)
        if (sold > year_later) != (box in LONG):
            raise _refuse(f"Box {box} does not fit the dates: long-term means held more than one year.",
                          "Choose a box from the right part of the form, or correct the dates.")
    elif row["acquired"] == "INHERITED" and box in SHORT:
        raise _refuse("INHERITED property is long-term.", "Choose a long-term box (D, E, F, J, K or L).")
    code = row["code"]
    if type(code) is not str or set(code.upper()) & {"Y", "Z"}:
        raise _refuse("Qualified opportunity fund sales (codes Y and Z) are not built here.",
                      "Prepare that Form 8949 by hand.")
    amounts = {"d": money(row["proceeds"]), "e": money(row["cost"]), "g": money(row["adjustment"])}
    if min(amounts["d"], amounts["e"]) < 0:
        raise _refuse("Proceeds and cost cannot be negative.", "Enter them as positive amounts.")
    if amounts["g"] and not code.strip():
        raise _refuse("An adjustment in column (g) needs a code in column (f).", "Enter the reviewed code.")
    amounts["h"] = amounts["d"] - amounts["e"] + amounts["g"]
    return {**SHORT, **LONG}[box], amounts


def totals(rows):
    """{Schedule D line: {"d", "e", "g", "h"}} for the reviewed sales."""
    if type(rows) is not list or not rows:
        raise _refuse("form_8949 must list at least one sale.", "Add the sales, or remove form_8949.")
    out = {}
    for row in rows:
        line, amounts = _check(row)
        have = out.setdefault(line, dict.fromkeys("degh", money("0")))
        for column, value in amounts.items():
            have[column] += value
    return out
