"""Equipment of the one sole proprietorship on a 2025 Form 1040 filing copy: line 13 and Form 4562 Parts I to V.

`corporate_4562` figures the form; this module checks the entries and adds what an individual needs.
Sources: f4562--2025.pdf; i4562--2025.pdf (Who Must File, lines 2, 6, 11 and 14, and the mid-quarter test), read as
a stored web copy on 2027-01-01; Publication 946 (2025) tables through `macrs`.

- Line 11: business income before the section 179 deduction and half of self-employment tax, plus all wages.
- Older equipment alone needs no Form 4562; its deduction goes straight to Schedule C line 13.
- Form 6251 line 2l: all the yearly depreciation counts as the adjustment. That is more than the true amount, so a
  return that could owe the alternative minimum tax is refused, never understated.

- Part V holds one vehicle: one first used in 2018 or later and depreciated (`form4562_listed_property`), or one on the standard
  mileage rate or a lease, where the form asks only for lines 24a and 24b, columns (a) to (c) and Section B.

Refused rather than guessed: depreciation of a vehicle first used before 2018 or whose business
use changed since its first year, a section 179 deduction on a vehicle,
other listed property, elections out of the special allowance, the
alternative system, real estate and building improvements, amortization, anything sold or retired, more than two
section 179 items, and yearly depreciation in the year the business started (a possible short tax year).
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from . import corporate_4562, form4562_listed_property
from .business_attachments import _translate, form4562
from .corporate_filing import mail_problems
from .individual_schedules import _no, _whole_amount
from .text_fit import too_wide

FACTS = ("every_depreciated_item_is_listed", "no_vehicle_or_listed_property", "no_building_improvement_or_amortization",
         "nothing_sold_or_retired_in_2025", "general_system_without_elections_out",
         "bought_from_unrelated_sellers_for_this_business")
VEHICLE = {"description", "acquired", "cost", "passenger_automobile", "uses_actual_expenses"}
OLD_VEHICLE = VEHICLE - {"acquired"} | {"depreciable_basis", "earlier_depreciation", "first_year_business_percent", "method",
                                        "convention"}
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
    """(equipment for `corporate_4562`, section 179 entry or None, printed names, vehicle), or None without the entry."""
    if "depreciation" not in q:
        return None
    given = q["depreciation"]
    if "business" not in q:
        raise _no("depreciation is given without a business.")
    if type(given) is not dict or set(given) - {"vehicle"} != PARTS:
        raise _no("depreciation needs exactly: " + ", ".join(sorted(PARTS)) + "; and vehicle when one is depreciated.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("Depreciation needs these facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise prepare Form 4562 by hand.")
    new, old = _rows(given, "equipment_2025", NEW), _rows(given, "older_equipment", OLD)
    carryover = _whole_amount(given["section_179_carryover"], "section_179_carryover")
    vehicle = _check_vehicle(q)
    if not (new or old or carryover or vehicle):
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
    return assets, entry, names, vehicle


def _check_vehicle(q):
    """The `section_a` row of a vehicle first used in 2025, without its convention, or the finished `section_a_later`
    row of an older one; None without one."""
    if "vehicle" not in q["depreciation"]:
        return None
    given, driven = q["depreciation"]["vehicle"], q["business"].get("vehicle")
    if driven is None:
        raise _no("A depreciated vehicle needs its expenses on line 9 and the business vehicle questions.")
    placed = _day(driven["placed_in_service"], "vehicle placed_in_service")
    parts = VEHICLE if placed.year == 2025 else OLD_VEHICLE
    if type(given) is not dict or set(given) != parts:
        raise _no(f"depreciation vehicle, first used {'in' if placed.year == 2025 else 'before'} 2025, needs exactly: "
                  + ", ".join(sorted(parts)) + ".")
    if given["uses_actual_expenses"] is not True:
        raise _no("A vehicle on the standard mileage rate is not depreciated.", "Remove the depreciation vehicle entry.")
    if type(given["passenger_automobile"]) is not bool:
        raise _no("depreciation vehicle passenger_automobile must be true or false.")
    text = given["description"]
    if type(text) is not str or not text.strip():
        raise _no("depreciation vehicle description is missing.")
    problems = mail_problems(None, {"description": text}) + too_wide([("description", text, 84)], 9)
    if problems:
        raise _no("depreciation vehicle: " + "; ".join(problems) + ".")
    if placed.year != 2025:
        return _old_vehicle(given, placed, driven)
    acquired = _day(given["acquired"], "vehicle acquired")
    if not date(2017, 9, 27) < acquired <= placed:
        raise _no("vehicle acquired must be after September 27, 2017 and not after placed_in_service.")
    cost = _whole_amount(given["cost"], "vehicle cost")
    if not cost:
        raise _no("vehicle cost must be more than zero.")
    percent = f"{_percent(driven):.2f}"
    allowance = {"acquired_after_jan19_2025": acquired > date(2025, 1, 19), "long_production_or_aircraft": False,
                 "elect_transitional": False} if Decimal(percent) > 50 else None
    return {"description": text.strip(), "placed_in_service": placed.isoformat(), "business_investment_pct": percent,
            "qualified_business_pct": percent, "cost": f"{cost:.2f}", "passenger_automobile": given["passenger_automobile"],
            "recovery_years": 5, "section_179": "0.00", "special_allowance": allowance}


def _old_vehicle(given, placed, driven):
    if placed.year < 2018:
        raise _no("Only a vehicle first used in 2018 or later is depreciated here.", "Figure an older vehicle by hand.")
    first = _whole_amount(given["first_year_business_percent"], "vehicle first_year_business_percent")
    if not 0 < first <= 100:
        raise _no("vehicle first_year_business_percent must be more than 0 and not more than 100.")
    percent = f"{_percent(driven):.2f}"
    if first != Decimal(percent):
        raise _no(f"The vehicle's business use changed: {first}% in its first year and {percent}% in 2025.",
                  "Figure its depreciation by hand (Publication 946).")
    if given["method"] not in ("MACRS", "ADS"):
        raise _no("vehicle method must be MACRS (over 50% business use) or ADS (straight line).")
    if given["convention"] not in ("HY", "MQ"):
        raise _no("vehicle convention must be HY or MQ.")
    cost, basis, earlier = (_whole_amount(given[name], f"vehicle {name}") for name in
                            ("cost", "depreciable_basis", "earlier_depreciation"))
    return {"description": given["description"].strip(), "placed_in_service": placed.isoformat(), "business_investment_pct": percent,
            "original_business_pct": percent, "qualified_business_pct": percent, "cost": f"{cost:.2f}",
            "depreciable_basis": f"{basis:.2f}", "prior_allowed": f"{earlier:.2f}",
            "passenger_automobile": given["passenger_automobile"], "truck_or_van": False,  # only matters before 2018
            "recovery_years": 5, "method": given["method"],
            "convention": f"mid_quarter_q{(placed.month + 2) // 3}" if given["convention"] == "MQ" else "half_year"}


def _percent(driven):
    total = sum(driven[miles] for miles in ("business_miles", "commuting_miles", "other_miles"))
    return (Decimal(driven["business_miles"]) * 100 / total).quantize(Decimal("0.01"), ROUND_HALF_UP)


def _last_quarter(items):
    """Whether over 40% of the 2025 basis was first used in the last three months (the mid-quarter test)."""
    total = sum(basis for _, basis in items)
    return sum(basis for placed, basis in items if int(placed[5:7]) > 9) * 100 > total * 40


def _listed(vehicle, source):
    """(Part V Section A for the vehicle, whether the equipment alone would use another convention)."""
    if "prior_allowed" in vehicle:
        return form4562_listed_property.section_a_later([vehicle]), False
    elected = source.get("section179", {}).get("eligible", {})
    items = [(a["placed"], Decimal(a["basis"]) - Decimal(elected.get(a["id"], "0"))) for a in source["assets"]
             if a["placed"] >= "2025"]
    own = (vehicle["placed_in_service"], Decimal(vehicle["cost"]) * Decimal(vehicle["business_investment_pct"]) / 100)
    late = _last_quarter([*items, own])
    quarter = (int(own[0][5:7]) + 2) // 3
    row = {**vehicle, "convention": f"mid_quarter_q{quarter}" if late else "half_year"}
    return form4562_listed_property.section_a([row]), bool(items) and late != _last_quarter(items)


def figure(q, checked, income_with):
    """{"total", "yearly", "source", "names", "form"}: `income_with(other)` is line 11 income after the other depreciation."""
    assets, entry, names, vehicle = checked
    source = {"reviewed": True, "assets": assets}
    listed, changes = (None, False)
    if entry:
        source["section179"] = {**entry, "active_income": "0"}
    if vehicle:
        listed, changes = _listed(vehicle, source)
    part_five = Decimal(listed["line28"]) if listed else Decimal(0)
    if entry:
        # The other depreciation doesn't depend on the limit, so figure it first and then the limit.
        trial = {**source, "section179": {**entry, "active_income": "999999999"}}
        fields, total = corporate_4562.compute(trial)
        other = total - fields[SECTION_179] + part_five
        source["section179"] = {**entry, "active_income": f"{max(income_with(other), Decimal(0)):.2f}"}
    fields, total = corporate_4562.compute(source) if assets or entry else ({PRIOR: Decimal(0)}, Decimal(0))
    groups = sum((fields.get(box, Decimal(0)) for box in GROUPS), Decimal(0))
    if groups and changes:
        raise _no("With the vehicle, the equipment changes between the half-year and mid-quarter convention, which is not figured here.",
                  "Prepare Form 4562 by hand.")
    if listed:
        groups += part_five - Decimal(listed["line25"])
    if groups and q["business"]["started_in_2025"]:
        raise _no("Yearly depreciation in the year a business started may need the short tax year rules, which are not figured here.",
                  "Prepare Form 4562 by hand.")
    return {"total": total + part_five, "yearly": fields[PRIOR] + groups, "source": source if assets or entry else None,
            "names": names, "listed": listed, "form": bool(entry or listed or q["depreciation"]["equipment_2025"])}


def _part_five(driven, listed):
    """Part V for the one vehicle; `listed` is None on the standard mileage rate or a lease."""
    percent = _percent(driven)
    first = 3 if percent > 50 else 30  # the first box of line 26 or line 27
    year, month, day = driven["placed_in_service"].split("-")
    miles = [driven[name] for name in ("business_miles", "commuting_miles", "other_miles")]
    row = ["Vehicle", f"{month}/{day}/{year}", f"{percent:.2f}"]
    out = {"cb1": "X", "cb3" if driven["evidence_is_written"] else "cb4": "X", "cb20": "X",  # the owner drives it
           "cb8" if driven["available_off_duty"] else "cb9": "X", "cb32" if driven["another_vehicle"] else "cb33": "X",
           **dict(zip(("w54", "w60", "w66", "w72"), map(str, [*miles, sum(miles)])))}
    if listed:
        figured = (listed["line26"] or listed["line27"])[0]
        method = figured["g"] if percent > 50 else figured["g"].removeprefix("S/L-")  # line 27 prints S/L
        row = [figured["a"], *row[1:], figured["d"], figured["e"], figured["f"], method, figured["h"]]
        out.update({"28": listed["line28"], "21": listed["line28"]})
        if Decimal(listed["line25"]):
            out["25"] = listed["line25"]
    out.update({f"w{first + n}": text for n, text in enumerate(row)})
    return {(2, key): text for key, text in out.items()}


def print_values(equipment, header, activity, driven=None):
    """Form 4562 with each item's description in place of its short id; `driven` is the business vehicle."""
    values = form4562(equipment["source"], None, None, activity)
    out = {key: equipment["names"].get(str(text), str(text)) if key in ((1, "w4"), (1, "w7")) else str(text)
           for key, text in values.items()}
    out.update(_translate("4562", {1: {1: header["name"], 2: activity, 3: header["ein"]}}))
    if driven:
        out.update(_part_five(driven, equipment["listed"]))
    out[2, "22"] = f"{equipment['total']:.2f}"
    return out
