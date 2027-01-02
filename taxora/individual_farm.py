"""One cash-method farm on a 2025 or 2026 Form 1040 filing copy: Schedule F, Schedule SE line 1a and Form 8995.

The totals come from `schedule_f`, `schedule_se` and the return engine. Sources: f1040sf--2025.pdf and f1040sf--2026.pdf (pinned), and the 2026
Instructions for Schedule F, read as a stored web copy: the profit goes to Schedule 1 line 6 and Schedule SE line 1a, and prepaid supplies are
limited when they pass half of the other expenses.

A loss is taken in full only when all of the investment is at risk (line 36a), the owner materially participated and the other income covers it.
It is carried to next year on Form 8995 as a qualified business loss.

Refused rather than guessed: a loss that needs Form 6198, Form 461 or a net operating loss computation, the accrual method, cooperative distributions
or sales through a cooperative (Form 8995-A Schedule D), car and truck expenses, depreciation and conservation expenses (Form 4562 and the 25%
limit), putting off crop insurance (an election statement), Conservation Reserve payments to someone with social security, and a farm beside
a business or a Schedule K-1. Farm income averaging (Schedule J) and the optional self-employment method are choices, and are not offered.
"""
import re
from decimal import Decimal

from .corporate_filing import mail_problems
from .individual_schedules import _no, _whole_amount, header
from .individual_business import LOSS_LIMIT
from .individual_k1 import SE_LINES
from .schedule_f import EXPENSE_LINES_BY_YEAR, INCOME_LINES, TAXABLE_PAIRS, compute_cash_method
from .schedule_se import schedule_se
from .text_fit import too_wide

ENTRY, ZERO = "farm", Decimal("0.00")
FACTS = ("materially_participated", "income_is_qualified_business_income", "no_sales_through_or_payments_from_a_cooperative",
         "no_breeding_dairy_draft_or_sport_livestock_or_equipment_sales_here", "no_crp_payments_to_a_filer_with_social_security",
         "prepaid_supplies_not_over_half_of_other_expenses", "no_qbi_loss_carried_forward")
REQUIRED = {"owner", "activity", "code", "made_1099_payments", "income", "expenses", "other_expenses", "social_security_wages", "facts"}
INCOME = tuple(line for line in INCOME_LINES if line not in ("3a", "3b"))
ROWS = 6
INCOME_LABELS = {"1a": "Sales of livestock and other items bought for resale", "1b": "Cost of the livestock and items on line 1a",
                 "2": "Sales of livestock, produce and crops raised", "4a": "Agricultural program payments", "4b": "Taxable part of the program payments",
                 "5a": "Commodity Credit Corporation (CCC) loans reported under election", "5b": "CCC loans forfeited",
                 "5c": "Taxable part of the forfeited CCC loans", "6a": "Crop insurance and disaster payments received this year",
                 "6b": "Taxable part of the crop insurance", "6d": "Crop insurance put off from last year", "7": "Custom hire (machine work) income",
                 "8": "Other farm income, such as fuel tax credits and refunds"}
EXPENSE_LABELS = {"11": "Chemicals", "13": "Custom hire (machine work)", "15": "Employee benefits, other than pensions", "16": "Feed",
                  "17": "Fertilizers and lime", "18": "Freight and trucking", "19": "Gasoline, fuel and oil", "20": "Insurance, other than health",
                  "21a": "Mortgage interest paid to banks", "21b": "Other interest", "21c": "Other interest", "22": "Labor hired, less employment credits",
                  "23": "Pension and profit-sharing plans", "24a": "Rent: vehicles, machinery and equipment", "24b": "Rent: land, animals and other",
                  "25": "Repairs and maintenance", "26": "Seeds and plants", "27": "Storage and warehousing", "28": "Supplies", "29": "Taxes",
                  "30": "Utilities", "31": "Veterinary, breeding and medicine"}
FACT_LABELS = ("The owner materially participated in the farm", "All of the farm's income is qualified business income, earned in the United States",
               "Nothing was sold through a cooperative, and no cooperative paid the farm",
               "Sales of breeding, dairy, draft or sport livestock, and of equipment, are left out",
               "No Conservation Reserve payments went to a filer who gets social security",
               "Supplies paid for but not yet used are not more than half of the other farm expenses",
               "No business loss is carried over on last year's Form 8995")
