"""Form 8615, tax on a child's investment income, on a 2025 Form 1040 filing copy.

The lines come from taxora.form8615_kiddie_tax. Line 1 and the choice of parent follow the 2025 Instructions for Form 8615, read as a stored
web copy: adjusted gross income when nothing was earned, otherwise Form 1040 line 9 less earned income and any early withdrawal penalty.

Refused: itemized deductions, qualified dividends and capital gains of the child or the parent (other worksheets set the tax), a business or
Schedule K-1, and any 2026 return. The 2026 Form 8615 isn't on hand: the file kept under that year is the 2025 form.
"""
from decimal import Decimal

from .form8615_kiddie_tax import STATUSES, _tax, kiddie_tax
from .individual_schedules import _no, header
from .money import money
from .text_fit import ssn_problems, too_wide

PARENT = "parent"
FACTS = ("parent_tax_from_table_or_computation_worksheet", "right_parent_chosen")
FIELDS = ("name", "ssn", "filing_status", "taxable_income", "tax", "other_children_line_5", "facts")
LINES = ("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12a", "13", "14", "15", "16", "17", "18")
HAND = "Prepare Form 8615 by hand."


def check(given, year):
    """`given` is claimed_by_another.parent."""
    if year != 2025:
        raise _no("The 2026 Form 8615 isn't available here, so this tax is not printed.", "Remove parent and prepare Form 8615 by hand.")
    if type(given) is not dict or set(given) != set(FIELDS):
        raise _no("claimed_by_another parent needs exactly: " + ", ".join(FIELDS) + ".")
    if not isinstance(given["name"], str) or not given["name"].strip():
        raise _no("parent name is missing.")
    if given["filing_status"] not in STATUSES:
        raise _no("parent filing_status must be single, mfj, mfs, hoh or qss.")
    facts = given["facts"]
    if type(facts) is not dict or set(facts) != set(FACTS) or any(facts[name] is not True for name in FACTS):
        raise _no("Form 8615 is figured only when these are true: " + ", ".join(FACTS) + ".", HAND)
    problems = ssn_problems({"parent": given["ssn"]}) + too_wide([("parent name", given["name"], 300)], 10)
    if problems:
        raise _no("; ".join(problems) + ".")
    for name in ("taxable_income", "tax", "other_children_line_5"):
        try:
            good = Decimal(str(given[name])) >= 0
            money(str(given[name]))
        except (ValueError, ArithmeticError):
            good = False
        if not good:
            raise _no(f"parent {name} must be an amount of zero or more, such as 1234.56.")


def figure(q, lines, income, penalty, others):
    """The Form 8615 lines. `lines` is Form 1040 before this tax; `others` names anything on the return it isn't figured with."""
    if income["qualified_dividends"]:
        others = ["qualified dividends", *others]
    if others:
        raise _no("Form 8615 is not figured with " + ", ".join(others) + ".", HAND)
    given = q["claimed_by_another"][PARENT]
    unearned = Decimal(lines["9"]) - income["wages"] - penalty if income["wages"] else Decimal(lines["11a"])
    taxable, tax = money(str(given["taxable_income"])), money(str(given["tax"]))
    right = _tax(taxable, given["filing_status"])
    if abs(right - tax) > 1:
        raise _no(f"The tax on the parent's taxable income is {right:,.2f}, not {tax:,.2f}.",
                  "Check both amounts. If a capital gain worksheet or another form set the parent's tax, prepare Form 8615 by hand.")
    return kiddie_tax(unearned_income=max(unearned, Decimal(0)), child_taxable_income=lines["15"], parent_taxable_income=taxable,
                      other_children_line5=given["other_children_line_5"], parent_tax_line10=tax,
                      parent_status=given["filing_status"], child_status="single", reviewed=True)


def print_values(q, done):
    given, (name, ssn) = q["claimed_by_another"][PARENT], header(q)
    digits = given["ssn"].replace("-", "")
    sheet = {(1, "w1"): name, (1, "w2"): ssn, (1, "w3"): given["name"].strip(), (1, "w4"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
             (1, f"cb{STATUSES.index(given['filing_status']) + 1}"): "X"}
    if done.get("line5"):
        sheet[1, "6"] = f"{money(str(given['taxable_income'])):.2f}"
    alone = not done.get("line7")       # with no other child, lines 7 and 12 stay blank
    sheet.update({(1, line): f"{done['line' + line]:.2f}" for line in LINES
                  if done.get("line" + line) is not None and not (alone and line in ("7", "12a"))})
    if not alone:
        sheet[1, "w6"] = str(done["line12b"]).partition(".")[2]     # the form prints the decimal point
    return sheet
