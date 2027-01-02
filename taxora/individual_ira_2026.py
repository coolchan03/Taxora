"""Traditional IRA contributions on a 2026 Form 1040 filing copy: Schedule 1 line 20.

Sources: IRS Notice 2025-67, read as a stored web copy on 2027-01-02 and not hash-pinned ($7,500, plus $1,100 from age 50; the deduction
shrinks from $81,000 to $91,000 for a single filer or head of household covered by a plan at work, $129,000 to $149,000 for a covered
filer on a joint return, and $242,000 to $252,000 for a filer whose spouse is covered), and section 219(c) and (g)(2): the reduction is
rounded down to $10, and the deduction is at least $200 until it is zero. The worksheet in the 2026 Form 1040 instructions is not posted.

Refused rather than guessed: a contribution that isn't fully deductible (the rest goes in `ira_basis`), a plan at work together with social security, a
separate return, and a joint return with too little earned income for both full contributions (Publication 590-A).
"""
from decimal import ROUND_FLOOR, Decimal

from .individual_schedules import _no, _whole_amount

FACTS = ("traditional_ira_paid_by_april_15_2027", "no_roth_ira_contribution")
AGE_50 = "age_50_by_end_of_2026"
FIELDS = {"contribution", "covered_by_plan_at_work", AGE_50}
LIMIT, CATCH_UP, LEAST = Decimal(7500), Decimal(1100), Decimal(200)
SINGLE, COVERED_JOINT, SPOUSE_COVERED = (Decimal(81000), Decimal(10000)), (Decimal(129000), Decimal(20000)), (Decimal(242000), Decimal(10000))


def _allowed(limit, phase, income):
    """What can be deducted of a contribution up to the limit; `phase` is where the deduction starts to shrink and over how much."""
    if phase is None or income <= phase[0]:
        return limit
    over, width = income - phase[0], phase[1]
    if over >= width:
        return Decimal(0)
    lost = (limit * over / width / 10).to_integral_value(ROUND_FLOOR) * 10
    return max(limit - lost, LEAST)


def figure(q, income, wages, earned_business):
    """Line 20. `income` is adjusted gross income before this deduction, the student loan deduction and social security."""
    if "ira_deduction" not in q:
        return Decimal(0)
    if q["filing_status"] == "mfs":
        raise _no("An IRA deduction on a separate return has its own limits, which are not figured here.", "Use Publication 590-A.")
    given, filers = q["ira_deduction"], [who for who in ("taxpayer", "spouse") if who in q]
    if type(given) is not dict or set(given) != {*filers, "facts"}:
        raise _no("ira_deduction needs exactly: " + ", ".join([*filers, "facts"]) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("ira_deduction needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise figure the deduction by hand.")
    for who in filers:
        row = given[who]
        if type(row) is not dict or set(row) != FIELDS or any(type(row[name]) is not bool for name in FIELDS - {"contribution"}):
            raise _no(f"ira_deduction {who} needs exactly contribution, and true or false for covered_by_plan_at_work and {AGE_50}.")
        if q[who].get("born_before_1962") and not row[AGE_50]:
            raise _no(f"ira_deduction {who} {AGE_50} disagrees with the age 65 answer.")
    if "sep" in q.get("business", {}) and not given[q["business"]["who"]]["covered_by_plan_at_work"]:
        raise _no(f"ira_deduction {q['business']['who']} covered_by_plan_at_work must be true, because of the SEP contribution.")
    amounts = {who: _whole_amount(given[who]["contribution"], f"ira_deduction {who} contribution") for who in filers}
    total = sum(amounts.values())
    if not total:
        raise _no("ira_deduction has no contribution.", "Remove the ira_deduction entry.")
    covered = {who: given[who]["covered_by_plan_at_work"] for who in filers}
    if any(covered.values()) and Decimal(str(q["income"].get("social_security") or "0")):
        raise _no("An IRA deduction with a plan at work and social security needs the Publication 590-A worksheets, which are not figured here.")
    limits = {who: LIMIT + CATCH_UP * given[who][AGE_50] for who in filers}
    earned = wages + max(earned_business, Decimal(0))
    if len(filers) == 2 and earned < sum(limits.values()):
        raise _no("The joint earned income is too low for two full IRA contributions, so each limit needs Publication 590-A.")
    if total > earned:
        raise _no("The IRA contributions are more than the earned income.")
    for who in filers:
        phase = None
        if covered[who]:
            phase = COVERED_JOINT if len(filers) == 2 or q["filing_status"] == "qss" else SINGLE
        elif any(covered.values()):
            phase = SPOUSE_COVERED
        allowed = _allowed(limits[who], phase, income)
        if amounts[who] > allowed:
            raise _no(f"Only ${allowed:,.2f} of the {who}'s IRA contribution can be deducted. The rest needs Form 8606, or must be "
                      "taken out.", "Deduct only that amount, and put the rest in ira_basis as nondeductible.")
    return total