BESIDE = ("business", "second_business", "k1_income", "business_deduction")
# {what: (2025 key, 2026 key)}
BOXES = {"name": ("w1", "w_name"), "ssn": ("w2", "w_ssn"), "activity": ("w3", "A"), "code": ("w4", "B"), "ein": ("w5", "D"), "cash": ("cb1", "C.cash"),
         "took_part": ("cb3", "E.yes"), "at_risk": ("cb10", "36a"), "paid": ("cb5", "F.yes"), "not_paid": ("cb6", "F.no"), "files": ("cb7", "G.yes"), "files_not": ("cb8", "G.no")}


def expense_lines(year):
    """The expense lines taken: none of those that need Form 4562, the conservation limit or a vehicle loan statement."""
    left_out = {"10", "12", "14", *(("21b",) if year == 2026 else ())}
    return tuple(part for line in EXPENSE_LINES_BY_YEAR[year] if line not in left_out and not line.startswith("32")
                 for part in (("24a", "24b") if line == "24" else (line,)))


def check_beside(q):
    """Before anything else, so the reason given is the farm."""
    beside = [name for name in BESIDE if name in q]
    if ENTRY in q and beside:
        raise _no("A farm is not figured together with: " + ", ".join(beside) + ".", "Prepare this return by hand.")


