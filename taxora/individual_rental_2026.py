"""Up to three rental properties on a 2026 Form 1040 filing copy: Schedule E Part I, Schedule 1 line 5 and Form 8582.

Sources: f1040se--2026.pdf and f8582--2026.pdf; the 2026 Instructions for Schedule E (dated Nov 19, 2026; line 18: when Form 4562
is attached; line 22: when Form 8582 is not) and for Form 8582 (line 6), read as stored web copies on 2027-01-02. The limits are
the ones printed for 2025: $25,000 of loss and $100,000 of income without the form, and $150,000 on line 5.

`individual_rental` has the steps the two years share. Line 13 is split for 2026, and the address has a box for each part.
Line 18 is the preparer's figure from the depreciation schedule. Anything first depreciated in 2026 needs the 2026 Form 4562, which
is not on hand, so it is refused, as is a separate return. Form 6251 takes all the depreciation and every loss carried over as the
adjustment, which is more than the true amount.
"""
import re
from decimal import Decimal

from . import individual_rental as shared
from .individual_schedules import _no, _whole_amount
from .schedule_e import EXPENSE_LINES_BY_YEAR, schedule_e_part1

FACTS = tuple({"nothing_else_first_depreciated_in_2025_and_no_section_179_or_amortization":
               "nothing_first_depreciated_in_2026_and_no_section_179_or_amortization",
               "no_rental_property_sold_in_2025": "no_rental_property_sold_in_2026"}.get(fact, fact) for fact in shared.FACTS)
COSTS = tuple(line for line in (*EXPENSE_LINES_BY_YEAR[2026], "19") if line != "13a")
WIDTHS = {"street": 190, "apt": 54, "city": 125, "state": 61, "zip": 62}        # the boxes of line 1a, in points
NEEDED = {"street", "city", "state", "zip", "type", "fair_rental_days", "rents"}
NEW = (shared.APPLIANCES, *sorted(shared.BUILDING))


def _property(row, n):
    where = f"rentals property {n}"
    if type(row) is dict and set(row) & set(NEW):
        raise _no(f"{where} was first depreciated in 2026, which needs the 2026 Form 4562. That form is not on hand.",
                  "Prepare Form 4562 and Schedule E by hand.")
    if type(row) is dict and "13a" in row:
        raise _no(f"{where} line 13a is interest on a car or truck, and car expenses are not figured here.", "Prepare Schedule E by hand.")
    if type(row) is not dict or NEEDED - set(row) or set(row) - NEEDED - {"apt", shared.PRIOR} - set(COSTS):
        raise _no(f"{where} needs {', '.join(sorted(NEEDED))} and takes only apt, expense lines 5 to 12, 13b and 14 to 19, and {shared.PRIOR}.")
    for name, width in WIDTHS.items():
        if name != "apt" or row.get("apt"):
            shared._text(row[name], f"{where} {name}", width, 9)
    if not re.fullmatch("[A-Z]{2}", row["state"].strip()):
        raise _no(f"{where} state must be two capital letters, such as TX.")
    if row["type"] not in shared.TYPES:
        raise _no(f"{where} type must be 1 (single family), 2 (multi-family) or 4 (commercial).",
                  "Prepare Schedule E by hand for another kind of property.")
    days = row["fair_rental_days"]
    if type(days) is not int or not 1 <= days <= 365:
        raise _no(f"{where} fair_rental_days must be 1 to 365.")
    costs = {line: _whole_amount(row[line], f"{where} line {line}") for line in COSTS if line in row}
    rents, prior = _whole_amount(row["rents"], f"{where} rents"), _whole_amount(row.get(shared.PRIOR, "0"), f"{where} {shared.PRIOR}")
    return {"name": "ABC"[n - 1], "rents": f"{rents:.2f}", "expenses": {line: f"{v:.2f}" for line, v in costs.items()},
            "prior_unallowed": f"{prior:.2f}", "current": rents - sum(costs.values())}


