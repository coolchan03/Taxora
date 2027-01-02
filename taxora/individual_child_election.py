"""A child's interest and dividends on a parent's 2025 Form 1040 filing copy: Form 8814, one for each child.

`form8814_child_income` figures the lines. Line 12 goes to Schedule 1 line 8z, and line 15 into the tax on Form 1040 line 16, with box 1.
Sources: f8814--2025.pdf (pinned) and the 2025 Instructions for Form 8814, read as a stored web copy on 2027-01-02 (who can make the
election, which parent, more than one form).

Refused rather than guessed: qualified dividends or capital gain distributions of a child with more than $2,700, which reach the parents'
own lines and worksheets, tax-exempt interest, and the entries in BESIDE, whose own limits also count the child's income. The 2026
Form 8814 isn't on hand: the file kept under that year is the 2025 form.
"""
from decimal import Decimal

from .corporate_filing import mail_problems
from .form8814_child_income import BASE, LIMIT, UNTAXED, election
from .individual_schedules import _no, _whole_amount, header
from .text_fit import ssn_problems, too_wide

ENTRY = "child_income"
FACTS = ("children_were_under_19_or_full_time_students_under_24", "children_had_only_interest_and_dividends",
         "no_tax_withheld_or_estimated_payments_for_the_children", "children_file_no_return_of_their_own", "this_is_the_parent_who_can_elect",
         "no_tax_exempt_interest_foreign_accounts_or_nominee_income")
FACT_LABELS = (
    "At the end of 2025 each child was under 19, or a full-time student under 24",
    "Each child's only income was interest and dividends, including capital gain distributions and Alaska Permanent Fund dividends",
    "No tax was withheld for the children, and no estimated or carried over payments were made in their names",
    "The children don't file their own 2025 returns, and no child is married filing jointly",
    "This is the parents' joint return, or the return of the parent the Form 8814 instructions say to use",
    "No child had tax-exempt interest, a foreign account or trust, or income received for someone else")
AMOUNTS = ("interest", "ordinary_dividends", "qualified_dividends", "capital_gain_distributions")
CHILD = ("name", "ssn", *AMOUNTS)
BESIDE = ("claimed_by_another", "earned_income_credit", "high_income", "marketplace", "foreign_tax")
CHILDREN = 6


def figure(q):
    """{"income": line 12 for every child, "tax": line 15 for every child, "forms": [lines]}, or None without the entry."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    beside = [name for name in BESIDE if name in q]
    if beside:
        raise _no("A child's income (Form 8814) is not figured together with: " + ", ".join(beside) + ".", "Prepare this return by hand, or file a return for the child.")
    rows = given.get("children") if type(given) is dict else None
    if type(rows) is not list or not 1 <= len(rows) <= CHILDREN or set(given) != {"children", "facts"} or any(type(row) is not dict or set(row) != set(CHILD) for row in rows):
        raise _no(f"child_income needs facts, and one to {CHILDREN} children with: " + ", ".join(CHILD) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("child_income needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise the child files a return.")
    names = {f"child_income child {n} name": row["name"] for n, row in enumerate(rows, 1)}
    problems = [f"{label} is missing" for label, name in names.items() if not isinstance(name, str) or not name.strip()]
    problems += mail_problems(None, names) + too_wide([(label, name, 400) for label, name in names.items()], 10)
    problems += ssn_problems({**{who: q[who].get("ssn") for who in ("taxpayer", "spouse") if who in q},
                              **{f"child_income child {n}": row["ssn"] for n, row in enumerate(rows, 1)}})
    if problems:
        raise _no("; ".join(problems) + ".")
    forms = []
    for row in rows:
        name = row["name"].strip()
        interest, ordinary, qualified, gains = (_whole_amount(row[key], f"{name} {key}") for key in AMOUNTS)
        total = interest + ordinary + gains
        if qualified > ordinary:
            raise _no(f"{name}: qualified_dividends can't be more than ordinary_dividends, which include them.")
        if total >= LIMIT:
            raise _no(f"{name}: income of ${LIMIT:,.0f} or more can't go on Form 8814.", "The child files a return.")
        if total <= UNTAXED:
            raise _no(f"{name}: income of ${UNTAXED:,.0f} or less owes nothing on Form 8814.", "Remove that child.")
        if total > BASE and (qualified or gains):
            raise _no(f"{name}: with income over ${BASE:,.0f}, qualified dividends and capital gain distributions go on the parents' own lines, which is not figured here.",
                      "Prepare Form 8814 by hand, or file a return for the child.")
        forms.append({**election(taxable_interest=interest, ordinary_dividends=ordinary, qualified_dividends=qualified,
                                 capital_gain_distributions=gains, reviewed=True), "line2a": ordinary, "line2b": qualified, "line3": gains})
    return {"income": sum(lines["line12"] for lines in forms), "tax": sum(lines["line15"] for lines in forms), "forms": forms}


def print_values(q, done):
    name, ssn = header(q)
    sheets = []
    for row, lines in zip(q[ENTRY]["children"], done["forms"]):
        digits = row["ssn"].replace("-", "")
        sheet = {"w1": name, "w2": ssn, "w3": row["name"].strip(), "w4": f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
                 "cb3" if lines["line14"] < UNTAXED else "cb2": "X"}
        if len(done["forms"]) > 1:
            sheet["cb1"] = "X"
        skipped = () if lines["line4"] > BASE else ("12",)      # the form skips lines 5 to 12
        sheet.update({line: f"{lines['line' + line]:.2f}" for line in ("1a", "2a", "2b", "3", "4", "6", "11", "12", "14", "15")
                      if "line" + line in lines and line not in skipped})
        sheets.append({(1, box): text for box, text in sheet.items()})
    return sheets
