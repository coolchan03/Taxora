"""A single filer someone else can claim as a dependent, on a Form 1040 filing copy.

The basic standard deduction is earned income plus $450, at least $1,350 and no more than the usual amount (26 USC 63(c)(5);
f1040es--2025.pdf, pinned; Rev. Proc. 2025-32 section 4.14(2) for 2026, read as a stored web copy). The additional amounts for age and blindness are added in full.
Form 8615 can apply when income that isn't earned passes $2,700 (line 2 of the pinned 2025 form; for 2026 twice
the $1,350 in Rev. Proc. 2025-32 section 4.02). Above that the preparer enters the parent's figures (2025 only, individual_kiddie.py) or
says the child's age and support rule the form out.

Refused: a spouse, dependents (26 USC 152(b)(1)), and the credits and deductions such a filer can't take: the earned income credit (32(c)(1)),
education credits (25A(g)(3)), saver's credit (25B(c)(2)), HSA deduction (223(b)(6)), student loan interest (221(c)) and the premium
tax credit (36B(c)(1)(D)). Partnership earnings are refused too, because they aren't separated from other Schedule K-1 income here.
"""
from decimal import Decimal

from . import individual_kiddie as kiddie
from .individual_schedules import _no

ENTRY, FACT = "claimed_by_another", "form_8615_not_needed"
LEAST, ADDED = Decimal("1350"), Decimal("450")            # the same for 2025 and 2026
UNEARNED = 2 * LEAST
NOT_ALLOWED = ("dependents", "released_children", "home_person", "claims", "child_care", "education", "savers_credit", "hsa", "second_hsa",
               "marketplace", "earned_income_credit", "k1_income")


def check(q):
    if ENTRY not in q:
        return
    given = q[ENTRY]
    if q["filing_status"] != "single":
        raise _no(f"{ENTRY} is figured only for a single filer.", "Prepare this return by hand.")
    if type(given) is not dict or set(given) - {kiddie.PARENT} != {FACT} or type(given[FACT]) is not bool:
        raise _no(f"{ENTRY} needs {FACT}, true or false, and takes only {kiddie.PARENT} besides.")
    if kiddie.PARENT in given:
        if given[FACT]:
            raise _no(f"{FACT} is true, so {kiddie.PARENT} is not used.", "Remove one of them.")
        kiddie.check(given[kiddie.PARENT], q.get("tax_year", 2025))
    wrong = [name for name in NOT_ALLOWED if name in q]
    if "student_loan_interest" in (q.get("adjustments") or {}):
        wrong.append("student_loan_interest")
    if wrong:
        raise _no("A filer someone else can claim can't have these here: " + ", ".join(wrong) + ".", "Remove them.")


def standard(q, usual, earned):
    """The basic standard deduction. `earned` is wages and business profit less half of the self-employment tax."""
    return min(usual, max(LEAST, earned + ADDED)) if ENTRY in q else usual


def check_unearned(q, total_income, wages_and_profit):
    """Line 9 less what was earned, against the Form 8615 limit."""
    if ENTRY not in q:
        return
    over = total_income - max(wages_and_profit, Decimal(0)) > UNEARNED
    if over and not q[ENTRY][FACT] and not has_parent(q):
        raise _no(f"More than ${UNEARNED:,.0f} of this income isn't earned, so Form 8615 can apply.",
                  f"On a 2025 return, enter the parent's figures. Set {FACT} to true only if the filer's age or support rules it out, or both parents have died.")
    if has_parent(q) and not over:
        raise _no(f"No more than ${UNEARNED:,.0f} of this income isn't earned, so Form 8615 isn't needed.", f"Remove {kiddie.PARENT}.")


def has_parent(q):
    return kiddie.PARENT in q.get(ENTRY, {})


def boxes(q):
    return {(2, "cb1"): "X"} if ENTRY in q else {}
