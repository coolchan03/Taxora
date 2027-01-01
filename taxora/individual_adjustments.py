"""Adjustments to income that don't come from a business, on a 2025 Form 1040 filing copy: Schedule 1 Part II.

`adjustments` holds educator expenses (line 11), the penalty on early withdrawal of savings (line 18) and student loan
interest (line 21); `ira_deduction` holds traditional IRA contributions (line 20). `schedule1_1040` has the worksheets and
their source, the 2025 Instructions for Form 1040.

Refused rather than guessed: an IRA contribution that isn't fully deductible (the rest goes in `ira_basis`), and one by a filer covered by a
plan at work who also gets social security, because each amount depends on the other (Publication 590-A).
"""
from decimal import Decimal

from .individual_filing_savings import hsa_deduction
from .individual_schedules import _no, _whole_amount
from .schedule1_1040 import educator_expenses, ira_deduction, student_loan_interest

AMOUNTS = {"educator_taxpayer", "educator_spouse", "early_withdrawal_penalty", "student_loan_interest"}
FACTS = ("educators_worked_900_hours_in_a_school", "student_loans_were_the_filers_own_for_education")
IRA_FACTS = ("traditional_ira_paid_by_april_15_2026", "no_roth_ira_contribution")
IRA = {"contribution", "covered_by_plan_at_work", "age_50_by_end_of_2025"}


def _facts(found, facts, what):
    wrong = [fact for fact in facts if type(found) is not dict or found.get(fact) is not True]
    if wrong or set(found) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".",
                  "Otherwise figure the deduction by hand.")


def _dollars(cents):
    return Decimal(cents) / 100


def _ira_people(q):
    """{filer: the worksheet's column}, {} without the entry."""
    if "ira_deduction" not in q:
        return {}
    given, filers = q["ira_deduction"], [who for who in ("taxpayer", "spouse") if who in q]
    if type(given) is not dict or set(given) != {*filers, "facts"}:
        raise _no("ira_deduction needs exactly: " + ", ".join([*filers, "facts"]) + ".")
    _facts(given["facts"], IRA_FACTS, "ira_deduction")
    out = {}
    for who in filers:
        row = given[who]
        if type(row) is not dict or set(row) != IRA:
            raise _no(f"ira_deduction {who} needs exactly: " + ", ".join(sorted(IRA)) + ".")
        covered, older = row["covered_by_plan_at_work"], row["age_50_by_end_of_2025"]
        if type(covered) is not bool or type(older) is not bool:
            raise _no(f"ira_deduction {who}: covered_by_plan_at_work and age_50_by_end_of_2025 must be true or false.")
        if not older and q.get("age_blind", {}).get(who, {}).get("born_before_1961_01_02"):
            raise _no(f"ira_deduction {who} age_50_by_end_of_2025 disagrees with the age 65 answer.")
        if "sep" in q.get("business", {}) and q["business"]["owner"] == who and not covered:
            raise _no(f"ira_deduction {who} covered_by_plan_at_work must be true, because of the SEP contribution.")
        amount = _whole_amount(row["contribution"], f"ira_deduction {who} contribution")
        out[who] = {"covered": covered, "age_50": older, "contribution": f"{amount:.2f}"}
    if not any(Decimal(row["contribution"]) for row in out.values()):
        raise _no("ira_deduction has no contribution.", "Remove the ira_deduction entry.")
    return out


def plain(q):
    """{Schedule 1 line: Decimal} for lines 11, 13 and 18, which don't depend on income."""
    out = {"13": hsa_deduction(q)}
    given = q.get("adjustments")
    if given is not None:
        if type(given) is not dict or set(given) - AMOUNTS - {"facts"} or not AMOUNTS & set(given):
            raise _no("adjustments needs facts and at least one of: " + ", ".join(sorted(AMOUNTS)) + ".")
        _facts(given.get("facts"), FACTS, "adjustments")
        if "educator_spouse" in given and "spouse" not in q:
            raise _no("adjustments educator_spouse is only for a joint return.")
        spent = [f"{_whole_amount(given[name], name):.2f}" for name in ("educator_taxpayer", "educator_spouse") if name in given]
        if spent:
            out["11"] = _dollars(educator_expenses(spent, q["filing_status"]))
        if "early_withdrawal_penalty" in given:
            out["18"] = _whole_amount(given["early_withdrawal_penalty"], "early_withdrawal_penalty")
    return {line: value for line, value in out.items() if value}


def figure(q, income, other_income, trade):
    """{Schedule 1 line: Decimal} for lines 11, 13, 18 and 20, before social security; `other_income` leaves it out."""
    out = plain(q)
    people = _ira_people(q)
    if people:
        covered = any(row["covered"] for row in people.values())
        if covered and Decimal(str(q.get("retirement", {}).get("social_security", "0") or "0")):
            raise _no("An IRA deduction with a plan at work and social security needs the Publication 590-A worksheets, "
                      "which are not figured here.")
        before = sum(out.values(), trade["adjustments"] if trade else Decimal(0))
        earned = trade["profit"] - trade["half"] - trade["sep"] if trade else Decimal(0)
        cents, sheet = ira_deduction(q["filing_status"], f"{other_income:.2f}", f"{before:.2f}", people["taxpayer"],
                                     people.get("spouse"), earned_wages=f"{income['wages']:.2f}",
                                     earned_self_employment=f"{earned:.2f}")
        for who, column in zip(people, "ab"):
            allowed = Decimal(sheet["12" + column])
            if allowed < Decimal(people[who]["contribution"]):
                raise _no(f"Only ${allowed:,.2f} of the {who}'s IRA contribution can be deducted. The rest needs Form 8606, "
                          "or must be taken out.", "Deduct only that amount, and put the rest in ira_basis as nondeductible.")
        total = _dollars(cents)
        if total > income["wages"] + max(earned, Decimal(0)):
            raise _no("The IRA contributions are more than the earned income.")
        out["20"] = total
    return {line: value for line, value in out.items() if value}


def student_loan(q, total_income, adjustments):
    """Line 21, after social security is known. `adjustments` is every other adjustment."""
    given = q.get("adjustments", {})
    if "student_loan_interest" not in given:
        return Decimal(0)
    paid = _whole_amount(given["student_loan_interest"], "student_loan_interest")
    return _dollars(student_loan_interest(q["filing_status"], f"{paid:.2f}", f"{total_income:.2f}", f"{adjustments:.2f}")[0])
