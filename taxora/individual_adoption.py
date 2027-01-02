"""The adoption credit on a 2025 Form 1040 filing copy: Form 8839 Parts I and II, Schedule 3 line 6c and Form 1040 line 30.

`form8839_adoption` figures the lines; this module checks the entries, figures the line 17 limit and fills the form. Sources:
f8839--2025.pdf (pinned) and the 2025 Instructions for Form 8839, read as a stored web copy on 2027-01-02 (which year's expenses go on
line 5, the Credit Limit Worksheet, joint returns). With a child tax credit, the limit uses line 14 of Schedule 8812 Credit Limit
Worksheet B, from `schedule8812_limits`.

Refused rather than guessed: employer adoption benefits (Part III), more than three children, clean energy credits beside it (Form 5695
Part I), and a separate return. The unused credit carried to 2026 is not worked out. A 2026 return needs Schedule 3-A for the part that
is paid back, and the IRS has not posted it.
"""
import re
from decimal import Decimal

from .corporate_filing import mail_problems
from .form8839_adoption import MAX_PER_CHILD, adoption_credit
from .individual_schedules import _no, _whole_amount, header
from .text_fit import too_wide

ENTRY, ZERO = "adoption", Decimal("0.00")
FACTS = ("children_were_under_18_or_unable_to_care_for_themselves", "expenses_are_from_the_years_form_8839_line_5_asks_for",
         "expenses_qualify_and_were_not_paid_back", "no_employer_adoption_benefits", "no_one_outside_this_return_claims_these_children",
         "no_foreign_or_territory_income_left_out", "carryforward_is_from_the_2024_worksheet")
FACT_LABELS = (
    "Each child was under 18, or physically or mentally unable to care for themselves",
    "Expenses are those paid in 2024 (adoption not final by the end of 2025), in 2024 and 2025 (final in 2025), or in 2025 (final before 2025)",
    "Expenses were necessary and legal, were not for a spouse's child or a surrogate, and no one paid them back",
    "No employer paid adoption benefits for these children in any year (W-2 box 12, code T)",
    "No one outside this return claims a credit for adopting these children",
    "No income was left out under the rules for Puerto Rico, American Samoa or work abroad",
    "Any credit carried over is from the worksheet in the 2024 Form 8839 instructions, and is 0 if there is none")
FINAL = (("2025", "Yes, in 2025"), ("before_2025", "Yes, before 2025"), ("no", "Not by the end of 2025"))
CHILD = ("first", "last", "birth_year", "ssn", "disabled", "special_needs", "foreign", "final", "expenses")
CHILDREN = 3
# One box for each child: name and number, then lines 2, 3, 4, 5, 6, 10, 11a and 11b.
ROWS = (("1", "w3", "w4", "w5"), ("w6", "w7", "w8", "w9"), ("w10", "w11", "w12", "w13"))
COLUMNS = {"line2": ("w14", "w15", "w16"), "line3": ("w17", "w18", "w19"), "line4": ("4", "w20", "w21"), "line5": ("5", "w22", "w23"),
           "line6": ("6", "w24", "w25"), "line10": ("10", "w28", "w29"), "line11a": ("11a", "w30", "w31"), "line11b": ("11b", "w32", "w33")}


