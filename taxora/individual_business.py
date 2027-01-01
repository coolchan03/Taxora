"""One sole proprietorship on the 2025 Form 1040 filing copy: Schedules C, SE, 1 and 2 and Form 8995.

The amounts come from `schedule_c`, `schedule_se` and the return engine's Form 8995 worksheet; this module
checks the entries and places the results. Sources: f1040sc--2025.pdf, f1040sse--2025.pdf, f8995--2025.pdf,
f1040s1--2025.pdf and f1040s2--2025.pdf.

Line 30 and Form 8829 come from `individual_home`; line 13 and Form 4562 come from `individual_equipment`.

A loss is taken in full only when all of the investment is at risk (line 32a), the owner materially participated and
the rest of the return's income is at least as large. It lowers earned income and carries to 2026 on Form 8995.

Refused rather than guessed: a loss that needs Form 6198, Form 461 or a net operating loss computation, inventory, a statutory employee, and the health insurance and retirement plan deductions.
"""
import re
from datetime import date
from decimal import Decimal

from . import individual_equipment as equipment, individual_home as home
from .corporate_filing import mail_problems
from .individual_schedules import _no, _whole_amount, header
from .schedule_c import EXPENSE_LINES, PRINTED_OTHER_EXPENSE_ROWS, schedule_c
from .schedule_se import schedule_se
from .text_fit import too_wide

FACTS = ("materially_participated", "no_inventory_or_cost_of_goods", "no_home_office", "no_depreciation_or_form_4562",
         "not_a_statutory_employee", "income_is_qualified_business_income", "no_qbi_loss_carried_forward",
         "no_health_insurance_or_retirement_plan_deduction")
REQUIRED = {"owner", "profession", "code", "name", "ein", "address", "accounting_method", "started_in_2025",
            "made_1099_payments", "gross_receipts", "returns", "expenses", "other_expenses",
            "social_security_wages", "facts"}
OPTIONAL = {"will_file_1099s", "vehicle", "home_office", "home_expenses", "loss_all_at_risk"}
LOSS_LIMIT = Decimal("200000")  # well under the amount that calls for Form 461, so a larger loss is refused, not figured
LINES = tuple(line for line in EXPENSE_LINES if line != "13")  # line 13 is depreciation, from Form 4562
VEHICLE_MILES = ("business_miles", "commuting_miles", "other_miles")
VEHICLE_ANSWERS = {"available_off_duty": ("cb6", "cb7"), "another_vehicle": ("cb8", "cb9"),
                   "evidence_is_written": ("cb12", "cb13")}
VEHICLE = {"placed_in_service", *VEHICLE_MILES, *VEHICLE_ANSWERS}
SAME_ADDRESS = "same as the return"  # line E may then be left blank
# Schedule C Part V boxes: (description, amount) for each printed row.
OTHER_ROWS = (("w7", "w25"), *((f"w{n}", f"w{n + 1}") for n in range(9, 25, 2)))
SE_LINES = ("2", "3", "4a", "4c", "6", "8a", "8d", "9", "10", "11", "12", "13")
QBI_LINES = ("2", "4", "5", "10", "11", "12", "13", "14", "15", "16")
MEDICARE_LIMIT = Decimal("200000")


def _answers(given, names, where):
    for name in names:
        if type(given.get(name)) is not bool:
            raise _no(f"{where} {name} must be true or false.")


def _vehicle(given):
    if type(given) is not dict or set(given) != VEHICLE:
        raise _no("business vehicle needs exactly: " + ", ".join(sorted(VEHICLE)) + ".")
    _answers(given, VEHICLE_ANSWERS, "business vehicle")
    try:
        start = date.fromisoformat(given["placed_in_service"])
    except (TypeError, ValueError):
        raise _no("business vehicle placed_in_service must be a date as YYYY-MM-DD.") from None
    if start > date(2025, 12, 31):
        raise _no("business vehicle placed_in_service is after 2025.")
    if any(type(given[miles]) is not int or not 0 <= given[miles] <= 999999 for miles in VEHICLE_MILES) \
            or not given["business_miles"]:
        raise _no("business vehicle miles must be whole numbers, with at least one business mile.")
    return {"line43": given["placed_in_service"], "miles_business": given["business_miles"],
            "miles_total": sum(given[miles] for miles in VEHICLE_MILES), "evidence": True,
            "other_vehicle": given["another_vehicle"], "available_off_duty": given["available_off_duty"]}


