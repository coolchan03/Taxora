"""Donated goods on a 2025 Form 1040 filing copy: Schedule A line 12 and Form 8283 Section A.

Sources: f1040sa--2025.pdf (line 12: attach Form 8283 if over $500) and f8283--2025.pdf (Rev. December 2025), both pinned;
the 2025 Instructions for Schedule A and the December 2025 Instructions for Form 8283, read as stored web copies on
2027-01-02.

Refused rather than guessed: more than $5,000 of goods in all (Section B needs an appraisal), anything worth more than it
cost (the deduction can be less than the value), vehicles, securities and inventory, and gifts of cash and goods together
over 30% of income, where the Schedule A instructions send the reader to Publication 526.
"""
import re
from datetime import date
from decimal import Decimal

from .individual_filing_credits import _facts, _text
from .individual_schedules import _no, _whole_amount, header

FACTS = ("clothing_and_household_items_in_good_used_condition_or_better", "nothing_worth_more_than_it_cost",
         "no_vehicle_boat_aircraft_securities_or_business_inventory", "given_outright_to_public_charities",
         "written_acknowledgment_for_each_gift_of_250_or_more")
FORM_8283, MOST, ROWS = Decimal(500), Decimal(5000), 4
ITEM = {"charity": 171, "charity_address": 171, "description": 172, "method": 150}  # box widths in points
OVER_500 = {"acquired": 63, "how_acquired": 92, "cost": 0}  # columns (e), (f) and (g)


def figure(q, agi, cash):
    """Schedule A line 12, zero without the entry."""
    if "donated_goods" not in q:
        return Decimal(0)
    given = q["donated_goods"]
    if type(given) is not dict or set(given) != {"total", "items", "facts"}:
        raise _no("donated_goods needs exactly: facts, items, total.")
    _facts(given["facts"], FACTS, "donated_goods")
    total = _whole_amount(given["total"], "donated_goods total")
    if not total:
        raise _no("donated_goods has nothing to report.", "Remove the donated_goods entry.")
    if total > MOST:
        raise _no("Donated goods over $5,000 in all can need an appraisal and Form 8283 Section B, which are not figured here.",
                  "Prepare Form 8283 by hand.")
    if total + cash > agi * Decimal("0.30"):
        raise _no("Gifts of cash and goods over 30% of income can be limited, which is not figured here.",
                  "See Publication 526 and prepare Schedule A by hand.")
    items = given["items"]
    if type(items) is not list or len(items) > ROWS or any(type(row) is not dict for row in items):
        raise _no(f"donated_goods items takes up to {ROWS} rows.")
    if total > FORM_8283 and not items:
        raise _no("Donated goods over $500 need Form 8283. List each gift under items.")
    if items and sum(_item(n, row) for n, row in enumerate(items, 1)) != total:
        raise _no("The donated_goods items must add up to the total.")
    return total


def _item(n, row):
    where = f"donated_goods item {n}"
    basic = {*ITEM, "given", "value"}
    if not basic <= set(row) or set(row) - basic - set(OVER_500):
        raise _no(f"{where} needs: " + ", ".join(sorted(basic)) + "; and over $500 also " + ", ".join(sorted(OVER_500)) + ".")
    for name, width in ITEM.items():
        _text(row[name], f"{where} {name}", width)
    try:
        month, day, year = (int(part) for part in re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", str(row["given"])).groups())
        when = date(year, month, day)
    except (AttributeError, ValueError):
        raise _no(f"{where} given must be a date like 06/15/2025.") from None
    if when.year != 2025:
        raise _no(f"{where} must have been given in 2025.")
    value, more = _whole_amount(row["value"], f"{where} value"), set(row) & set(OVER_500)
    if value > FORM_8283 and more != set(OVER_500):
        raise _no(f"{where} is over $500, so it needs: " + ", ".join(sorted(OVER_500)) + ".")
    for name in more - {"cost"}:
        _text(row[name], f"{where} {name}", OVER_500[name])
    if "acquired" in more and not re.fullmatch(r"(0[1-9]|1[0-2])/\d{4}|VARIOUS", row["acquired"]):
        raise _no(f"{where} acquired must be a month like 05/2019, or VARIOUS.")
    if "cost" in more and _whole_amount(row["cost"], f"{where} cost") < value:
        raise _no(f"{where} is worth more than it cost, so the deduction can be limited.", "Prepare Form 8283 by hand.")
    return value


def form_8283(q):
    """Form 8283 Section A print values, or None when the goods come to $500 or less."""
    given = q.get("donated_goods")
    if not given or _whole_amount(given["total"], "total") <= FORM_8283:
        return None
    name, ssn = header(q)
    out = {(page, box): text for page in (1, 2) for box, text in (("w1", name), ("w2", ssn))}
    for n, row in enumerate(given["items"]):
        top, low = 5 + 3 * n, 17 + 6 * n
        out.update({(1, f"w{top}"): f"{row['charity'].strip()}\n{row['charity_address'].strip()}",
                    (1, f"w{top + 1}"): row["description"].strip(), (1, f"w{low}"): row["given"],
                    (1, f"w{low + 4}"): f"{Decimal(str(row['value'])):.2f}", (1, f"w{low + 5}"): row["method"].strip()})
        out.update({(1, f"w{low + 1 + k}"): f"{Decimal(str(row[key])):.2f}" if key == "cost" else row[key].strip()
                    for k, key in enumerate(OVER_500) if key in row})
    return out
