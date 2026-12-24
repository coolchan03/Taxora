"""Schedule EIC qualifying-child tests and the EIC filer steps, 2024 and 2025.

year=2024 (i1040gi--2024.pdf Line 27 steps and f1040sei--2024.pdf, pinned): the same steps and
tests; input keys end in 2024 instead of 2025; residency needs 184 of 366 days; age 25-64 means
born after December 31, 1959 and before January 2, 2000; under 19 follows the Schedule EIC line 3
"born after 2005". A child born on January 1, 2006 (under 19) or January 1, 2001 (under 24) is
refused, because that printed year and the day-before-birthday rule disagree.

Source: 2025 Instructions for Form 1040, i1040gi--2025.pdf (sha256 482e9c48...), pages 40-44:
- Step 1 (valid SSNs by the due date, no Form 2555, nonresident alien stop unless the spouse is
  treated as a resident), Step 3 (the qualifying-child relationship, age, joint return and
  residency tests; filer questions 2-6 including the separated-spouse rule), Step 4 (filers
  without a qualifying child: no MFS or married HOH, age 25-64 by the printed birth dates
  "born after December 31, 1960, and before January 2, 2001", main home in the United States for
  more than half of 2025, not a qualifying child of another, not claimable as a dependent).
- Definitions and Special Rules: Exception to time lived with you (born, died, adopted or placed in
  2025), Married child, Full-time student, Permanently and totally disabled, Special rule for
  separated spouses, and Qualifying child of more than one person (the parent, longer-residence,
  higher-AGI and highest-AGI tie-breaker rules).

Age: the child tests say "under age 19 (24) at the end of 2025". The instructions print birth
dates only for the 25-64 test, where age 25 is reached by "before January 2, 2001" (the day
before the birthday). The same convention is used here: under 19 means born on or after
January 2, 2007, under 24 on or after January 2, 2002. This is my reading; see KNOWN_ISSUES P4.

Facts (relationship, days lived together in the United States, student and disability status,
SSN validity, whether another person could claim the child or the filer) are caller inputs:
this module applies the printed tests to them and never infers them. Investment income (Step 2),
Form 8862 and the Step 5 earned income worksheet stay with taxora/eic_2025.py.
"""
from __future__ import annotations

from datetime import date

from taxora.diagnostics import make
from taxora.eic_2024 import earned_income_credit as eic_2024_credit
from taxora.eic_2025 import EICError, earned_income_credit

FORM = "Schedule EIC"
RELATIONSHIPS = ("son", "daughter", "stepchild", "foster child", "brother", "sister", "stepbrother",
                 "stepsister", "half brother", "half sister", "descendant")
UNDER_19_FROM, UNDER_24_FROM = date(2007, 1, 2), date(2002, 1, 2)
AGE_25_BEFORE, UNDER_65_AFTER = date(2001, 1, 2), date(1960, 12, 31)
HALF_YEAR_DAYS = 183  # more than half of 365
YEARS = {
    2025: (UNDER_19_FROM, UNDER_24_FROM, AGE_25_BEFORE, UNDER_65_AFTER, HALF_YEAR_DAYS, 365),
    2024: (date(2006, 1, 1), date(2001, 1, 1), date(2000, 1, 2), date(1959, 12, 31), 184, 366),
}


def _refuse(line, message, fix):
    return EICError(make("blocker", FORM, line, message, fix))


def _date(name, value, year=2025):
    try:
        d = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise _refuse("Step 3", f"{name} must be an ISO date (YYYY-MM-DD).", f"Enter {name}.") from None
    if d.year > year:
        raise _refuse("Step 3", f"{name} is after {year}.", f"Check {name}.")
    return d


def _bool(d, key, default=None):
    v = d.get(key, default)
    if type(v) is not bool:
        raise _refuse("Step 3", f"{key} must be true or false.", f"Answer {key}.")
    return v