def _check_text(q, given):
    """Everything printed as text: it must be there, be mailable and fit its box."""
    problems = []
    for name in ("profession", "name", "ein", "code"):
        if not isinstance(given[name], str):
            raise _no(f"business {name} must be text.")
    if not given["profession"].strip():
        problems.append("business profession is missing")
    if not re.fullmatch(r"\d{6}", given["code"]):
        problems.append("business code must be the six digits from the Schedule C instructions")
    if given["ein"] and not re.fullmatch(r"\d{2}-?\d{7}", given["ein"]):
        problems.append("business ein must have nine digits, or be blank")
    text = [("profession", given["profession"], 329), ("name", given["name"], 410)]  # 329: the Form 8995 box
    if given["address"] != SAME_ADDRESS:
        address = given["address"]
        if type(address) is not dict or set(address) != {"street", "city_state_zip"} \
                or any(not isinstance(v, str) or not v.strip() for v in address.values()):
            raise _no(f"business address needs street and city_state_zip, or '{SAME_ADDRESS}'.")
        text += [(part, value, 346) for part, value in address.items()]
    text += [(f"other expense {n} name", row["name"], 425) for n, row in enumerate(given["other_expenses"], 1)]
    problems += [f"business {p}" for p in mail_problems(None, {label: value for label, value, _ in text})]
    problems += too_wide([(f"business {label}", value, width) for label, value, width in text], 9)
    if problems:
        raise _no("; ".join(problems) + ".")


