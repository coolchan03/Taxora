"""The earned income credit and Schedule EIC for the 2025 Form 1040 filing copy.

The steps, child tests and EIC Table live in `schedule_eic_2025` and `eic_2025`; this module turns the
return's own entries into their inputs and fills the printed schedule. Sources: f1040sei--2025.pdf and the
Form 1040 instructions for line 27a that those modules cite.

Refused rather than guessed: a child without an SSN valid for work (the self-only credit), a child another
person could claim (the tie-breaker rules), Form 8862, Form 2555, combat pay and wages that are not earned income.
"""
from datetime import date
from decimal import Decimal

from .individual_head import with_months
from .individual_schedules import FORM_8867, _no, header
from .schedule_eic_2025 import HALF_YEAR_DAYS, RELATIONSHIPS, UNDER_24_FROM
from .text_fit import too_wide

FACTS = ("wages_are_all_earned_income", "no_combat_pay", "no_foreign_earned_income_exclusion",
         "no_disallowed_credit_before", "all_children_who_qualify_are_listed",
         "no_one_else_can_claim_the_children")
PARTS = {"birth_dates", "months_lived_with_you", "filer_ssns_valid_for_work",
         "could_be_qualifying_child_of_another", "form_8867", "facts"}
# Words people write on the dependents rows, as the relationship the child tests use.
WORDS = {**{name: name for name in RELATIONSHIPS}, "child": "son", "eligible foster child": "foster child",
         "stepson": "stepchild", "stepdaughter": "stepchild",
         **dict.fromkeys(("grandchild", "grandson", "granddaughter", "niece", "nephew"), "descendant")}
BORN_65 = date(1961, 1, 2)
TEXT_WIDTH = 121  # points, each child's column


def _birth_dates(q, given):
    """{filer: date}, agreeing with the age 65 answers on the return."""
    filers = [who for who in ("taxpayer", "spouse") if who in q]
    if type(given) is not dict or set(given) != set(filers):
        raise _no("earned_income_credit birth_dates needs exactly: " + ", ".join(filers) + ".")
    out = {}
    for who in filers:
        try:
            out[who] = date.fromisoformat(given[who])
        except (TypeError, ValueError):
            raise _no(f"earned_income_credit birth_dates {who} must be a date as YYYY-MM-DD.") from None
        answered = q.get("age_blind", {}).get(who, {}).get("born_before_1961_01_02", False)
        if (out[who] < BORN_65) != answered:
            raise _no(f"The {who}'s birth date disagrees with the age_blind answer born_before_1961_01_02.")
    return out


def _children(q, months):
    """Each dependent, and each child the other parent claims, as the child tests take it."""
    people = q.get("dependents", [])
    if type(months) is not list or len(months) != len(people):
        raise _no("earned_income_credit months_lived_with_you needs one number for each dependent.")
    out = []
    for n, (person, count) in enumerate(with_months(q, months), 1):
        at_home = person["lived_with_you"] and person["lived_in_us"]
        low, high = (7, 12) if at_home else (0, 6)
        if type(count) is not int or not low <= count <= high:
            raise _no(f"Dependent {n}: months_lived_with_you must be {low} to {high} to agree with the other answers.",
                      "Enter 7 for more than half of 2025 but less than 7 months, and 12 for a child born or who died in 2025.")
        relationship = WORDS.get(" ".join(person["relationship"].lower().split()))
        if person["qualifying_child"] and relationship is None:
            raise _no(f"Dependent {n}: the relationship is not one the earned income credit recognizes.",
                      "Use one of: " + ", ".join(sorted(WORDS)) + ".")
        out.append({"relationship": relationship, "birth_date": person["birth_date"],
                    "permanently_totally_disabled": person["disabled"], "full_time_student": person["student"],
                    # lived_with_you already answers the more-than-half test; the exact days are not used.
                    "days_lived_with_you_in_us": HALF_YEAR_DAYS if at_home else 0,
                    "you_can_claim_as_dependent": True, "valid_ssn": person["ssn_valid_for_work"]})
    return out