def child_tests(child, *, filing_status, filer_birth_date, spouse_birth_date=None, year=2025):
    """Step 3 tests for one child. Returns {"qualifies": bool, "failed": [...], "age_test": ...}."""
    if type(child) is not dict:
        raise _refuse("Step 3", "Each child must be a dict.", "Pass the child's facts.")
    if year not in YEARS:
        raise _refuse("Step 3", "The Schedule EIC tests here are for 2024 and 2025.", "Use tax year 2024 or 2025.")
    under19, under24, _, _, half, days_in_year = YEARS[year]
    failed = []
    if child.get("relationship") not in RELATIONSHIPS:
        failed.append("relationship")
    born = _date("child birth_date", child.get("birth_date"), year)
    older = [_date("filer_birth_date", filer_birth_date, year)]
    if filing_status == "mfj":
        older.append(_date("spouse_birth_date", spouse_birth_date, year))
    disabled = _bool(child, "permanently_totally_disabled", False)
    student = _bool(child, "full_time_student", False)
    younger = any(born > d for d in older)
    if year == 2024 and not disabled and born in (under19, under24):
        raise _refuse("Step 3", "A January 1 birth date on this age boundary is not settled by the 2024 "
                      "form and instructions.", "See Pub. 596 and enter Schedule EIC by hand.")
    if disabled:
        age_test = "disabled"
    elif younger and born >= under19:
        age_test = "under 19"
    elif younger and student and born >= under24:
        age_test = "under 24 full-time student"
    else:
        age_test = None
        failed.append("age")
    if _bool(child, "files_joint_return", False) and not _bool(child, "joint_return_only_for_refund", False):
        failed.append("joint return")
    days = child.get("days_lived_with_you_in_us")
    if type(days) is not int or not 0 <= days <= days_in_year:
        raise _refuse("Step 3", f"days_lived_with_you_in_us must be 0 to {days_in_year}, counting temporary absences.",
                      f"Enter the days the child lived with you in the United States in {year}.")
    exception = _bool(child, f"born_died_or_placed_{year}_home_more_than_half_the_time", False)
    if days < half and not exception:
        failed.append("residency")
    if _bool(child, f"married_end_of_{year}", False) and not _bool(child, "you_can_claim_as_dependent", False):
        failed.append("married child")
    return {"qualifies": not failed, "failed": failed, "age_test": age_test,
            "valid_ssn": _bool(child, "valid_ssn")}


def treated_as_child_of(claimants):
    """Qualifying child of more than one person: return the name the child is treated as belonging to.

    claimants: dicts with name, parent (bool), agi (int dollars or cents, one unit for all),
    days_lived (int), claims (bool). Parents filing a joint return together are passed as one
    claimant. Returns None when no claimant gets the child under these rules.
    """
    for c in claimants:
        if set(c) != {"name", "parent", "agi", "days_lived", "claims"}:
            raise _refuse("Step 3", "Each claimant needs name, parent, agi, days_lived and claims.",
                          "Pass every person who can claim the child.")
    if len(claimants) == 1:
        return claimants[0]["name"] if claimants[0]["claims"] else None
    parents = [c for c in claimants if c["parent"]]
    claiming = [c for c in parents if c["claims"]]
    if claiming:
        if len(claiming) == 1:
            return claiming[0]["name"]
        days = max(c["days_lived"] for c in claiming)
        top = [c for c in claiming if c["days_lived"] == days]
        if len(top) > 1:
            agi = max(c["agi"] for c in top)
            top = [c for c in top if c["agi"] == agi]
        if len(top) > 1:
            raise _refuse("Step 3", "Parents tie on time lived with the child and on AGI.",
                          "The 2025 instructions give no further tie-breaker; see Pub. 596.")
        return top[0]["name"]
    others = [c for c in claimants if not c["parent"] and c["claims"]]
    if not others:
        return None
    agi = max(c["agi"] for c in others)
    top = [c for c in others if c["agi"] == agi]
    if len(top) > 1:
        raise _refuse("Step 3", "Two non-parents tie on AGI.", "See Pub. 596.")
    if parents and agi <= max(c["agi"] for c in parents):
        return None
    return top[0]["name"]


