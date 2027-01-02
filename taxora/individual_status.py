"""Married filing separately and qualifying surviving spouse on a 2025 Form 1040 filing copy.

Sources: f1040--2025.pdf and Publication 501 (2025), read as a stored web copy on 2027-01-01.

Refused rather than guessed on a separate return: community property states (Form 8958), and every entry whose rules change
or stop for a separate filer and were not checked here. Social security needs spouses who lived apart all year.
"""
from .corporate_filing import mail_problems
from .individual_schedules import _no
from .text_fit import ssn_problems, too_wide

COMMUNITY = {"AZ", "CA", "ID", "LA", "NV", "NM", "TX", "WA", "WI"}
ANSWERS = ("spouse_itemizes", "lived_apart_all_year", "lived_apart_last_six_months")
SEPARATE_FACTS = ("no_community_property_state_in_2025", "spouse_has_an_ssn")
SURVIVOR_FACTS = ("spouse_died_in_2023_or_2024", "not_remarried_by_december_31_2025",
                  "could_have_filed_jointly_in_the_year_of_death",
                  "child_or_stepchild_not_foster_lived_with_the_filer_all_year", "paid_over_half_of_home_costs")
SURVIVOR_FACTS_2026 = ("spouse_died_in_2024_or_2025", "not_remarried_by_december_31_2026", *SURVIVOR_FACTS[2:])
# The entries a separate return can use. The rest are refused.
SEPARATE_TAKES = {"dependents", "claims", "interest_payers", "dividend_payers", "foreign_trust", "foreign_accounts", "age_blind", "retirement", "early_withdrawals", "rollovers", "charitable_ira_gifts", "public_safety_premiums",
                  "itemized", "donated_goods", "direct_deposit", "capital_gains", "installment_sales", "land_exchange", "business", "second_business", "business_deduction", "farm", "farm_rental", "unreported_tips", "uncollected_tax_wages", "adjustments", "other_income", "tax_exempt",
                  "identity_pins", "payroll_taxes_withheld", "high_income", "car_loans", "separate", "excess_social_security", "extension_payment"}


def _facts(given, facts, what):
    wrong = [fact for fact in facts if type(given) is not dict or given.get(fact) is not True]
    if wrong or set(given) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise this filing status doesn't fit, "
                  "or the return needs work that isn't done here.")


def check(q, optional):
    """Refuse a status entry that is missing, misplaced or wrong."""
    status = q["filing_status"]
    for name, wanted in (("separate", "mfs"), ("surviving_spouse", "qss")):
        if (name in q) != (status == wanted):
            raise _no(f"Give {name} exactly when filing_status is {wanted}.")
    if status == "qss":
        _facts(q["surviving_spouse"], SURVIVOR_FACTS, "surviving_spouse")
        people = q.get("dependents")
        if type(people) is not list or not any(type(p) is dict and p.get("qualifying_child") is True and p.get("lived_with_you") is True
                                               for p in people):
            raise _no("A surviving spouse needs a listed qualifying child who lived with the filer.")
    if status == "mfs":
        _separate(q, optional)


def check_survivor_2026(q):
    """The same for a 2026 copy, whose dependents have a relationship from a list and other answers."""
    if ("surviving_spouse" in q) != (q["filing_status"] == "qss"):
        raise _no("Give surviving_spouse exactly when filing_status is qss.")
    if "surviving_spouse" in q:
        _facts(q["surviving_spouse"], SURVIVOR_FACTS_2026, "surviving_spouse")
        if not any(p["relationship"] in ("Son", "Daughter", "Stepchild") and p["lived_with_you_over_half_year"] for p in q.get("dependents", [])):
            raise _no("A surviving spouse needs a listed child or stepchild, not a foster child, who lived with the filer.")


def _separate(q, optional):
    given = q["separate"]
    if type(given) is not dict or set(given) != {"first", "last", "ssn", "facts", *ANSWERS}:
        raise _no("separate needs exactly: " + ", ".join(sorted({"first", "last", "ssn", "facts", *ANSWERS})) + ".")
    _facts(given["facts"], SEPARATE_FACTS, "separate")
    if any(type(given[name]) is not bool for name in ANSWERS):
        raise _no("separate: answer true or false for " + ", ".join(ANSWERS) + ".")
    if given["lived_apart_all_year"] and not given["lived_apart_last_six_months"]:
        raise _no("separate lived_apart_last_six_months must be true when the spouses lived apart all year.")
    names = {name: given[name] for name in ("first", "last")}
    problems = [f"separate {name} is missing" for name, text in names.items() if type(text) is not str or not text.strip()]
    problems += mail_problems(None, names) + ssn_problems({"spouse": given["ssn"], "taxpayer": q["taxpayer"].get("ssn")})
    if problems:
        raise _no("; ".join(problems) + ".")
    wide = too_wide([("separate name", spouse_name(q), 140)], 8)
    if wide:
        raise _no("; ".join(wide) + ".")
    if str(q["address"].get("state", "")).strip().upper() in COMMUNITY:
        raise _no("A separate return in a community property state needs Form 8958, which is not printed.")
    unusable = sorted((set(q) & optional) - SEPARATE_TAKES)
    if unusable:
        raise _no("Not figured on a separate return: " + ", ".join(unusable) + ".",
                  "Remove the entry, or prepare the return by hand.")
    if "social_security" in (q.get("retirement") or {}) and not given["lived_apart_all_year"]:
        raise _no("Social security on a separate return is figured only when lived_apart_all_year is true.")
    if "student_loan_interest" in (q.get("adjustments") or {}):
        raise _no("Married filing separately can't take the student loan interest deduction.", "Remove student_loan_interest.")
    if given["spouse_itemizes"] and "itemized" not in q:
        raise _no("When one spouse itemizes, the other must itemize too.", "Add the itemized entry.")


def spouse_name(q):
    return f"{q['separate']['first'].strip()} {q['separate']['last'].strip()}"


def spouse_itemizes(q):
    return "separate" in q and q["separate"]["spouse_itemizes"]


def may_claim_eic(q):
    """A separate filer can get the earned income credit only with a child and after living apart from July."""
    return "separate" not in q or q["separate"]["lived_apart_last_six_months"] and any(
        p["qualifying_child"] for p in q.get("dependents", []))


def header_values(q):
    """The Form 1040 page 1 and 2 boxes only these statuses use."""
    if "separate" not in q:
        return {}
    given = q["separate"]
    return {(1, "w19"): given["ssn"].replace("-", ""), (1, "w28"): spouse_name(q),
            **({(1, "cb41"): "X"} if given["lived_apart_last_six_months"] else {}),
            # Line 6d, asked of a filer with social security benefits.
            **({(1, "cb51"): "X"} if given["lived_apart_all_year"] and "social_security" in (q.get("retirement") or {}) else {}),
            **({(2, "cb3"): "X"} if given["spouse_itemizes"] else {})}
