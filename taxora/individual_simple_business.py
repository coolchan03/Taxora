"""One cash-method sole proprietorship for the 2025 Form 1040 filing copy: Schedules C and SE.

Refused: a loss on a 2025 return (the full 2025 screen takes one), inventory, car and home office expenses on a 2025 return, more than one business, and a person whose wages
plus profit pass the social security wage base. Form 8995 comes from the shared 1040 calculation.
"""
from __future__ import annotations

import re
from decimal import Decimal

from . import individual_business as full
from . import individual_home, year_rules
from .corporate_filing import mail_problems
from .diagnostics import refuse
from .schedule_c import EXPENSE_LINES, EXPENSE_LINES_BY_YEAR, PRINTED_OTHER_EXPENSE_ROWS, schedule_c
from .schedule_se import schedule_se
from .text_fit import too_wide

FIELDS = ("who", "description", "code", "name", "ein", "gross_receipts", "returns", "expenses",
          "materially_participated", "made_1099_payments")
ONLY_2026 = ("loss_all_at_risk", "qbi_loss_from_2025", "inventory", "vehicle", "will_file_1099s", "other_expenses", "home_office", "home_expenses", "sep", "health_insurance")
LOSS_LIMIT = Decimal("200000")  # well under the amount that calls for Form 461, so a larger loss is refused, not figured
# Line 9 needs Part IV vehicle facts and line 13 needs Form 4562.
EXPENSES = tuple(line for line in EXPENSE_LINES if line not in ("9", "13"))
WAGE_BASE = Decimal("176100")


def _no(message, fix="Correct the business section, or prepare this return another way."):
    return refuse("Schedule C", "filing copy", message, fix)


def figure(q, wages, money, year=2025):
    """(Schedule C result, Schedule SE result or None), or (None, None) without a business.

    ``money`` parses one non-negative amount (the caller's validator)."""
    if "business" not in q:
        return None, None
    b = q["business"]
    fields = FIELDS + (ONLY_2026 if year == 2026 else ())
    if type(b) is not dict or set(b) - set(fields):
        raise _no("business takes only: " + ", ".join(fields) + ".")
    if year == 2026 and "qbi_loss_from_2025" not in b:
        raise _no("business qbi_loss_from_2025 is missing: the business loss carried from your 2025 Form 8995, line 16.",
                  "Enter it as a positive amount, or 0 if there is none.")
    if b.get("who") not in [w for w in ("taxpayer", "spouse") if w in q]:
        raise _no("who must be taxpayer, or spouse on a joint return.")
    if not isinstance(b.get("description"), str) or not b["description"].strip():
        raise _no("Give the business description (principal business or profession).")
    if not re.fullmatch(r"\d{6}", str(b.get("code", ""))):
        raise _no("code must be the six-digit business code from the Schedule C instructions.")
    if b.get("ein") and not re.fullmatch(r"\d{2}-?\d{7}", str(b["ein"])):
        raise _no("ein must have nine digits.")
    if b.get("materially_participated") is not True:
        raise _no("materially_participated must be true; passive losses and income rules are not figured.")
    if year == 2026:
        if type(b.get("made_1099_payments")) is not bool or b["made_1099_payments"] != (type(b.get("will_file_1099s")) is bool) \
                or not b["made_1099_payments"] and "will_file_1099s" in b:
            raise _no("made_1099_payments must be true or false, with will_file_1099s true or false exactly when it is true.")
    elif b.get("made_1099_payments") is not False:
        raise _no("made_1099_payments must be false; check Schedule C line I by hand if you paid contractors.")
    expenses = b.get("expenses", {})
    if type(expenses) is not dict:
        raise _no("expenses must map Schedule C line numbers to amounts.")
    allowed = EXPENSES if year == 2025 else tuple(x for x in EXPENSE_LINES_BY_YEAR[year] if x != "13")
    for line in expenses:
        if line not in allowed:
            raise _no(f"Schedule C line {line} is not supported here. Use one of: {', '.join(allowed)}.")
    spent = {line: f"{money(value, 'expense line ' + line):.2f}" for line, value in expenses.items()}
    receipts = money(b.get("gross_receipts", "0"), "gross_receipts")
    returns = money(b.get("returns", "0"), "returns")
    others = _others(b, money)
    if year == 2026 and bool(Decimal(spent.get("9", "0"))) != ("vehicle" in b):
        raise _no("business vehicle is needed exactly when line 9 has car and truck expenses.")
    vehicle = full._vehicle(b["vehicle"], year) if "vehicle" in b else None
    goods = full._inventory(b)
    sold = goods["42"] if goods else Decimal(0)
    net = receipts - returns - sold - sum(map(Decimal, spent.values())) - sum(Decimal(v) for _name, v in others)
    if year == 2026:
        if (net < 0) != (b.get("loss_all_at_risk") is True):
            raise _no("business loss_all_at_risk must be true exactly when the business has a loss and all of the investment is at risk.",
                      "A loss with some investment not at risk needs Form 6198, which is not printed.")
        if net < -LOSS_LIMIT:
            raise _no("A business loss over $200,000 may be limited by Form 461, which is not printed.")
    elif net <= 0:
        raise _no("A business loss or break-even needs the at-risk and loss rules, which are not figured.")
    taken = dict(gross_receipts=f"{receipts:.2f}", returns=f"{returns:.2f}", other_income="0", cogs=f"{sold:.2f}",
                 expenses=spent, line27a="0", other_expenses=others, vehicle=vehicle, tax_year=year)
    c = schedule_c(**taken, home_office="0")
    if individual_home.ENTRIES <= set(b):
        raise _no("Give business home_office or home_expenses, not both.")
    if "home_expenses" in b:
        c = schedule_c(**taken, home_office=f"{home_costs(q, c)['schedule_c_line30']:.2f}", form8829=True)
    if "home_office" in b:
        # The 2026 Instructions for Schedule C keep $5 a square foot, 300 square feet and the same worksheet.
        office = individual_home.simplified(b["home_office"], c)
        c = schedule_c(**taken, home_office=f"{office:.2f}", simplified_method=True)
    profit = Decimal(c["line31"])
    base = WAGE_BASE if year == 2025 else year_rules.rules_for(year)["se"]["wage_base"]
    if wages + profit > base:
        raise _no(f"Wages plus business profit over ${base:,.0f} changes Schedule SE per person, which is not figured.")
    if profit <= 0:
        return c, None
    se = schedule_se(line_1a="0", line_1b="0", line_2=c["line31"], line_5a="0", line_8a=f"{wages:.2f}",
                     line_8b="0", line_8c="0", optional_method=False, year=year)
    return c, se if Decimal(se["lines"].get("12") or "0") else None


