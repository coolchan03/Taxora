"""Up to three rental properties on a 2025 Form 1040 filing copy: Schedule E Part I and Schedule 1 line 5.

`schedule_e` adds the lines. Sources: f1040se--2025.pdf; the 2025 Instructions for Schedule E (line 18: when Form 4562 is
attached; line 22: when Form 8582 is not), read as a stored web copy on 2027-01-01; f8582--2025.pdf lines 5 to 8.

A loss is allowed in full without Form 8582 when the rentals are actively managed and are the only passive activities,
nothing is carried over, the net loss is $25,000 or less and modified adjusted gross income is $100,000 or less. That
income leaves out the rentals, taxable social security, and the IRA, student loan and half of self-employment tax
deductions. Form 6251 line 2l: all the depreciation counts as the adjustment, which is more than the true amount.

Line 18 is the preparer's figure from the depreciation schedule; the percentages for buildings are not built in.

Refused rather than guessed: larger or limited losses (Form 8582), personal use, vacation rentals, land, royalties, car
expenses and property first depreciated in 2025 (Form 4562), a rental that is a qualified business, and a sale.
"""
from decimal import Decimal

from .corporate_filing import mail_problems
from .individual_schedules import _no, _whole_amount, header
from .schedule_e import EXPENSE_LINES, schedule_e_part1
from .text_fit import too_wide

FACTS = ("actively_managed_every_property", "rentals_are_the_only_passive_activities_with_nothing_carried_over",
         "all_amounts_at_risk", "no_personal_use", "no_hotel_style_services_or_average_stays_of_seven_days_or_less",
         "no_car_expenses", "nothing_first_depreciated_in_2025_and_no_section_179_or_amortization",
         "not_a_trade_or_business_for_the_qualified_business_deduction", "not_rented_to_the_filers_own_business",
         "no_rental_property_sold_in_2025")
PARTS = {"properties", "made_1099_payments", "facts"}
TYPES = ("1", "2", "4")  # single family, multi-family, commercial
COSTS = (*EXPENSE_LINES, "19")
PROPERTY = {"address", "type", "fair_rental_days", "rents"}
LOSS_LIMIT, INCOME_LIMIT = Decimal(25000), Decimal(100000)
ADDRESS_BOXES, TYPE_BOXES, DAY_BOXES = ("w3", "w4", "w5"), ("w6", "w9", "w12"), (("w7", "w8"), ("w10", "w11"), ("w13", "w14"))
# The boxes of each line for properties A, B and C.
COLUMNS = {"3": ("3", "w16", "w17"), **{str(n): (str(n), f"w{10 + 2 * n}", f"w{11 + 2 * n}") for n in range(5, 19)},
           "19": ("19", "w49", "w50"), "20": ("20", "w51", "w52"), "21": ("21", "w53", "w54"), "22": ("22", "w55", "w56")}


def _text(text, name, width, size):
    if type(text) is not str or not text.strip():
        raise _no(f"{name} is missing.")
    problems = mail_problems(None, {name: text}) + too_wide([(name, text, width)], size)
    if problems:
        raise _no("; ".join(problems) + ".")


def _property(row, n):
    where = f"rentals property {n}"
    if type(row) is not dict or PROPERTY - set(row) or set(row) - PROPERTY - set(COSTS):
        raise _no(f"{where} needs {', '.join(sorted(PROPERTY))} and takes only expense lines 5 to 19.")
    _text(row["address"], f"{where} address", 505, 9)
    if row["type"] not in TYPES:
        raise _no(f"{where} type must be 1 (single family), 2 (multi-family) or 4 (commercial).",
                  "Prepare Schedule E by hand for another kind of property.")
    days = row["fair_rental_days"]
    if type(days) is not int or not 1 <= days <= 365:
        raise _no(f"{where} fair_rental_days must be 1 to 365.")
    costs = {line: _whole_amount(row[line], f"{where} line {line}") for line in COSTS if line in row}
    rents = _whole_amount(row["rents"], f"{where} rents")
    loss = max(sum(costs.values()) - rents, Decimal(0))
    return {"name": "ABC"[n - 1], "rents": f"{rents:.2f}", "expenses": {line: f"{v:.2f}" for line, v in costs.items()},
            "line22": f"{loss:.2f}" if loss else None}


