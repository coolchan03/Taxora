"""One or two sole proprietorships on the 2025 Form 1040 filing copy: Schedules C, SE, 1 and 2 and Form 8995.

The amounts come from `schedule_c`, `schedule_se` and the return engine's Form 8995 worksheet; this module
checks the entries and places the results. Sources: f1040sc--2025.pdf, f1040sse--2025.pdf, f8995--2025.pdf,
f1040s1--2025.pdf and f1040s2--2025.pdf.

Line 30 and Form 8829 come from `individual_home`; line 13 and Form 4562 come from `individual_equipment`.

A loss is taken in full only when all of the investment is at risk (line 32a), the owner materially participated and
the rest of the return's income is at least as large. It lowers earned income and carries to 2026 on Form 8995.

The owner's SEP contribution is Schedule 1 line 16: at most 20% of profit less half of self-employment tax, or $70,000
(Publication 560, 2025, read as a stored web copy on 2027-01-01). Health insurance is line 17: the worksheet in the Form
1040 instructions, which `schedule1_1040.se_health_insurance` cites. Both lower qualified business income, not earned income.

A second business has the same entries without equipment depreciation, a home office, a SEP or health insurance. One owner's
two businesses share a Schedule SE; spouses with one each file two. Half of the owner's self-employment tax lowers the
qualified business income of each business in proportion to its profit.

Refused rather than guessed: a loss that needs Form 6198, Form 461 or a net operating loss computation, inventory
valued another way or whose count or value changed (both need an explanation attached), a statutory employee, retirement plans other than a SEP,
and the health insurance cases that need Form 7206 or Publication 974.
"""
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from . import individual_equipment as equipment, individual_home as home, individual_qbi as limited
from .corporate_filing import mail_problems
from .diagnostics import DiagnosticError
from .individual_schedules import _no, _whole_amount, header
from .schedule1_1040 import se_health_insurance
from .schedule_c import EXPENSE_LINES, PRINTED_OTHER_EXPENSE_ROWS, schedule_c
from .schedule_se import schedule_se
from .text_fit import too_wide

FACTS = ("materially_participated", "no_inventory_or_cost_of_goods", "no_home_office", "no_depreciation_or_form_4562",
         "not_a_statutory_employee", "income_is_qualified_business_income", "no_qbi_loss_carried_forward",
         "no_health_insurance_or_retirement_plan_deduction")
REQUIRED = {"owner", "profession", "code", "name", "ein", "address", "accounting_method", "started_in_2025",
            "made_1099_payments", "gross_receipts", "returns", "expenses", "other_expenses",
            "social_security_wages", "facts"}
OPTIONAL = {"will_file_1099s", "vehicle", "home_office", "home_expenses", "loss_all_at_risk", "sep",
            "health_insurance", "inventory"}
SECOND_TAKES = REQUIRED | {"will_file_1099s", "vehicle", "loss_all_at_risk", "inventory"}
STOCK_LINES = {"beginning": "35", "purchases": "36", "labor": "37", "materials": "38", "other_costs": "39", "ending": "41"}
STOCK_METHODS = {"cost": "cb1", "lower": "cb2"}
STOCK_FACTS = ("beginning_inventory_agrees_with_last_years_closing", "no_change_in_how_inventory_is_counted_or_valued")
SEP_FACTS = ("plan_allows_twenty_five_percent", "no_employees_in_the_plan_and_no_other_plan", "paid_by_the_due_date")
HEALTH_FACTS = ("plan_set_up_under_this_business", "no_month_eligible_for_a_subsidized_employer_plan",
                "no_marketplace_coverage", "no_long_term_care_premiums", "not_also_on_schedule_a")
# 2026: IRS Notice 2025-67, read as a stored web copy on 2027-01-02.
SEP_RATE, SEP_LIMIT = Decimal("0.20"), {2025: Decimal("70000"), 2026: Decimal("72000")}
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


def _answers(given, names, where):
    for name in names:
        if type(given.get(name)) is not bool:
            raise _no(f"{where} {name} must be true or false.")


