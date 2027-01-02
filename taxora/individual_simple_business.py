"""One cash-method sole proprietorship for the 2025 Form 1040 filing copy: Schedules C and SE.

Refused: a loss on a 2025 return (the full 2025 screen takes one), inventory, car and home office expenses, more than one business, and a person whose wages
plus profit pass the social security wage base. Form 8995 comes from the shared 1040 calculation.
"""
from __future__ import annotations

import re
from decimal import Decimal

from . import year_rules
from .diagnostics import refuse
from .schedule_c import EXPENSE_LINES, EXPENSE_LINES_BY_YEAR, schedule_c
from .schedule_se import schedule_se

FIELDS = ("who", "description", "code", "name", "ein", "gross_receipts", "returns", "expenses",
          "materially_participated", "made_1099_payments")
ONLY_2026 = ("loss_all_at_risk", "qbi_loss_from_2025")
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
    if b.get("made_1099_payments") is not False:
        raise _no("made_1099_payments must be false; check Schedule C line I by hand if you paid contractors.")
    expenses = b.get("expenses", {})
    if type(expenses) is not dict:
        raise _no("expenses must map Schedule C line numbers to amounts.")
    allowed = EXPENSES if year == 2025 else tuple(x for x in EXPENSE_LINES_BY_YEAR[year] if x not in ("9", "13"))
    for line in expenses:
        if line not in allowed:
            raise _no(f"Schedule C line {line} is not supported here. Use one of: {', '.join(allowed)}.")
    spent = {line: f"{money(value, 'expense line ' + line):.2f}" for line, value in expenses.items()}
    receipts = money(b.get("gross_receipts", "0"), "gross_receipts")
    returns = money(b.get("returns", "0"), "returns")
    net = receipts - returns - sum(map(Decimal, spent.values()))
    if year == 2026:
        if (net < 0) != (b.get("loss_all_at_risk") is True):
            raise _no("business loss_all_at_risk must be true exactly when the business has a loss and all of the investment is at risk.",
                      "A loss with some investment not at risk needs Form 6198, which is not printed.")
        if net < -LOSS_LIMIT:
            raise _no("A business loss over $200,000 may be limited by Form 461, which is not printed.")
    elif net <= 0:
        raise _no("A business loss or break-even needs the at-risk and loss rules, which are not figured.")
    c = schedule_c(gross_receipts=f"{receipts:.2f}", returns=f"{returns:.2f}", other_income="0", cogs="0",
                   expenses=spent, line27a="0", other_expenses=[], home_office="0", tax_year=year)
    profit = Decimal(c["line31"])
    base = WAGE_BASE if year == 2025 else year_rules.rules_for(year)["se"]["wage_base"]
    if wages + profit > base:
        raise _no(f"Wages plus business profit over ${base:,.0f} changes Schedule SE per person, which is not figured.")
    if profit <= 0:
        return c, None
    se = schedule_se(line_1a="0", line_1b="0", line_2=c["line31"], line_5a="0", line_8a=f"{wages:.2f}",
                     line_8b="0", line_8c="0", optional_method=False, year=year)
    return c, se if Decimal(se["lines"].get("12") or "0") else None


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