def figure(q, modified_income):
    """{"net", "rows", "part1", "form8582", "most_amt"} for the rentals, or None without the entry."""
    if "rentals" not in q:
        return None
    if q["filing_status"] == "mfs":
        raise _no("Rentals on a separate return have their own limits, which are not figured here.", "Prepare Schedule E and Form 8582 by hand.")
    given = q["rentals"]
    if type(given) is not dict or set(given) - {"will_file_1099s", "other_expense"} != shared.PARTS:
        raise _no("rentals needs exactly: " + ", ".join(sorted(shared.PARTS)) + "; will_file_1099s after 1099 payments; "
                  "and other_expense with a line 19 amount.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("rentals needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Schedule E and its forms by hand.")
    paid = given["made_1099_payments"]
    if type(paid) is not bool or paid != ("will_file_1099s" in given) or type(given.get("will_file_1099s", False)) is not bool:
        raise _no("rentals made_1099_payments must be true or false, with will_file_1099s exactly when it is true.")
    if type(given["properties"]) is not list or not 1 <= len(given["properties"]) <= 3:
        raise _no("rentals takes one to three properties.", "More than three need a second Schedule E, by hand.")
    rows = [_property(row, n) for n, row in enumerate(given["properties"], 1)]
    if any(Decimal(row["expenses"].get("19", "0")) for row in rows) != ("other_expense" in given):
        raise _no("rentals other_expense says what line 19 is, and is given exactly when there is a line 19 amount.")
    if "other_expense" in given:
        shared._text(given["other_expense"], "rentals other_expense", 178, 9)
    form = shared._limit(rows, q["filing_status"], modified_income, 2026)
    part1 = schedule_e_part1(rows, tax_year=2026)
    return {"net": Decimal(part1["line26"]), "rows": rows, "part1": part1, "form8582": form,
            "most_amt": sum((Decimal(row["expenses"].get("18", "0")) + Decimal(row["prior_unallowed"]) for row in rows), Decimal(0))}


def print_values(q, rent):
    """{form: values} for Schedule E and, when it is needed, Form 8582, without the name and number boxes."""
    out = {"1040se": _schedule_e(q["rentals"], rent)}
    if rent["form8582"]:
        out["8582"] = {key: text for key, text in shared._form_8582(q, rent).items() if key not in ((1, "w1"), (1, "w2"))}
    return out


def _schedule_e(given, rent):
    """The form prints the parentheses on lines 22 and 25."""
    part1, rows = rent["part1"], rent["rows"]
    out = {(1, "A.yes" if given["made_1099_payments"] else "A.no"): "X"}
    if given["made_1099_payments"]:
        out[1, "B.yes" if given["will_file_1099s"] else "B.no"] = "X"
    if "other_expense" in given:
        out[1, "19.text"] = given["other_expense"].strip()
    for row, typed, totals in zip(rows, given["properties"], part1["properties"]):
        name = row["name"]
        out.update({(1, f"1a.{name}.{box}"): typed[box].strip() for box in WIDTHS if typed.get(box)})
        out.update({(1, f"1b.{name}"): typed["type"], (1, f"2.{name}.rental_days"): str(typed["fair_rental_days"]),
                    (1, f"2.{name}.personal_days"): "0"})
        lines = {"3": row["rents"], **{line: v for line, v in row["expenses"].items() if Decimal(v)},
                 "20": totals["line20"], "21": totals["line21"]}
        if totals["line22"]:
            lines["22"] = totals["line22"]
        out.update({(1, line if name == "A" else f"{line}.{name}"): value for line, value in lines.items()})
    spent = lambda line: f"{sum(Decimal(row['expenses'].get(line, '0')) for row in rows):.2f}"
    out.update({(1, "23a"): part1["line23a"], (1, "23c"): spent("12"), (1, "23d"): spent("18"),
                (1, "23e"): f"{sum(Decimal(p['line20']) for p in part1['properties']):.2f}", (2, "26"): part1["line26"]})
    out.update({(2, line): part1["line" + line] for line in ("24", "25") if Decimal(part1["line" + line])})
    return out