def adjustments(q, c, half):
    """(SEP contribution, health insurance) for Schedule 1 lines 16 and 17 of a 2026 return."""
    return full._adjustments(q["business"], Decimal(c["line31"]), half, 2026) if {"sep", "health_insurance"} & set(q["business"]) else (Decimal(0),) * 2


def home_costs(q, c):
    """The 2026 Form 8829 lines, or None. Only Schedule C line 28 and above matter, so `c` may already have line 30."""
    given = q.get("business", {}).get("home_expenses")
    return individual_home.actual(q, given, c, 2026) if given is not None else None


def _others(b, money):
    """[(description, amount)] for Schedule C Part V."""
    rows = b.get("other_expenses", [])
    if type(rows) is not list or len(rows) > PRINTED_OTHER_EXPENSE_ROWS or any(
            type(r) is not list or len(r) != 2 or not isinstance(r[0], str) or not r[0].strip() for r in rows):
        raise _no(f"business other_expenses takes at most {PRINTED_OTHER_EXPENSE_ROWS} rows of [description, amount].")
    problems = mail_problems(None, {f"other expense {n}": r[0] for n, r in enumerate(rows, 1)})
    problems += too_wide([(f"other expense {n}", r[0], 425) for n, r in enumerate(rows, 1)], 9)
    if problems:
        raise _no("; ".join(problems) + ".")
    return [(r[0].strip(), f"{money(r[1], 'other expense ' + r[0].strip()):.2f}") for r in rows]