def figure(q, agi):
    """Form 8839 through line 16, before the line 17 limit, or None without the entry."""
    if ENTRY not in q:
        return None
    given = q[ENTRY]
    rows = given.get("children") if type(given) is dict else None
    if type(rows) is not list or not 1 <= len(rows) <= CHILDREN or set(given) != {"children", "carryforward_from_2024", "facts"} \
            or any(type(row) is not dict or set(row) - {"used_before"} != set(CHILD) for row in rows):
        raise _no("adoption needs carryforward_from_2024, facts, and one to three children with: " + ", ".join(CHILD) + "; and used_before if Form 8839 was filed before.",
                  "More children need another form this printer does not produce.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("adoption needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 8839 by hand.")
    problems, children = [], []
    for n, row in enumerate(rows, 1):
        where = f"adoption child {n}"
        names = {f"{where} {name}": row[name] for name in ("first", "last")}
        problems += [f"{name} is missing" for name, text in names.items() if not isinstance(text, str) or not text.strip()]
        problems += mail_problems(None, names) + too_wide(list(zip(names, names.values(), (76, 90))), 9)
        if not isinstance(row["ssn"], str) or not re.fullmatch(r"\d{3}-?\d{2}-?\d{4}", row["ssn"]):
            problems.append(f"{where} ssn must have nine digits (an SSN, ATIN or ITIN)")
        if not isinstance(row["birth_year"], str) or not re.fullmatch(r"(19|20)\d\d", row["birth_year"]) or row["birth_year"] > "2025":
            problems.append(f"{where} birth_year must be a year through 2025")
        elif row["birth_year"] < "2006" and row["final"] != "before_2025" and row["disabled"] is not True:
            problems.append(f"{where} was over 18 in 2024 and is not entered as disabled")
        problems += [f"{where} {name} must be true or false" for name in ("disabled", "special_needs", "foreign") if type(row[name]) is not bool]
        if row["final"] not in dict(FINAL):
            problems.append(f"{where} final must be one of: " + ", ".join(dict(FINAL)))
        elif row["foreign"] and row["final"] == "no":
            problems.append(f"{where} is a foreign child, whose credit waits until the adoption is final")
    if problems:
        raise _no("; ".join(problems) + ".")
    for n, row in enumerate(rows, 1):
        paid = _whole_amount(row["expenses"], f"adoption child {n} expenses")
        before = _whole_amount(row.get("used_before", "0"), f"adoption child {n} used_before")
        full = row["special_needs"] and row["final"] == "2025"
        if full and paid:
            raise _no(f"adoption child {n}: a child with special needs whose adoption became final in 2025 gets the full ${MAX_PER_CHILD:,}, whatever was paid.",
                      "Enter 0 for expenses.")
        children.append({"prior": before, "expenses": paid, "special_needs": row["special_needs"], "final_2025": row["final"] == "2025"})
    carried = _whole_amount(given["carryforward_from_2024"], "adoption carryforward_from_2024")
    lines = adoption_credit(children, magi=f"{agi:.2f}", prior_carryforward=carried, reviewed=True)
    if not lines["line12"] and not carried:
        raise _no("The adoption credit on this return comes to nothing.", "Remove adoption.")
    return {**lines, "magi": agi, "given": (children, carried)}


def limited(done, tax, earlier, child_credit):
    """Lines 17 and 18. ``earlier`` is Schedule 3 lines 1 to 4 and 5b; ``child_credit`` is Form 1040 line 19 or Worksheet B line 14."""
    children, carried = done["given"]
    return {**done, **adoption_credit(children, magi=f"{done['magi']:.2f}", prior_carryforward=carried, line18_1040=f"{tax:.2f}",
                                      credit_limit_deductions=f"{earlier + child_credit:.2f}", reviewed=True)}


def print_values(q, done):
    name, ssn = header(q)
    out, rows = {"w1": name, "w2": ssn}, q[ENTRY]["children"]
    for n, (row, boxes) in enumerate(zip(rows, ROWS)):
        digits = row["ssn"].replace("-", "")
        out.update(zip(boxes, (row["first"].strip(), row["last"].strip(), row["birth_year"], f"{digits[:3]}-{digits[3:5]}-{digits[5:]}")))
        checks = (row["disabled"] and row["birth_year"] < "2008", row["special_needs"], row["foreign"], row["final"] != "no")
        out.update({f"cb{4 * n + k}": "X" for k, yes in enumerate(checks, 1) if yes})
        out.update({boxes[n]: f"{done['children'][n][line]:.2f}" for line, boxes in COLUMNS.items()})
    out["cb14" if any("used_before" in row for row in rows) else "cb13"] = "X"
    out["7"] = f"{done['magi']:.2f}"
    if done["line8"]:
        whole, part = f"{done['line9']:.3f}".split(".")
        out.update({"cb16": "X", "8": f"{done['line8']:.2f}", "w26": whole, "w27": part})
    else:
        out["cb15"] = "X"
    out.update({line: f"{done['line' + line]:.2f}" for line in ("11c", "12", "13", "14", "15", "16", "17", "18")})
    return {(1, box): text for box, text in out.items()}