def figure(q):
    """{"net", "rows", "part1", "depreciation"} for the rentals, or None without the entry."""
    if "rentals" not in q:
        return None
    given = q["rentals"]
    if type(given) is not dict or set(given) - {"will_file_1099s", "other_expense"} != PARTS:
        raise _no("rentals needs exactly: " + ", ".join(sorted(PARTS)) + "; will_file_1099s after 1099 payments; "
                  "and other_expense with a line 19 amount.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("rentals needs these facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise prepare Schedule E and its forms by hand.")
    paid = given["made_1099_payments"]
    if type(paid) is not bool or paid != ("will_file_1099s" in given) or type(given.get("will_file_1099s", False)) is not bool:
        raise _no("rentals made_1099_payments must be true or false, with will_file_1099s exactly when it is true.")
    if type(given["properties"]) is not list or not 1 <= len(given["properties"]) <= 3:
        raise _no("rentals takes one to three properties.", "More than three need a second Schedule E, by hand.")
    rows = [_property(row, n) for n, row in enumerate(given["properties"], 1)]
    if any(Decimal(row["expenses"].get("19", "0")) for row in rows) != ("other_expense" in given):
        raise _no("rentals other_expense says what line 19 is, and is given exactly when there is a line 19 amount.")
    if "other_expense" in given:
        _text(given["other_expense"], "rentals other_expense", 150, 9)
    part1 = schedule_e_part1(rows)
    return {"net": Decimal(part1["line26"]), "rows": rows, "part1": part1,
            "depreciation": sum((Decimal(row["expenses"].get("18", "0")) for row in rows), Decimal(0))}


def check_loss(rent, modified_income):
    """Refuse a net loss that Form 8582 could limit."""
    if rent["net"] >= 0:
        return
    if -rent["net"] > LOSS_LIMIT or modified_income > INCOME_LIMIT:
        raise _no("A net rental loss over $25,000, or with modified adjusted gross income over $100,000, needs Form 8582, "
                  "which is not figured here.", "Prepare Form 8582 by hand.")


def print_values(q, rent):
    """Schedule E page 1. The form prints the parentheses on lines 22 and 25."""
    given, part1 = q["rentals"], rent["part1"]
    out = dict(zip(((1, "w1"), (1, "w2")), header(q)))
    out[1, "cb1" if given["made_1099_payments"] else "cb2"] = "X"
    if given["made_1099_payments"]:
        out[1, "cb3" if given["will_file_1099s"] else "cb4"] = "X"
    if "other_expense" in given:
        out[1, "w48"] = given["other_expense"].strip()
    for n, (row, typed, totals) in enumerate(zip(rent["rows"], given["properties"], part1["properties"])):
        fair, personal = DAY_BOXES[n]
        out.update({(1, ADDRESS_BOXES[n]): typed["address"].strip(), (1, TYPE_BOXES[n]): typed["type"],
                    (1, fair): str(typed["fair_rental_days"]), (1, personal): "0"})
        lines = {"3": row["rents"], **{line: v for line, v in row["expenses"].items() if Decimal(v)},
                 "20": totals["line20"], "21": totals["line21"]}
        if totals["line22"]:
            lines["22"] = totals["line22"]
        out.update({(1, COLUMNS[line][n]): value for line, value in lines.items()})
    for line, source in (("23c", "12"), ("23d", "18")):
        out[1, line] = f"{sum(Decimal(row['expenses'].get(source, '0')) for row in rent['rows']):.2f}"
    out[1, "23a"] = part1["line23a"]
    out[1, "23e"] = f"{sum(Decimal(p['line20']) for p in part1['properties']):.2f}"
    for line in ("24", "25"):
        if Decimal(part1["line" + line]):
            out[1, line] = part1["line" + line]
    out[1, "26"] = part1["line26"]
    return out
