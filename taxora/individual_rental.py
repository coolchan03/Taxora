"""Up to three rental properties on a 2025 Form 1040 filing copy: Schedule E Part I, Schedule 1 line 5 and their forms.

`schedule_e` adds the lines. Sources: f1040se--2025.pdf; the 2025 Instructions for Schedule E (line 18: when Form 4562 is
attached; line 22: when Form 8582 is not) and for Form 8582 (line 6 and Parts IV to VIII), read as stored web copies on 2027-01-01;
f8582--2025.pdf.

A loss is allowed in full without Form 8582 when the rentals are actively managed and are the only passive activities,
nothing is carried over, the net loss is $25,000 or less and modified adjusted gross income is $100,000 or less.
Otherwise `form8582` and `form8582_allocation` limit it. That income leaves out the rentals, taxable social security, and
the IRA, student loan and half of self-employment tax deductions. Form 6251: all the depreciation and every loss carried
over count as the adjustment, which is more than the true amount.

Line 18: a building first rented in 2025 is depreciated here by the steps in the 2025 Instructions for Form 4562, column (g)
(stored web copy): straight line over 27.5 or 39 years, from the middle of the month. For anything older it is the preparer's
figure from the depreciation schedule, because a building on the optional tables has to stay on them. Appliances, carpets and
furniture bought after January 19, 2025 get the 100% special allowance (`bonus_depreciation`), so nothing is left to spread.

Refused rather than guessed: other passive activities and credits, personal use, vacation rentals, land, royalties, car
expenses, appliances bought earlier, new appliances beside new business equipment (one mid-quarter test covers both) and other property first depreciated in 2025, a rental that is a qualified business, and a sale.
"""
from decimal import ROUND_HALF_UP, Decimal

from . import bonus_depreciation
from .business_attachments import _translate
from .corporate_filing import mail_problems
from .form8582 import form8582
from .form8582_allocation import allocate_8582
from .individual_equipment import _day
from .individual_schedules import _no, _whole_amount, header
from .schedule_e import EXPENSE_LINES, schedule_e_part1
from .text_fit import too_wide

FACTS = ("actively_managed_every_property", "rentals_are_the_only_passive_activities_and_there_are_no_passive_credits",
         "all_amounts_at_risk", "no_personal_use", "no_hotel_style_services_or_average_stays_of_seven_days_or_less",
         "no_car_expenses", "nothing_else_first_depreciated_in_2025_and_no_section_179_or_amortization",
         "not_a_trade_or_business_for_the_qualified_business_deduction", "not_rented_to_the_filers_own_business",
         "no_rental_property_sold_in_2025")
PARTS = {"properties", "made_1099_payments", "facts"}
TYPES = ("1", "2", "4")  # single family, multi-family, commercial
COSTS = (*EXPENSE_LINES, "19")
PROPERTY = {"address", "type", "fair_rental_days", "rents"}
PRIOR = "prior_unallowed_loss"
APPLIANCES = "new_appliances"
BUILDING = {"building_first_rented", "building_basis"}
# By type: the recovery period, and the Form 4562 line 19i or 19j boxes for columns (b), (c) and (g).
RECOVERY = {"1": ("27.5", "w58", "w59", "w63"), "2": ("27.5", "w58", "w59", "w63"), "4": ("39", "w70", "w71", "w75")}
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