def inputs(q, income, trade=None, gains=None, rent=None, tax_exempt=Decimal(0)):
    """The `eic` argument of `form1040_from_data`, or None without an earned_income_credit entry."""
    if "earned_income_credit" not in q:
        return None
    given = q["earned_income_credit"]
    if type(given) is not dict or set(given) != PARTS:
        raise _no("earned_income_credit needs exactly: " + ", ".join(sorted(PARTS)) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("The earned income credit needs these facts true: " + ", ".join(wrong or FACTS) + ".",
                  "Prepare this return by hand if one of them is not true.")
    for answer in ("filer_ssns_valid_for_work", "could_be_qualifying_child_of_another"):
        if type(given[answer]) is not bool:
            raise _no(f"earned_income_credit {answer} must be true or false.")
    if given["form_8867"] not in FORM_8867:
        raise _no("earned_income_credit form_8867 must be 'not a paid preparer' or 'prepared by hand'.",
                  "A paid preparer attaches Form 8867 for this credit; Taxora does not print it here.")
    claims = q.get("claims")
    if claims and (claims["form_8867"] != given["form_8867"]
                   or claims["filer_ssns_valid_for_work"] != given["filer_ssns_valid_for_work"]):
        raise _no("claims and earned_income_credit give different answers for form_8867 or filer_ssns_valid_for_work.")
    born = _birth_dates(q, given["birth_dates"])
    children = _children(q, given["months_lived_with_you"])
    if any(p["qualifying_child"] and not p["ssn_valid_for_work"] for p, _ in with_months(q, given["months_lived_with_you"])):
        raise _no("A qualifying child without an SSN valid for work changes the earned income credit; "
                  "that case is not figured here.")
    # The confirm answers already say: U.S. main home, no nonresident alien, not claimed as a dependent.
    people = {who: {"birth_date": born[who].isoformat(), "valid_ssn_by_due_date": given["filer_ssns_valid_for_work"],
                    "nonresident_alien_part_of_2025": False, "files_form_2555": False,
                    "main_home_in_us_over_half_2025": True,
                    "could_be_qualifying_child_of_another": given["could_be_qualifying_child_of_another"],
                    "can_be_claimed_as_dependent": False} for who in born}
    invested = income["interest"] + tax_exempt + income["dividends"] + sum(
        max(v, Decimal(0)) for v in (gains["line7"] if gains else Decimal(0), rent["net"] if rent else Decimal(0)))
    return {"filer": people["taxpayer"], "spouse": people.get("spouse"), "children": children,
            "earned_income": f"{income['wages'] + (trade['profit'] - trade['half'] if trade else 0):.2f}",
            "worksheet": "B" if trade else "A",  # B is for the self-employed
            "investment_income": f"{invested:.2f}",
            "no_disallowance_requiring_8862": True}


def check_claim(q, result):
    """The claims_earned_income_credit answer must match what the credit came to."""
    credit, claimed = Decimal(result["credit"]), q["confirm"]["claims_earned_income_credit"]
    if claimed and not credit:
        raise _no(f"No earned income credit is due. {result['no_credit_reason'] or 'The EIC Table amount is zero'}",
                  "Set confirm claims_earned_income_credit to false.")
    if credit and not claimed:
        raise _no(f"This return is due an earned income credit of ${credit:,.0f}.",
                  "Set confirm claims_earned_income_credit to true.")


def schedule_eic(q, result):
    """Schedule EIC print values, or None without a qualifying child."""
    tests = result["schedule_eic"]["children"]
    listed = [(person, months) for person, months, test in
              ((*pair, test) for pair, test in zip(with_months(q, q["earned_income_credit"]["months_lived_with_you"]), tests))
              if test["qualifies"]][:3]  # the form has three columns, enough for the largest credit
    if not listed:
        return None
    filers = _birth_dates(q, q["earned_income_credit"]["birth_dates"]).values()
    name, ssn = header(q)
    out, wide = {(1, "w1"): name, (1, "w2"): ssn}, []
    for n, (person, months) in enumerate(listed):
        born = date.fromisoformat(person["birth_date"])
        younger = any(born > filer for filer in filers)
        full = f"{person['first'].strip()} {person['last'].strip()}"
        digits = person["ssn"].replace("-", "")
        relationship = person["relationship"].strip()
        wide += [(f"Schedule EIC child {n + 1} name", full, TEXT_WIDTH),
                 (f"Schedule EIC child {n + 1} relationship", relationship, TEXT_WIDTH)]
        out.update({(1, f"w{3 + n}"): full, (1, f"w{6 + n}"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
                    (1, f"w{21 + n}"): relationship, (1, f"w{24 + n}"): str(months)})
        out.update({(1, f"w{9 + 4 * n + i}"): digit for i, digit in enumerate(str(born.year))})
        if born.year > 2006 and younger:
            continue  # the form skips lines 4a and 4b
        if person["student"] and younger and born >= UNDER_24_FROM:
            out[1, f"cb{1 + 2 * n}"] = "X"
        else:
            out[1, f"cb{2 + 2 * n}"] = out[1, f"cb{7 + 2 * n}"] = "X"
    problems = too_wide(wide, 8)
    if problems:
        raise _no("; ".join(problems) + ".")
    return out
