"""Equipment of the one sole proprietorship on a 2025 Form 1040 filing copy: line 13 and Form 4562 Parts I to IV.

`corporate_4562` figures the form; this module checks the entries and adds what an individual needs.
Sources: f4562--2025.pdf; i4562--2025.pdf (Who Must File, lines 2, 6, 11 and 14, and the mid-quarter test), read as
a stored web copy on 2027-01-01; Publication 946 (2025) tables through `macrs`.

- Line 11: business income before the section 179 deduction and half of self-employment tax, plus all wages.
- Older equipment alone needs no Form 4562; its deduction goes straight to Schedule C line 13.
- Form 6251 line 2l: all the yearly depreciation counts as the adjustment. That is more than the true amount, so a
  return that could owe the alternative minimum tax is refused, never understated.

Refused rather than guessed: vehicles and listed property (Part V), elections out of the special allowance, the
alternative system, real estate and building improvements, amortization, anything sold or retired, more than two
section 179 items, and yearly depreciation in the year the business started (a possible short tax year).
"""
from datetime import date
from decimal import Decimal

from . import corporate_4562
from .business_attachments import form4562
from .corporate_filing import mail_problems
from .individual_schedules import _no, _whole_amount
from .text_fit import too_wide

FACTS = ("every_depreciated_item_is_listed", "no_vehicle_or_listed_property", "no_building_improvement_or_amortization",
         "nothing_sold_or_retired_in_2025", "general_system_without_elections_out",
         "bought_from_unrelated_sellers_for_this_business")
PARTS = {"equipment_2025", "older_equipment", "section_179_carryover", "facts"}
NEW = {"description", "acquired", "placed_in_service", "recovery_years", "cost", "section_179"}
OLD = {"description", "placed_in_service", "recovery_years", "basis", "convention"}
YEARS = tuple(str(n) for n in corporate_4562.PERIODS)
PRIOR, SECTION_179, GROUPS = 25, 20, range(31, 62, 6)  # Form 4562 box numbers: lines 17, 12 and 19a-19f column (g)


def _day(value, where):
    try:
        if type(value) is str and date.fromisoformat(value).isoformat() == value:
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise _no(f"{where} must be a date as YYYY-MM-DD.")


def _rows(given, name, keys):
    rows = given[name]
    if type(rows) is not list or any(type(row) is not dict or set(row) != keys for row in rows):
        raise _no(f"depreciation {name} is a list of rows with exactly: " + ", ".join(sorted(keys)) + ".")
    for n, row in enumerate(rows, 1):
        where, text = f"{name} row {n}", row["description"]
        if type(text) is not str or not text.strip():
            raise _no(f"{where} description is missing.")
        problems = mail_problems(None, {"description": text}) + too_wide([("description", text, 205)], 9)
        if problems:
            raise _no(f"{where}: " + "; ".join(problems) + ".")
        if row["recovery_years"] not in YEARS:
            raise _no(f"{where} recovery_years must be one of " + ", ".join(YEARS) + ".")
    return rows


def _asset(name, row, basis, treatment):
    return {"id": name, "placed": row["placed_in_service"], "years": int(row["recovery_years"]),
            "basis": f"{basis:.2f}", "treatment": treatment}


def check(q):
    """(equipment for `corporate_4562`, section 179 entry or None, printed names), or None without the entry."""
    if "depreciation" not in q:
        return None
    given = q["depreciation"]
    if "business" not in q:
        raise _no("depreciation is given without a business.")
    if type(given) is not dict or set(given) != PARTS:
        raise _no("depreciation needs exactly: " + ", ".join(sorted(PARTS)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("Depreciation needs these facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise prepare Form 4562 by hand.")
    new, old = _rows(given, "equipment_2025", NEW), _rows(given, "older_equipment", OLD)
    carryover = _whole_amount(given["section_179_carryover"], "section_179_carryover")
    if not (new or old or carryover):
        raise _no("depreciation needs at least one item, or a section 179 carryover.")
    assets, elected, names = [], {}, {}
    for n, row in enumerate(new, 1):
        where = f"equipment_2025 row {n}"
        placed, acquired = _day(row["placed_in_service"], f"{where} placed_in_service"), _day(row["acquired"], f"{where} acquired")
        if placed.year != 2025:
            raise _no(f"{where} placed_in_service must be in 2025.", "List earlier items under older_equipment.")
        if not date(2017, 9, 27) < acquired <= placed:
            raise _no(f"{where} acquired must be after September 27, 2017 and not after placed_in_service.")
        cost = _whole_amount(row["cost"], f"{where} cost")
        expensed = _whole_amount(row["section_179"], f"{where} section_179")
        if not cost:
            raise _no(f"{where} cost must be more than zero.")
        if expensed > cost:
            raise _no(f"{where} section_179 can't be more than the cost.")
        names[f"N{n}"] = row["description"].strip()
        elected[f"N{n}"] = f"{expensed:.2f}"
        assets.append(_asset(f"N{n}", row, cost, row["acquired"]))
    if sum(1 for value in elected.values() if Decimal(value)) > 2:
        raise _no("Form 4562 line 6 has room for two items; more need a statement this printer does not produce.")
    for n, row in enumerate(old, 1):
        where = f"older_equipment row {n}"
        if _day(row["placed_in_service"], f"{where} placed_in_service").year >= 2025:
            raise _no(f"{where} placed_in_service must be before 2025.")
        if row["convention"] not in ("HY", "MQ"):
            raise _no(f"{where} convention must be HY or MQ.")
        basis = _whole_amount(row["basis"], f"{where} basis")
        if not basis:
            raise _no(f"{where} basis must be more than zero.", "Leave out items that are fully depreciated.")
        assets.append(_asset(f"P{n}", row, basis, row["convention"]))
    expensing = carryover or any(Decimal(v) for v in elected.values())
    entry = {"eligible": elected, "carryover": f"{carryover:.2f}", "confirmed": True} if expensing else None
    return assets, entry, names


def figure(q, checked, income_before, wages):
    """{"total", "yearly", "source", "names", "form"}: `income_before` is the profit before depreciation."""
    assets, entry, names = checked
    source = {"reviewed": True, "assets": assets}
    if entry:
        # The other depreciation doesn't depend on the limit, so figure it first and then the limit.
        trial = {**source, "section179": {**entry, "active_income": "999999999"}}
        fields, total = corporate_4562.compute(trial)
        other = total - fields[SECTION_179]
        source["section179"] = {**entry, "active_income": f"{max(income_before - other + wages, Decimal(0)):.2f}"}
    fields, total = corporate_4562.compute(source)
    groups = sum((fields.get(box, Decimal(0)) for box in GROUPS), Decimal(0))
    if groups and q["business"]["started_in_2025"]:
        raise _no("Yearly depreciation in the year a business started may need the short tax year rules, which are not figured here.",
                  "Prepare Form 4562 by hand.")
    needs_form = bool(entry or q["depreciation"]["equipment_2025"])
    if needs_form and "vehicle" in q["business"]:
        raise _no("With Form 4562, the vehicle questions go in its Part V, which is not printed here.",
                  "Prepare Form 4562 by hand.")
    return {"total": total, "yearly": fields[PRIOR] + groups, "source": source, "names": names, "form": needs_form}


def print_values(equipment, header, activity):
    """Form 4562 with each item's description in place of its short id."""
    values = form4562(equipment["source"], None, header, activity)
    return {key: equipment["names"].get(str(text), str(text)) if key in ((1, "w4"), (1, "w7")) else str(text)
            for key, text in values.items()}