def _building(row, where):
    """The 2025 depreciation of a building first rented in 2025, or None without one."""
    if not BUILDING & set(row):
        return None
    if not BUILDING <= set(row):
        raise _no(f"{where} needs both building_first_rented and building_basis, or neither.")
    placed = _day(row["building_first_rented"], f"{where} building_first_rented")
    if placed.year != 2025:
        raise _no(f"{where} building_first_rented must be in 2025.", "Enter the depreciation of an older building on line 18.")
    basis = _whole_amount(row["building_basis"], f"{where} building_basis")
    if not basis:
        raise _no(f"{where} building_basis must be more than zero.")
    half_months = 25 - 2 * placed.month  # the middle of the first month to the end of the year
    deduction = (basis * half_months / (24 * Decimal(RECOVERY[row["type"]][0]))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return {"placed": placed, "basis": basis, "deduction": deduction, "type": row["type"]}


def _property(row, n):
    where = f"rentals property {n}"
    if type(row) is not dict or PROPERTY - set(row) or set(row) - PROPERTY - {PRIOR, APPLIANCES} - BUILDING - set(COSTS):
        raise _no(f"{where} needs {', '.join(sorted(PROPERTY))} and takes only expense lines 5 to 19, {PRIOR}, {APPLIANCES}, "
                  "building_first_rented and building_basis.")
    _text(row["address"], f"{where} address", 505, 9)
    if row["type"] not in TYPES:
        raise _no(f"{where} type must be 1 (single family), 2 (multi-family) or 4 (commercial).",
                  "Prepare Schedule E by hand for another kind of property.")
    days = row["fair_rental_days"]
    if type(days) is not int or not 1 <= days <= 365:
        raise _no(f"{where} fair_rental_days must be 1 to 365.")
    costs = {line: _whole_amount(row[line], f"{where} line {line}") for line in COSTS if line in row}
    rents = _whole_amount(row["rents"], f"{where} rents")
    building = _building(row, where)
    if building:
        if "18" in costs:
            raise _no(f"{where} line 18 is figured from the building first rented in 2025.", "Leave out line 18.")
        costs["18"] = building["deduction"]
    older = Decimal(0) if building else costs.get("18", Decimal(0))
    appliances = _whole_amount(row.get(APPLIANCES, "0"), f"{where} {APPLIANCES}")
    if appliances:
        appliances = bonus_depreciation.allowance(2025, f"{appliances:.2f}", acquired_after_jan19_2025=True,
                                                  long_production_or_aircraft=False)
        costs["18"] = costs.get("18", Decimal(0)) + appliances
    prior = _whole_amount(row.get(PRIOR, "0"), f"{where} {PRIOR}")
    return {"name": "ABC"[n - 1], "rents": f"{rents:.2f}", "expenses": {line: f"{v:.2f}" for line, v in costs.items()},
            "prior_unallowed": f"{prior:.2f}", "current": rents - sum(costs.values()), "building": building,
            "appliances": appliances, "older": older}


def _limit(rows, status, modified_income, year=2025):
    """Set line 22 of each row; return the Form 8582 lines, or None when it isn't needed."""
    net, prior = sum(row["current"] for row in rows), sum(Decimal(row["prior_unallowed"]) for row in rows)
    available = {row["name"]: max(-row["current"], Decimal(0)) + Decimal(row["prior_unallowed"]) for row in rows}
    form, parts, allowed = None, None, dict(available)
    if prior or net < 0 and (-net > LOSS_LIMIT or modified_income > INCOME_LIMIT):
        total = lambda amounts: f"{sum(amounts, Decimal(0)):.2f}"
        magi = f"{max(modified_income, Decimal(0)):.2f}"
        form = {"1a": total(max(row["current"], Decimal(0)) for row in rows),
                "1b": total(max(-row["current"], Decimal(0)) for row in rows), "1c": f"{prior:.2f}", "6": magi}
        form.update(form8582(filing_status=status, magi=magi, rental_income=form["1a"], rental_loss=f"-{form['1b']}",
                             rental_prior=f"-{form['1c']}", other_income="0", other_loss="0", other_prior="0", tax_year=year))
        parts = allocate_8582(filing_status=status, magi=magi, activities=[
            {"name": row["name"], "kind": "rental", "current": f"{row['current']:.2f}", "prior": row["prior_unallowed"]} for row in rows])
        allowed.update({row["name"]: Decimal(row["col_c"]) for row in parts["part8"]})
        form["parts"] = parts
    for row in rows:
        row["line22"] = f"{allowed[row['name']]:.2f}" if available[row["name"]] else None
    return form


def figure(q, modified_income):
    """{"net", "rows", "part1", "form8582", "most_amt"} for the rentals, or None without the entry."""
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
    business = q.get("depreciation", {})
    if any(row["appliances"] for row in rows) and (business.get("equipment_2025") or "acquired" in business.get("vehicle", {})):
        raise _no("New appliances for a rental and new equipment for a business share one mid-quarter test, which is not figured here.",
                  "Prepare the Forms 4562 by hand.")
    form = _limit(rows, q["filing_status"], modified_income)
    part1 = schedule_e_part1(rows)
    return {"net": Decimal(part1["line26"]), "rows": rows, "part1": part1, "form8582": form,
            "most_amt": sum((Decimal(row["expenses"].get("18", "0")) + Decimal(row["prior_unallowed"]) for row in rows), Decimal(0))}


def _form_8582(q, rent):
    """Form 8582 for the rentals. The form prints the parentheses on lines 1b and 1c and the 1.00 ratio totals."""
    form, rows = rent["form8582"], rent["rows"]
    zero, parts = Decimal(0), form["parts"]
    out = dict(zip(((1, "w1"), (1, "w2")), header(q)))
    out.update({(1, "1a"): form["1a"], (1, "1b"): form["1b"], (1, "w3"): form["1c"]})  # w3 is line 1c
    out.update({(1, "1d"): form["line1d"], (1, "3"): form["line3"]})

    def fill(page, first, step, table):
        for n, cells in enumerate(table):
            out.update({(page, f"w{first + step * n + i}"): text for i, text in enumerate(cells) if text is not None})

    def total(box, amounts):
        out[box] = f"{sum(map(Decimal, amounts), zero):.2f}"

    table = []
    for row in rows:
        now, prior = row["current"], Decimal(row["prior_unallowed"])
        cells = (max(now, zero), max(-now, zero), prior, max(now - prior, zero), max(prior - now, zero))
        table.append([f"Rental property {row['name']}", *(f"{v:.2f}" for v in cells)])
    fill(1, 4, 6, table)
    for n in range(1, 4):  # the totals of columns (d) and (e) are shaded
        total((1, f"w{33 + n}"), [cells[n] for cells in table])
    if form["all_allowed"]:
        return out
    out.update({(1, line): form["line" + line] for line in ("4", "5", "9", "10")})
    out.update({(1, "6"): form["6"], (1, "11"): parts["line11"]})
    if Decimal(form["line7"]) > 0:
        out.update({(1, line): form["line" + line] for line in ("7", "8")})
    names = lambda row: [f"Rental property {row['name']}", "Sch. E, line 22"]
    if Decimal(form["line9"]):
        fill(2, 36, 6, [[*names(r), r["col_a"], r["ratio"], r["col_c"], r["col_d"]] for r in parts["part6"]])
        for box, column in (("w66", "col_a"), ("w68", "col_c"), ("w69", "col_d")):
            total((2, box), [r[column] for r in parts["part6"]])
    left = sum((Decimal(r["col_a"]) for r in parts["part7"]), zero)
    if left:
        fill(2, 70, 5, [[*names(r), r["col_a"], f"{Decimal(r['col_a']) / left:.4f}", r["col_c"]] for r in parts["part7"]])
        total((2, "w95"), [r["col_a"] for r in parts["part7"]])
        total((2, "w97"), [r["col_c"] for r in parts["part7"]])
    fill(2, 98, 5, [[*names(r), r["col_a"], r["col_b"], r["col_c"]] for r in parts["part8"]])
    for box, column in (("w123", "col_a"), ("w124", "col_b"), ("w125", "col_c")):
        total((2, box), [r[column] for r in parts["part8"]])
    return out


def print_values(q, rent):
    """{form: values} for Schedule E and, when they are needed, Form 8582 and a Form 4562 for each property with something new."""
    out = {"1040se": _schedule_e(q, rent)}
    if rent["form8582"]:
        out["8582"] = _form_8582(q, rent)
    sheets = [_form_4562(q, row) for row in rent["rows"] if row["building"] or row["appliances"]]
    if sheets:
        out["4562"] = sheets
    return out


def _form_4562(q, row):
    name, ssn = header(q)
    building = row["building"]
    out = {**_translate("4562", {1: {1: name, 2: f"Rental property {row['name']}", 3: ssn}}), (2, "22"): row["expenses"]["18"]}
    for line, amount in (("14", row["appliances"]), ("17", row["older"])):
        if amount:
            out[1, line] = f"{amount:.2f}"
    if building:
        _, month, basis, deduction = RECOVERY[building["type"]]
        out.update({(1, month): f"{building['placed']:%m/%Y}", (1, basis): f"{building['basis']:.2f}",
                    (1, deduction): f"{building['deduction']:.2f}"})
    return out


def _schedule_e(q, rent):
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