def eic_eligibility(*, filing_status, filer, spouse=None, children=(), married=False, year=2025):
    """Steps 1, 3 and 4. Returns the inputs eic_2025.earned_income_credit needs, or a stop reason.

    filer/spouse: dicts with birth_date, valid_ssn_by_due_date, nonresident_alien_part_of_2025,
    nra_spouse_treated_as_resident (filer only), files_form_2555, main_home_in_us_over_half_2025,
    could_be_qualifying_child_of_another, can_be_claimed_as_dependent.
    filer may also carry same_principal_residence_last_6_months and
    legally_separated_lived_apart_end_2025 (Step 3 questions 4-5, for MFS or married HOH).
    children: each a child_tests() fact dict, plus optional "treated_as_yours" (bool, default True)
    from treated_as_child_of() when someone else could also claim the child.
    married: True if the filer is married and files head of household (MFS is always married;
    Step 3 question 3, Step 4 question 1).
    """
    mfj = filing_status == "mfj"
    people = [filer] + ([spouse] if mfj else [])
    if mfj and type(spouse) is not dict:
        raise _refuse("Step 1", "A joint return needs the spouse's facts.", "Pass spouse.")
    married = filing_status == "mfs" or (filing_status == "hoh" and married)

    def halt(step, why):
        return {"eligible": False, "stop": f"{step}: {why}", "children": results}

    results = []
    for p in people:
        if _bool(p, "valid_ssn_by_due_date") is not True:
            return halt("Step 1 question 2", "no valid SSN issued by the due date")
        if _bool(p, "files_form_2555"):
            return halt("Step 1 question 3", "filing Form 2555")
    if any(_bool(p, f"nonresident_alien_part_of_{year}") for p in people):
        if not _bool(filer, "nra_spouse_treated_as_resident", False):
            return halt("Step 1 question 4", f"nonresident alien for part of {year}")

    for c in children:
        r = child_tests(c, filing_status=filing_status, filer_birth_date=filer.get("birth_date"),
                        spouse_birth_date=(spouse or {}).get("birth_date"), year=year)
        mine = _bool(c, "treated_as_yours", True)
        if r["qualifies"] and not mine:
            r = dict(r, qualifies=False, failed=["qualifying child of more than one person"])
        results.append(r)
    qualifying = [r for r in results if r["qualifies"]]
    with_ssn = sum(1 for r in qualifying if r["valid_ssn"])

    no_ssn_children = bool(qualifying) and not with_ssn
    if no_ssn_children:
        # Pub 596 (2025) Rule 2 and Rule 8 TIP: a qualifying child without a valid SSN issued by
        # the due date gives no higher EIC, but the filer may claim a self-only EIC if otherwise
        # eligible, so the no-child rules (Step 4) decide. For a married filer (MFS or married
        # HOH), whether such a child can carry the separated-spouse rule isn't stated; refused.
        if married:
            raise _refuse("Step 3", "Every qualifying child lacks a valid SSN and the filer is "
                          "married filing separately or married head of household.",
                          "Pub. 596 doesn't say whether such a child meets the separated-spouse "
                          "rule; figure it by hand.")
        qualifying = []
    if qualifying:
        separated_rule = False
        if married:
            if _bool(filer, "same_principal_residence_last_6_months"):
                if not _bool(filer, f"legally_separated_lived_apart_end_{year}"):
                    return halt("Step 3 question 5", "married, lived together, not legally separated")
            separated_rule = True
        if not mfj and _bool(filer, "could_be_qualifying_child_of_another"):
            return halt("Step 3 question 6", "could be a qualifying child of another person")
        return {"eligible": True, "stop": None, "children": results, "qualifying_children": with_ssn,
                "age_25_to_64": None, "mfs_separated_rule_met": separated_rule,
                "not_qualifying_child_of_another": True}

    if married:
        return halt("Step 4 question 1", "married filing separately or head of household, no qualifying child")
    if year not in YEARS:
        raise _refuse("Step 4", "The Schedule EIC tests here are for 2024 and 2025.", "Use tax year 2024 or 2025.")
    ages = [_date("birth_date", p.get("birth_date"), year) for p in people]
    if not any(YEARS[year][3] < d < YEARS[year][2] for d in ages):
        return halt("Step 4 question 2", f"not age 25 to 64 at the end of {year}")
    if not all(_bool(p, f"main_home_in_us_over_half_{year}") for p in people):
        return halt("Step 4 question 3", f"main home not in the United States for more than half of {year}")
    if not mfj:
        if _bool(filer, "could_be_qualifying_child_of_another"):
            return halt("Step 4 question 5", "could be a qualifying child of another person")
        if _bool(filer, "can_be_claimed_as_dependent"):
            return halt("Step 4 question 6", "can be claimed as a dependent")
    return {"eligible": True, "stop": None, "children": results, "qualifying_children": 0,
            "age_25_to_64": True, "mfs_separated_rule_met": False,
            "not_qualifying_child_of_another": True,
            "self_only_children_without_ssn": no_ssn_children}


def eic_with_schedule(*, filing_status, filer, spouse=None, children=(), married=False, earned_income,
                      agi, investment_income, no_disallowance_requiring_8862, worksheet="A", year=2025):
    """Run the steps, then the year's earned_income_credit with the derived answers."""
    e = eic_eligibility(filing_status=filing_status, filer=filer, spouse=spouse, children=children,
                        married=married, year=year)
    if not e["eligible"]:
        return {"credit": "0.00", "1040_line_candidates": {"27a": "0.00"}, "no_credit_reason": e["stop"],
                "schedule_eic": e}
    attest = {"filer_valid_ssns": True, "us_resident_all_year": True,
              "not_qualifying_child_of_another": e["not_qualifying_child_of_another"], "no_form_2555": True,
              "no_disallowance_requiring_8862": no_disallowance_requiring_8862}
    credit = eic_2024_credit if year == 2024 else earned_income_credit
    r = credit(filing_status=filing_status, qualifying_children=e["qualifying_children"],
                             earned_income=earned_income, agi=agi, investment_income=investment_income,
                             attestations=attest, worksheet=worksheet, age_25_to_64=e["age_25_to_64"],
                             mfs_separated_rule_met=e["mfs_separated_rule_met"])
    return dict(r, schedule_eic=e)