def _check(q, given, year):
    if type(given) is not dict or REQUIRED - set(given) or set(given) - REQUIRED - {"ein", "will_file_1099s", "loss_all_at_risk"}:
        raise _no("farm needs: " + ", ".join(sorted(REQUIRED)) + "; with an ein if there is one, will_file_1099s when Forms 1099 were due, and loss_all_at_risk with a loss.")
    if given["owner"] not in ("taxpayer", "spouse") or given["owner"] not in q:
        raise _no("farm owner must be taxpayer, or spouse on a joint return.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("A filing copy needs these farm facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Otherwise the return needs a form or computation this printer does not produce.")
    paid = given["made_1099_payments"]
    if type(paid) is not bool or paid != ("will_file_1099s" in given) or paid and type(given["will_file_1099s"]) is not bool:
        raise _no("farm made_1099_payments must be true or false, with will_file_1099s true or false exactly when it is true.")
    for part, lines in (("income", INCOME), ("expenses", expense_lines(year))):
        if type(given[part]) is not dict or set(given[part]) - set(lines):
            raise _no(f"farm {part} takes only Schedule F lines " + ", ".join(lines) + ".", "Lines left out here need a form that is not printed.")
    others = given["other_expenses"]
    if type(others) is not list or len(others) > ROWS or any(type(row) is not dict or set(row) != {"name", "amount"}
                                                             or not isinstance(row["name"], str) or not row["name"].strip() for row in others):
        raise _no(f"farm other_expenses is a list of at most {ROWS} rows with name and amount.")
    if any(not isinstance(given.get(name, ""), str) for name in ("activity", "code", "ein")):
        raise _no("farm activity, code and ein must be text.")
    problems = [] if given["activity"].strip() else ["activity is missing"]
    if not re.fullmatch(r"\d{6}", given["code"]):
        problems.append("code must be the six digits from Schedule F Part IV")
    if given.get("ein") and not re.fullmatch(r"\d{2}-?\d{7}", given["ein"]):
        problems.append("ein must have nine digits, or be blank")
    text = [("activity", given["activity"], 218), *((f"other expense {n}", row["name"], 133) for n, row in enumerate(others, 1))]
    problems += mail_problems(None, {label: value for label, value, _ in text}) + too_wide(text, 9)
    if problems:
        raise _no("; ".join(f"farm {p}" for p in problems) + ".")


def figure(q, income, year=2025):
    """The farm, with the names `individual_business.figure` uses, or None without one."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    _check(q, given, year)
    taken = {line: _whole_amount(given["income"].get(line, "0"), f"farm income line {line}") for line in INCOME}
    for gross, taxable in TAXABLE_PAIRS:
        if gross in taken and taken[taxable] > taken[gross]:
            raise _no(f"farm income line {taxable} can't be more than line {gross}.")
    spent = {line: _whole_amount(value, f"farm expenses line {line}") for line, value in given["expenses"].items()}
    others = [_whole_amount(row["amount"], f"farm {row['name'].strip()}") for row in given["other_expenses"]]
    spent.update({f"32{letter}": amount for letter, amount in zip("abcdef", others)})
    text = lambda lines, amounts: {line: f"{amounts.get(line, ZERO):.2f}" for line in lines}
    totals = compute_cash_method(income=text(INCOME_LINES, taken), expenses=text(EXPENSE_LINES_BY_YEAR[year], {**spent, "24": spent.get("24a", ZERO) + spent.get("24b", ZERO)}), tax_year=year)["lines"]
    profit = Decimal(totals["34"])
    if given.get("loss_all_at_risk", profit >= 0 or None) is not True or "loss_all_at_risk" in given and profit >= 0:
        raise _no("farm loss_all_at_risk must be true exactly when the farm has a loss"
                  f" and all of the investment is at risk. Schedule F line 34 is {profit:,.2f}.", "A loss with some investment not at risk needs Form 6198, which is not printed.")
    if profit < -LOSS_LIMIT:
        raise _no("A farm loss over $200,000 may be limited by Form 461, which is not printed.", "Prepare this return by hand.")
    wages = _whole_amount(given["social_security_wages"], "farm social_security_wages")
    if wages > income["medicare_wages"]:
        raise _no("farm social_security_wages can't be more than medicare_wages.")
    se = schedule_se(line_1a=f"{profit:.2f}", line_1b="0", line_2="0", line_5a="0", line_8a=f"{wages:.2f}", line_8b="0", line_8c="0",
                     optional_method=False, year=year)
    half = Decimal(se["lines"].get("13") or "0")
    return {"owner": given["owner"], "se": se, "profit": profit, "half": half, "sep": ZERO, "adjustments": half,
            "amounts": {**taken, **spent, **{line: Decimal(v) for line, v in totals.items()}},
            "qbi": [{"name": given["activity"].strip(), "ein": (given.get("ein") or q[given["owner"]]["ssn"]).replace("-", ""), "qbi": f"{profit - half:.2f}"}]}


def owner_line(q, done):
    person = q[done["owner"]]
    digits = person["ssn"].replace("-", "")
    return f"{person['first'].strip()} {person['last'].strip()}", f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


def schedule_f(q, done, year):
    """{(page, map key): text}"""
    given, (name, ssn) = q[ENTRY], owner_line(q, done)
    paid = given["made_1099_payments"]
    shown = {"name": name, "ssn": ssn, "activity": given["activity"].strip(), "code": given["code"], "cash": "X", "took_part": "X", **({"at_risk": "X"} if done["profit"] < 0 else {}),
             "paid" if paid else "not_paid": "X", **({"files" if given["will_file_1099s"] else "files_not": "X"} if paid else {}),
             **({"ein": given["ein"].replace("-", "")} if given.get("ein") else {})}
    out = {(1, BOXES[what][year == 2026]): text for what, text in shown.items()}
    for n, row in enumerate(given["other_expenses"]):
        out[1, f"32{'abcdef'[n]}.text" if year == 2026 else f"w{6 + n}"] = row["name"].strip()
    out.update({(1, line): f"{value:.2f}" for line, value in done["amounts"].items() if value or line in ("9", "33", "34")})
    return out


def work_values(q, done, deductions):
    """{form: print values} of the 2025 Schedule SE and its lines on Schedules 1 and 2."""
    from .individual_k1 import work_values as shared
    out = shared(q, done, deductions)
    if "1040sse" in out:
        out["1040sse"][1, "1a"] = out["1040sse"].pop((1, "2"))
    return {"1040sf": schedule_f(q, done, 2025), "1040s1": dict(zip(((1, "w1"), (1, "w2")), header(q))), **out}