def figure(q, income):
    """{"c", "se", "profit", "half"} for the business, or None without one."""
    if "business" not in q:
        equipment.check(q)  # refuses equipment without a business
        return None
    given = q["business"]
    if type(given) is not dict or REQUIRED - set(given) or set(given) - REQUIRED - OPTIONAL:
        wrong = sorted(REQUIRED - set(given) or set(given) - REQUIRED - OPTIONAL) if type(given) is dict else ["entries"]
        raise _no("business is missing or doesn't take: " + ", ".join(wrong) + ".",
                  "Use: " + ", ".join(sorted(REQUIRED)) + "; and when they apply " + ", ".join(sorted(OPTIONAL)) + ".")
    if given["owner"] not in ("taxpayer", "spouse") or given["owner"] not in q:
        raise _no("business owner must be taxpayer, or spouse on a joint return.")
    facts = given["facts"]
    given_instead = {"no_home_office": bool(home.ENTRIES & set(given)), "no_depreciation_or_form_4562": "depreciation" in q}
    for fact, entered in given_instead.items():
        if entered and type(facts) is dict and facts.get(fact) is not False:
            raise _no(f"business {fact} must be false when that entry is given.")
    expected = {fact: not given_instead.get(fact) for fact in FACTS}
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not expected[fact]]
    if wrong or set(facts) != set(FACTS):
        raise _no("A filing copy needs these business facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise the return needs a form or computation this printer does not produce.")
    if given["accounting_method"] not in ("cash", "accrual"):
        raise _no("business accounting_method must be cash or accrual.")
    _answers(given, ("started_in_2025", "made_1099_payments"), "business")
    if given["made_1099_payments"] != ("will_file_1099s" in given):
        raise _no("business will_file_1099s is needed exactly when made_1099_payments is true.")
    if given["made_1099_payments"]:
        _answers(given, ("will_file_1099s",), "business")
    expenses, others = given["expenses"], given["other_expenses"]
    if type(expenses) is not dict or set(expenses) - set(LINES):
        unknown = ", ".join(sorted(set(expenses) - set(LINES))) if type(expenses) is dict else ""
        raise _no(f"business expenses can't take line {unknown}.",
                  "Use the Schedule C line numbers " + ", ".join(LINES) + ". Depreciation goes in the depreciation entry.")
    if type(others) is not list or any(type(row) is not dict or set(row) != {"name", "amount"}
                                       or not isinstance(row["name"], str) or not row["name"].strip() for row in others):
        raise _no("business other_expenses is a list of rows with name and amount.")
    if len(others) > PRINTED_OTHER_EXPENSE_ROWS:
        raise _no("Schedule C Part V has nine rows; more need a statement this printer does not produce.")
    _check_text(q, given)
    amounts = {line: _whole_amount(value, f"business expenses line {line}") for line, value in expenses.items()}
    if bool(amounts.get("9")) != ("vehicle" in given):
        raise _no("business vehicle is needed exactly when line 9 has car and truck expenses.")
    entries = dict(gross_receipts=f"{_whole_amount(given['gross_receipts'], 'gross_receipts'):.2f}",
                   returns=f"{_whole_amount(given['returns'], 'returns'):.2f}", other_income="0", cogs="0",
                   expenses={line: f"{value:.2f}" for line, value in amounts.items()}, line27a="0",
                   other_expenses=[(row["name"], f"{_whole_amount(row['amount'], 'other expense'):.2f}") for row in others],
                   vehicle=_vehicle(given["vehicle"]) if "vehicle" in given else None)
    gear = equipment.check(q)

    def figured(depreciation):
        """Schedule C with this much on line 13, and its home office or None."""
        taken = {**entries, "expenses": {**entries["expenses"], **({"13": f"{depreciation:.2f}"} if depreciation else {})}}
        first = schedule_c(**taken, home_office="0")
        office = home.figure(q, first)
        if not office:
            return first, None
        return schedule_c(**taken, home_office=f"{office['amount']:.2f}", simplified_method=not office["form"],
                          form8829=bool(office["form"])), office

    if gear:
        gear = equipment.figure(q, gear, lambda other: Decimal(figured(other)[0]["line31"]) + income["wages"])
    c, office = figured(gear["total"] if gear else 0)
    profit = Decimal(c["line31"])
    if (profit < 0) != (given.get("loss_all_at_risk") is True) or "loss_all_at_risk" in given and profit >= 0:
        raise _no("business loss_all_at_risk must be true exactly when the business has a loss"
                  f" (Schedule C line 31 is {profit:,.2f}).",
                  "A loss with some investment not at risk needs Form 6198, which is not printed.")
    if profit < -LOSS_LIMIT:
        raise _no("A business loss over $200,000 may be limited by Form 461, which is not printed.")
    wages = _whole_amount(given["social_security_wages"], "business social_security_wages")
    if wages and not income["medicare_wages"]:
        raise _no("business social_security_wages is given but the return has no W-2 wages.",
                  "Enter the owner's own W-2 boxes 3 and 7, or 0.")
    if wages > income["medicare_wages"]:
        raise _no("business social_security_wages can't be more than medicare_wages.")
    se = schedule_se(line_1a="0", line_1b="0", line_2=c["line31"], line_5a="0", line_8a=f"{wages:.2f}", line_8b="0",
                     line_8c="0", optional_method=False)
    if income["medicare_wages"] + Decimal(se["lines"]["6"]) > MEDICARE_LIMIT:
        raise _no("Wages and business earnings over $200,000 call for Form 8959, which is not printed.")
    return {"c": c, "se": se, "office": office, "equipment": gear, "profit": profit, "half": Decimal(se["lines"]["13"])}


def engine_inputs(trade):
    """The `form1040_from_data` arguments for the business, {} without one."""
    if trade is None:
        return {}
    return {"schedule_c": trade["c"], "schedule_se": trade["se"],
            "qbi": {"trades": [{"qbi": f"{trade['profit'] - trade['half']:.2f}"}]}}


def _ssn(person):
    digits = person["ssn"].replace("-", "")
    return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