def extra_2026(b, c):
    """{(page, 2026 map key): text} for a home office, stock, the vehicle, other expenses and Forms 1099 on Schedule C."""
    out = {}
    if b["made_1099_payments"]:
        out[1, "I.yes"] = out[1, "J.yes" if b["will_file_1099s"] else "J.no"] = "X"
    if individual_home.ENTRIES & set(b):
        out[1, "30"] = f"{Decimal(c['line29']) - Decimal(c['line31']):.2f}"
    if "home_office" in b:
        out[1, "30.home_sqft"], out[1, "30.business_sqft"] = (str(b["home_office"][k]) for k in ("home_square_feet", "office_square_feet"))
    goods = full._inventory(b)
    if goods:
        out[1, "4"] = c["line4"]
        out[2, "33a" if b["inventory"]["method"] == "cost" else "33b"] = out[2, "34.no"] = "X"
        out.update({(2, line): f"{value:.2f}" for line, value in goods.items() if value or line in ("40", "42")})
    if b.get("other_expenses"):
        for n, (name, amount) in enumerate(b["other_expenses"], 1):
            out[2, f"48.{n}.text"], out[2, f"48.{n}.amount"] = name.strip(), f"{Decimal(str(amount)):.2f}"
        out[1, "27b"] = out[2, "48"] = c["line27b"]
    if "vehicle" in b:
        car = b["vehicle"]
        out[2, "43.year"], out[2, "43.month"], out[2, "43.day"] = car["placed_in_service"].split("-")
        out.update({(2, box): str(car[miles]) for box, miles in zip(("44a", "44b", "44c"), full.VEHICLE_MILES)})
        out[2, "47a.yes"] = "X"
        out.update({(2, f"{line}.{'yes' if car[answer] else 'no'}"): "X" for line, answer in
                    (("45", "available_off_duty"), ("46", "another_vehicle"), ("47b", "evidence_is_written"))})
    return out


def profit_or_loss(c):
    return Decimal(c["line31"])


def printed(q, c, se, qbi, names):
    """{form key: {(page, line): text}} for Schedules C, SE, 2 and Form 8995."""
    b = q["business"]
    person = q[b["who"]]
    owner, ssn = f"{person['first']} {person['last']}", person["ssn"]
    address = q["address"]
    sc = {(1, "w1"): owner, (1, "w2"): ssn, (1, "w3"): b["description"].strip(), (1, "w4"): str(b["code"]),
          (1, "cb1"): "X", (1, "cb4"): "X", (1, "cb8"): "X",
          (1, "w7"): address["street"], (1, "w8"): f"{address['city']}, {address['state']} {address['zip']}"}
    if str(b.get("name", "")).strip():
        sc[(1, "w5")] = b["name"].strip()
    if b.get("ein"):
        sc[(1, "w6")] = str(b["ein"]).replace("-", "")
    spent = {line: Decimal(str(v)) for line, v in b.get("expenses", {}).items()}
    amounts = {"1": Decimal(str(b["gross_receipts"])), "2": Decimal(str(b.get("returns", "0"))), **spent,
               **{line: Decimal(c["line" + line]) for line in ("3", "5", "7", "28", "29", "31")}}
    if profit_or_loss(c) < 0:
        sc[(1, "cb12")] = "X"                          # all investment is at risk
    sc.update({(1, line): f"{value:.2f}" for line, value in amounts.items() if value})
    forms = {"1040sc": sc}
    if se:
        page = {(1, "w1"): ssn, (1, "w2"): owner, (1, "2"): c["line31"]}
        for line in ("3", "4a", "4c", "6", "8a", "8d", "9", "10", "11", "12", "13"):
            if Decimal(se["lines"].get(line) or "0"):
                page[(1, line)] = se["lines"][line]
        forms["1040sse"] = page
        forms["1040s2"] = {(1, "w1"): names, (1, "w2"): q["taxpayer"]["ssn"], (1, "4"): se["lines"]["12"],
                           (2, "21"): se["lines"]["12"]}
    if qbi and Decimal(qbi["deduction"]):
        values = qbi["line_candidates"]
        page = {(1, "w1"): names, (1, "w2"): q["taxpayer"]["ssn"],
                (1, "w3"): (str(b.get("name", "")).strip() or b["description"].strip()),
                (1, "w4"): str(b.get("ein") or ssn).replace("-", ""), (1, "w5"): values["2"]}
        page.update({(1, k): v for k, v in values.items() if Decimal(v)})
        forms["8995"] = page
    return forms