def _vehicle(given, year=2025):
    if type(given) is not dict or set(given) != VEHICLE:
        raise _no("business vehicle needs exactly: " + ", ".join(sorted(VEHICLE)) + ".")
    _answers(given, VEHICLE_ANSWERS, "business vehicle")
    try:
        start = date.fromisoformat(given["placed_in_service"])
    except (TypeError, ValueError):
        raise _no("business vehicle placed_in_service must be a date as YYYY-MM-DD.") from None
    if start > date(year, 12, 31):
        raise _no(f"business vehicle placed_in_service is after {year}.")
    if any(type(given[miles]) is not int or not 0 <= given[miles] <= 999999 for miles in VEHICLE_MILES) \
            or not given["business_miles"]:
        raise _no("business vehicle miles must be whole numbers, with at least one business mile.")
    return {"line43": given["placed_in_service"], "miles_business": given["business_miles"],
            "miles_total": sum(given[miles] for miles in VEHICLE_MILES), "evidence": True,
            "other_vehicle": given["another_vehicle"], "available_off_duty": given["available_off_duty"]}


def _inventory(given):
    """{Schedule C Part III line: amount} or None without the entry."""
    if "inventory" not in given:
        return None
    entry = given["inventory"]
    if type(entry) is not dict or set(entry) != {"method", "facts", *STOCK_LINES}:
        raise _no("business inventory needs exactly: " + ", ".join(sorted({"method", "facts", *STOCK_LINES})) + ".")
    if entry["method"] not in STOCK_METHODS:
        raise _no("business inventory method must be cost or lower (the lower of cost or market).", "Another method needs an explanation attached.")
    facts = entry["facts"]
    wrong = [fact for fact in STOCK_FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(STOCK_FACTS):
        raise _no("business inventory needs these facts true: " + ", ".join(wrong or STOCK_FACTS) + ".", "Otherwise Schedule C needs an explanation attached.")
    lines = {line: _whole_amount(entry[name], f"business inventory {name}") for name, line in STOCK_LINES.items()}
    total = sum(lines.values()) - lines["41"]
    if not total:
        raise _no("business inventory has nothing in it.", "Remove the inventory entry.")
    if lines["41"] > total:
        raise _no("business inventory ending is more than the beginning inventory and the year's costs.", "Check the count and the purchases.")
    return {**lines, "40": total, "42": total - lines["41"]}


def _entry(given, name, amount, facts):
    """The checked amount of the `sep` or `health_insurance` entry, or zero without one."""
    if name not in given:
        return Decimal(0)
    entry = given[name]
    if type(entry) is not dict or set(entry) != {amount, "facts"}:
        raise _no(f"business {name} needs exactly: {amount}, facts.")
    found = entry["facts"]
    wrong = [fact for fact in facts if type(found) is not dict or found.get(fact) is not True]
    if wrong or set(found) != set(facts):
        raise _no(f"business {name} needs these facts true: " + ", ".join(wrong or facts) + ".",
                  "Otherwise figure this deduction by hand.")
    value = _whole_amount(entry[amount], f"business {name} {amount}")
    if not value:
        raise _no(f"business {name} {amount} must be more than zero.", f"Remove the {name} entry.")
    return value


def _adjustments(given, profit, half, year=2025):
    """(Schedule 1 line 16, line 17) as Decimals."""
    sep = _entry(given, "sep", "contribution", SEP_FACTS)
    premiums = _entry(given, "health_insurance", "premiums", HEALTH_FACTS)
    if not (sep or premiums):
        return sep, premiums
    if profit <= 0:
        raise _no("The SEP and health insurance deductions need a net profit from the business.")
    limit = min(((profit - half) * SEP_RATE).quantize(Decimal("0.01"), ROUND_HALF_UP), SEP_LIMIT[year])
    if sep > limit:
        raise _no(f"The SEP contribution is more than can be deducted for {year}, ${limit:,.2f}.",
                  "Enter no more than that; the rest may need Form 5330.")
    health = Decimal(se_health_insurance(f"{premiums:.2f}", f"{profit - half - sep:.2f}")) / 100
    return sep, health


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
    """The business, or both together, or None without one.

    "se" has lines 6 and 12 of every Schedule SE added up, "schedules_se" the (owner, Schedule SE, profit) to print,
    "parts" each business, and "qbi" its name, number and qualified business income.
    """
    if "second_business" not in q:
        first = _figure(q, income)
        if first:
            first.update(parts=[first], schedules_se=[(q["business"]["owner"], first["se"], first["profit"])],
                         qbi=[_qbi_row(q, q["business"], first["profit"] - first["adjustments"])])
        return first
    if "business" not in q:
        raise _no("second_business is given without a business.", "Enter it as the business.")
    given, other = q["business"], q["second_business"]
    unknown = sorted(set(other) - SECOND_TAKES) if type(other) is dict else ["entries"]
    if unknown:
        raise _no("The second business doesn't take: " + ", ".join(unknown) + ".",
                  "Enter the business with equipment, a home office, a SEP or health insurance as the first one.")
    try:
        second = _figure(second_return(q), income)
    except DiagnosticError as error:
        raise _no(f"In the second business: {error.diagnostic.message}", error.diagnostic.fix) from None
    first = _figure(q, income, second["profit"])
    parts, same = [first, second], given["owner"] == other["owner"]
    wages = [Decimal(str(row["social_security_wages"])) for row in (given, other)]
    if same:
        if {"sep", "health_insurance"} & set(given):
            raise _no("A SEP or health insurance deduction for an owner with two businesses is not figured here.",
                      "Figure it by hand.")
        if wages[0] != wages[1]:
            raise _no("Both businesses have the same owner, so their W-2 social security wages must be the same.")
        profit = first["profit"] + second["profit"]
        se = _schedule_se(f"{profit:.2f}", wages[0])
        half, gained = Decimal(se["lines"]["13"]), [max(part["profit"], Decimal(0)) for part in parts]
        later = (half * gained[1] / sum(gained)).quantize(Decimal("0.01"), ROUND_HALF_UP) if half else Decimal(0)
        halves, schedules_se = [half - later, later], [(given["owner"], se, profit)]
    else:
        if sum(wages) > income["medicare_wages"]:
            raise _no("The owners' W-2 social security wages can't add up to more than medicare_wages.")
        halves = [part["half"] for part in parts]
        schedules_se = [(row["owner"], part["se"], part["profit"]) for row, part in zip((given, other), parts)]
    owed = [se for _, se, _ in schedules_se if not se["stop"]]
    both = {name: first[name] + second[name] for name in ("profit", "sep", "health")}
    half = sum(halves)
    return {**first, **both, "half": half, "adjustments": half + both["sep"] + both["health"], "parts": parts, "schedules_se": schedules_se,
            "se": {"stop": not owed, "lines": {line: f"{sum((Decimal(se['lines'][line]) for se in owed), Decimal(0)):.2f}" for line in ("6", "12")}},
            "qbi": [_qbi_row(q, row, part["profit"] - share - part["sep"] - part["health"]) for row, part, share in zip((given, other), parts, halves)]}


def second_return(q):
    """The return with the second business in the place of the first."""
    return {**{name: value for name, value in q.items() if name not in ("second_business", "depreciation", "business_deduction")},
            "business": q["second_business"]}


def _qbi_row(q, given, amount):
    return given["name"].strip() or given["profession"].strip(), given["ein"] or _ssn(q[given["owner"]]), amount


def _schedule_se(profit, wages):
    return schedule_se(line_1a="0", line_1b="0", line_2=profit, line_5a="0", line_8a=f"{wages:.2f}", line_8b="0", line_8c="0",
                       optional_method=False)


def _figure(q, income, other_profit=Decimal(0)):
    """{"c", "se", "profit", "half"} for the business, or None without one. `other_profit` is the second business's."""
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
    given_instead = {"no_inventory_or_cost_of_goods": "inventory" in given, "no_home_office": bool(home.ENTRIES & set(given)), "no_depreciation_or_form_4562": "depreciation" in q,
                     "no_health_insurance_or_retirement_plan_deduction": bool({"sep", "health_insurance"} & set(given))}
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
    goods = _inventory(given)
    entries = dict(gross_receipts=f"{_whole_amount(given['gross_receipts'], 'gross_receipts'):.2f}",
                   returns=f"{_whole_amount(given['returns'], 'returns'):.2f}", other_income="0", cogs=f"{goods['42'] if goods else 0:.2f}",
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
        gear = equipment.figure(q, gear, lambda other: Decimal(figured(other)[0]["line31"]) + income["wages"] + other_profit)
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
    se = _schedule_se(c["line31"], wages)
    half = Decimal(se["lines"]["13"])
    sep, health = _adjustments(given, profit, half)
    return {"c": c, "goods": goods, "se": se, "sep": sep, "health": health, "adjustments": half + sep + health, "office": office, "equipment": gear, "profit": profit, "half": half}


def engine_inputs(trade, limits):
    """The `form1040_from_data` arguments for the business, {} without one. `limits` comes from `individual_qbi.inputs`."""
    if trade is None:
        return {}
    part2 = {line: f"{trade[name]:.2f}" for line, name in (("16", "sep"), ("17", "health")) if trade[name]}
    if len(trade["parts"]) > 1:  # the engine takes one of each schedule, so these go in as Schedule 1 and 2 lines
        if limits:
            raise _no("business_deduction is for one business.", "With two, prepare Form 8995-A by hand.")
        if trade["half"]:
            part2["15"] = f"{trade['half']:.2f}"
        taken = {}
    else:
        taken = {"schedule_c": trade["c"], "schedule_se": trade["se"]}
    return {**taken, **({"schedule1": {"part2": part2}} if part2 else {}),
            "qbi": {"trades": [{"qbi": f"{amount:.2f}", **limits} for _, _, amount in trade["qbi"]]}}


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
    goods = trade["goods"]
    if goods:
        out[1, "4"] = c["line4"]
        out[2, STOCK_METHODS[given["inventory"]["method"]]] = out[2, "cb5"] = "X"  # cb5: line 34, no change
        out.update({(2, line): f"{value:.2f}" for line, value in goods.items() if value or line in ("40", "42")})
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
    """{form: {(page, map key): text}} for the business's schedules; `qbi` is the figured Form 8995 or 8995-A."""
    given, se = q["business"], trade["se"]["lines"]
    owner = q[given["owner"]]
    top = dict(zip(((1, "w1"), (1, "w2")), header(q)))
    profit, half, tax = (f"{v:.2f}" for v in (trade["profit"], trade["half"], Decimal(se["12"])))
    pages = [_schedule_c_values(q, trade["parts"][0])]
    if "second_business" in q:
        pages.append(_schedule_c_values(second_return(q), trade["parts"][1]))
    out = {"1040sc": pages if len(pages) > 1 else pages[0], "1040s1": {**top, (1, "3"): profit, (1, "10"): profit}}
    if trade["equipment"] and trade["equipment"]["form"]:
        out["4562"] = equipment.print_values(trade["equipment"], {"name": top[1, "w1"], "ein": _ssn(owner)},
                                             given["profession"].strip(), given.get("vehicle"))
    if trade["office"] and trade["office"]["form"]:
        out["8829"] = {(1, "w1"): f"{owner['first'].strip()} {owner['last'].strip()}", (1, "w2"): _ssn(owner),
                       **home.form_8829(trade["office"]["form"])}
    for line, name in (("16", "sep"), ("17", "health")):
        if trade[name]:
            out["1040s1"][2, line] = f"{trade[name]:.2f}"
    if trade["adjustments"]:
        out["1040s1"][2, "26"] = f"{trade['adjustments']:.2f}"
    if not trade["se"]["stop"]:  # under $400 of net earnings there is no tax and no Schedule SE
        out["1040s1"][2, "15"] = half
        out["1040s2"] = {**top, (1, "4"): tax, (2, "21"): tax}
        sheets = []
        for who, one, earned in trade["schedules_se"]:
            if not one["stop"]:
                lines = {**one["lines"], "2": f"{earned:.2f}"}
                sheets.append({(1, "w1"): _ssn(q[who]), (1, "w2"): f"{q[who]['first'].strip()} {q[who]['last'].strip()}",
                               **{(1, line): lines[line] for line in SE_LINES}})
        out["1040sse"] = sheets if len(sheets) > 1 else sheets[0]
    out.update(limited.print_values(q, trade, qbi, *trade["qbi"][0][:2]))
    if "8995" in out:
        for n, (name, number, amount) in enumerate(trade["qbi"]):
            out["8995"].update({(1, f"w{3 + 3 * n}"): name, (1, f"w{4 + 3 * n}"): number, (1, f"w{5 + 3 * n}"): f"{amount:.2f}"})
    return out