def _schedule_c_values(q, trade):
    given, c = q["business"], trade["c"]
    owner = q[given["owner"]]
    out = {(1, "w1"): f"{owner['first'].strip()} {owner['last'].strip()}", (1, "w2"): _ssn(owner),
           (1, "w3"): given["profession"].strip(), (1, "w4"): given["code"],
           (1, "cb1" if given["accounting_method"] == "cash" else "cb2"): "X", (1, "cb4"): "X",
           (1, "cb7" if given["made_1099_payments"] else "cb8"): "X"}
    if given["name"].strip():
        out[1, "w5"] = given["name"].strip()
    if given["ein"]:
        out[1, "w6"] = given["ein"].replace("-", "")
    if given["address"] != SAME_ADDRESS:
        out[1, "w7"], out[1, "w8"] = (given["address"][k].strip() for k in ("street", "city_state_zip"))
    if given["started_in_2025"]:
        out[1, "cb6"] = "X"
    if given["made_1099_payments"]:
        out[1, "cb9" if given["will_file_1099s"] else "cb10"] = "X"
    amounts = {"1": given["gross_receipts"], "2": given["returns"], **given["expenses"]}
    if trade["equipment"]:
        amounts["13"] = trade["equipment"]["total"]
    out.update({(1, line): f"{Decimal(str(v)):.2f}" for line, v in amounts.items() if Decimal(str(v))})
    out.update({(1, line): c["line" + line] for line in ("3", "5", "7", "28", "29", "31")})
    if "home_office" in given:
        out[1, "w10"], out[1, "w11"] = (str(given["home_office"][k]) for k in ("home_square_feet", "office_square_feet"))
    if trade["office"] and trade["office"]["amount"]:
        out[1, "30"] = f"{trade['office']['amount']:.2f}"
    if trade["profit"] < 0:
        out[1, "cb12"] = "X"   # line 32a, all investment is at risk
    if given["other_expenses"]:
        for (name, amount), row in zip(OTHER_ROWS, given["other_expenses"]):
            out[2, name], out[2, amount] = row["name"].strip(), f"{Decimal(str(row['amount'])):.2f}"
        out[1, "27b"] = out[2, "48"] = c["line27b"]
    if "vehicle" in given and not (trade["equipment"] and trade["equipment"]["form"]):  # else Form 4562 Part V has it
        car = given["vehicle"]
        year, month, day = car["placed_in_service"].split("-")
        out.update({(2, "w1"): month, (2, "w2"): day, (2, "w3"): year, (2, "cb10"): "X"})
        out.update({(2, box): str(car[miles]) for box, miles in zip(("w4", "w5", "w6"), VEHICLE_MILES)})
        out.update({(2, yes if car[answer] else no): "X" for answer, (yes, no) in VEHICLE_ANSWERS.items()})
    return out


def print_values(q, trade, qbi):
    """{form: {(page, map key): text}} for the business's schedules; `qbi` is the figured Form 8995."""
    given, se = q["business"], trade["se"]["lines"]
    owner = q[given["owner"]]
    top = dict(zip(((1, "w1"), (1, "w2")), header(q)))
    profit, half, tax = (f"{v:.2f}" for v in (trade["profit"], trade["half"], Decimal(se["12"])))
    out = {"1040sc": _schedule_c_values(q, trade), "1040s1": {**top, (1, "3"): profit, (1, "10"): profit}}
    if trade["equipment"] and trade["equipment"]["form"]:
        out["4562"] = equipment.print_values(trade["equipment"], {"name": top[1, "w1"], "ein": _ssn(owner)},
                                             given["profession"].strip(), given.get("vehicle"))
    if trade["office"] and trade["office"]["form"]:
        out["8829"] = {(1, "w1"): f"{owner['first'].strip()} {owner['last'].strip()}", (1, "w2"): _ssn(owner),
                       **home.form_8829(trade["office"]["form"])}
    if not trade["se"]["stop"]:  # under $400 of net earnings there is no tax and no Schedule SE
        out["1040s1"].update({(2, "15"): half, (2, "26"): half})
        out["1040s2"] = {**top, (1, "4"): tax, (2, "21"): tax}
        lines = {**se, "2": profit}
        out["1040sse"] = {(1, "w1"): _ssn(owner), (1, "w2"): f"{owner['first'].strip()} {owner['last'].strip()}",
                          **{(1, line): lines[line] for line in SE_LINES}}
    lines = {str(k): v for k, v in qbi["line_candidates"].items()}
    lines["16"] = lines["16"].lstrip("-")  # the form prints the parentheses
    out["8995"] = {**top, (1, "w3"): given["name"].strip() or given["profession"].strip(),
                   (1, "w4"): given["ein"] or _ssn(owner), (1, "w5"): lines["2"],
                   **{(1, line): lines[line] for line in QBI_LINES}}
    return out
