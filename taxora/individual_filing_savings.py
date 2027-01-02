"""The saver's credit (Form 8880) and health savings accounts (Form 8889) on a 2025 or 2026 Form 1040 filing copy.

`form8880_savers_credit` and `form8889` figure the lines; this module checks the entries and fills the forms. Sources:
f8880--2025.pdf with its instructions, f8889--2025.pdf and i8889--2025.pdf, all pinned.

HSA money not spent on medical costs is income on Schedule 1 line 8f, and owes 20% more on Schedule 2 line 17c unless it was taken
out after age 65, disability or death. For 2026 `form8889` names its own sources. Refused rather than guessed: HSA
money over the 2026 limit, and a saver's credit that comes to nothing.
"""
from decimal import Decimal

from .form8880_savers_credit import savers_credit
from .form5329 import part7
from .form8889 import FAMILY, LIMITS, form8889
from .individual_schedules import _no, _whole_amount, header

SAVER_FACTS = ("no_contributor_was_a_student_or_born_after_january_1_2008", "rollovers_and_employer_contributions_left_out",
               "all_distributions_since_2023_entered", "distributions_on_a_joint_return_came_in_years_filed_jointly")
SAVER_FACTS_2026 = ("no_contributor_was_a_student_or_born_after_january_1_2009", SAVER_FACTS[1], "all_distributions_after_2023_entered",
                    SAVER_FACTS[3])
HSA_FACTS = ("high_deductible_health_plan", "no_other_disqualifying_coverage_or_medicare",
             "contributions_made_by_april_15_2026", "only_one_filer_has_an_hsa", "no_archer_msa_or_ira_funding_distribution",
             "no_rollover_or_excess_withdrawn", "no_testing_period_failed_in_2025")
HSA_FACTS_2026 = tuple(fact.replace("2026", "2027").replace("2025", "2026") for fact in HSA_FACTS)
HSA_AMOUNTS = ("contributions", "employer", "distributions", "medical_expenses")
HSA = {"owner", "same_coverage_all_year", "facts", *HSA_AMOUNTS}            # and age_55_by_end_of_ the tax year
FREE = "free_of_the_20_percent_tax"  # needed when some of the money was not spent on medical costs
ONE_HSA = "only_one_filer_has_an_hsa"
SHARE = "family_limit_share"                   # the second owner's part of the family limit, Form 8889 line 6
EXCESS = "excess_left_in_the_account"           # contributions over the limit that stay in: Form 5329 Part VII
EXCESS_FACTS = ("none_over_the_limit_from_2024",)
FAMILY_LIMIT = {2025: Decimal(FAMILY) / 100, 2026: Decimal(LIMITS[2026][1]) / 100}
IRA_LIMIT = Decimal("8000")  # with the extra $1,000 at 50


def _facts(given, facts, what):
    wrong = [fact for fact in facts if type(given) is not dict or given.get(fact) is not True]
    if wrong or set(given) != set(facts):
        raise _no(f"{what} needs these facts true: " + ", ".join(wrong or facts) + ".", "Otherwise prepare the form by hand.")


def _months(given):
    """Coverage on the first day of each month as `form8889` takes it. Only the counts and December matter to its limit."""
    if given["same_coverage_all_year"]:
        if given["coverage"] not in ("self", "family"):
            raise _no("hsa coverage must be self or family.")
        return [given["coverage"]] * 12
    part = given["part_year"]
    if type(part) is not dict or set(part) != {"self_only_months", "family_months", "december"}:
        raise _no("hsa part_year needs exactly: december, family_months, self_only_months.")
    own, family, december = part["self_only_months"], part["family_months"], part["december"]
    if any(type(n) is not int or n < 0 for n in (own, family)) or own + family > 12:
        raise _no("hsa part_year months must be whole numbers that add up to no more than 12 months.")
    if not own + family:
        raise _no("hsa part_year needs at least one month of coverage.")
    if 12 in (own, family):
        raise _no("hsa same_coverage_all_year must be true when all 12 months had the same coverage.")
    left = {"self": own, "family": family, "none": 12 - own - family}
    if not left.get(december):
        raise _no("hsa part_year december must be self, family or none, and agree with the month counts.",
                  "Give the coverage on December 1 of the tax year.")
    left[december] -= 1
    return [kind for kind, count in left.items() for _ in range(count)] + [december]


def hsas(q):
    """[(owner, `form8889` result)], one for each spouse with an HSA; empty without the entry.

    Form 8889 (2025) line 6 and its instructions: when either spouse has family coverage both are treated as having it,
    and they split the family limit as they agree.
    """
    if "second_hsa" in q and ("hsa" not in q or "spouse" not in q):
        raise _no("second_hsa needs a first HSA." if "hsa" not in q else "second_hsa is only for a joint return.",
                  "Enter the first account under hsa." if "hsa" not in q else "Remove the second_hsa entry.")
    if "hsa" not in q:
        return []
    given, second = q["hsa"], q.get("second_hsa")
    year = q.get("tax_year", 2025)
    asked, most = HSA | {f"age_55_by_end_of_{year}"}, FAMILY_LIMIT[year]
    if type(given) is dict and type(given.get("same_coverage_all_year")) is not bool:
        raise _no("hsa same_coverage_all_year must be true or false.")
    wanted = asked | {"coverage" if type(given) is not dict or given["same_coverage_all_year"] else "part_year"}
    if type(given) is not dict or set(given) - {FREE, EXCESS} != wanted:
        raise _no("hsa needs exactly: " + ", ".join(sorted(wanted)) + ".")
    facts = given["facts"]
    if second is not None and type(facts) is dict:
        if facts.get(ONE_HSA) is not False:
            raise _no(f"There is a second_hsa, so the hsa fact {ONE_HSA} must be false.")
        facts = {**facts, ONE_HSA: True}
    _facts(facts, HSA_FACTS if year == 2025 else HSA_FACTS_2026, "hsa")
    owner = given["owner"]
    if owner not in ("taxpayer", "spouse") or owner not in q:
        raise _no("hsa owner must be taxpayer, or spouse on a joint return.")
    if second is None:
        return [(owner, _account(q, "hsa", given, owner, _months(given)))]
    if not given["same_coverage_all_year"]:
        raise _no("Two HSAs need the same coverage in every month of the year.", "Prepare both Forms 8889 by hand.")
    months = _months(given)
    family = months[0] == "family"
    keys = (asked - {"owner", "same_coverage_all_year", "facts"}) | {"coverage"} | ({SHARE} if family else set())
    if type(second) is not dict or second.get("coverage") not in ("self", "family"):
        raise _no("second_hsa coverage must be self or family.")
    if second["coverage"] != given["coverage"]:
        raise _no("When one spouse has family coverage, both are treated as having it.", "Then choose family for both.")
    if set(second) - {FREE, EXCESS} != keys:
        raise _no("second_hsa needs exactly: " + ", ".join(sorted(keys)) + f". {SHARE} is only for family coverage.")
    shares = (None, None)
    if family:
        share = _whole_amount(second[SHARE], f"second_hsa {SHARE}")
        if share > most:
            raise _no(f"second_hsa {SHARE} can't be more than the family limit of ${most:,.0f}.")
        shares = (most - share, share)
    other = "spouse" if owner == "taxpayer" else "taxpayer"
    return [(owner, _account(q, "hsa", given, owner, months, shares[0])),
            (other, _account(q, "second_hsa", second, other, months, shares[1]))]


def _account(q, entry, given, owner, months, share=None):
    year = q.get("tax_year", 2025)
    older = given[f"age_55_by_end_of_{year}"]
    if type(older) is not bool:
        raise _no(f"{entry} age_55_by_end_of_{year} must be true or false.")
    if not older and (q.get("age_blind", {}).get(owner, {}).get("born_before_1961_01_02") or q[owner].get("born_before_1962")):
        raise _no(f"{entry} age_55_by_end_of_{year} disagrees with the age 65 answer.")
    amount = {name: _whole_amount(given[name], f"{entry} {name}") for name in HSA_AMOUNTS}
    if not any(amount[name] for name in HSA_AMOUNTS[:3]):
        raise _no(f"{entry} has nothing to report.", f"Remove the {entry} entry.")
    taxable = max(amount["distributions"] - amount["medical_expenses"], Decimal(0))
    if taxable and FREE not in given:
        raise _no(f"${taxable:,.2f} of HSA money was not spent on medical costs. Give {entry} {FREE}.",
                  "Enter the part taken out after age 65, disability or death, or 0 for none.")
    free = _whole_amount(given.get(FREE, "0"), f"{entry} {FREE}")
    if free > taxable:
        raise _no(f"{entry} {FREE} can't be more than the taxable ${taxable:,.2f}.")
    text = {name: f"{value:.2f}" for name, value in amount.items()}
    if older and "spouse" in q and {"self", "family"} <= set(months):
        raise _no("The instructions don't settle the $1,000 age 55 amount for a joint return with both self-only and family months.",
                  "Prepare Form 8889 by hand.")
    split = {} if share is None else {"spouse_separate_hsa_family": True, "line6_share": f"{share:.2f}"}
    done = form8889(months=months, age_55_or_older=older, married="spouse" in q, line2=text["contributions"],
                    line9_employer=text["employer"], line14a=text["distributions"], line15=text["medical_expenses"],
                    excepted_distributions=f"{free:.2f}", tax_year=year, **split)
    limit = f"over the {year} limit of ${Decimal(done['lines']['8']):,.2f}"
    if Decimal(done["excess_employer_contributions"]):
        raise _no(f"The {owner}'s employer put in HSA money {limit}.", "Prepare Forms 8889 and 5329 by hand.")
    over = Decimal(done["excess_contributions"])
    if year == 2026 and (over or EXCESS in given):       # Form 5329 is not on 2026 copies
        raise _no(f"The {owner}'s HSA contributions are {limit}." if over else f"{entry} {EXCESS} is not taken for 2026.",
                  "Take out the excess before the due date, or prepare Form 5329 by hand." if over else f"Remove {EXCESS}.")
    if over and EXCESS not in given:
        raise _no(f"The {owner}'s HSA contributions are {limit}.",
                  f"Take out the excess before the due date, or give {entry} {EXCESS} to pay the 6% tax on it.")
    if EXCESS not in given:
        return done
    left = given[EXCESS]
    if not over:
        raise _no(f"{entry} {EXCESS} is given, but the contributions aren't over the limit.", "Remove it.")
    if type(left) is not dict or set(left) != {"account_value", "facts"}:
        raise _no(f"{entry} {EXCESS} needs exactly: account_value, facts.")
    _facts(left["facts"], EXCESS_FACTS, f"{entry} {EXCESS}")
    value = _whole_amount(left["account_value"], f"{entry} {EXCESS} account_value")
    given_lines = {"42": "0.00", "43": "0.00", "44": "0.00", "47": f"{over:.2f}"}
    return {**done, "form5329": {**given_lines, **part7({**given_lines, "hsa_value": f"{value:.2f}"})}}


def _total(q, line):
    return sum((Decimal(done["lines"][line]) for _, done in hsas(q)), Decimal(0))


def hsa_deduction(q):
    return _total(q, "13")


def hsa_income(q):
    """Schedule 1 line 8f."""
    return _total(q, "16")


def hsa_tax(q):
    """{Schedule 2 line: amount} for line 17c, {} when nothing is due."""
    due = _total(q, "17b")
    return {"17c": f"{due:.2f}"} if due else {}


def hsa_excess(q):
    """{owner: Form 5329 Part VII lines} for contributions over the limit that stay in the account.

    Form 5329 (2025) prints the arithmetic: 6% of the smaller of the excess or the account's value on December 31, with
    2025 contributions made in 2026. Line 42 is zero, so lines 43 to 46 are skipped.
    """
    return {who: {line: done["form5329"][line] for line in ("42", "47", "48", "49")} for who, done in hsas(q) if "form5329" in done}


def hsa_values(q, owner, done):
    """Form 8889 print values for one owner. Part II is left blank without distributions."""
    lines = done["lines"]
    digits = q[owner]["ssn"].replace("-", "")
    shown = [str(n) for n in range(2, 14)]
    if Decimal(lines["14a"]):
        shown += ["14a", "14b", "14c", "15", "16"]
    if Decimal(lines["16"]):
        shown.append("17b")
    return {**({(1, "cb3"): "X"} if lines["17a"] else {}), (1, "w1"): header(q)[0], (1, "w2"): f"{digits[:3]}-{digits[3:5]}-{digits[5:]}",
            (1, "cb1" if lines["1"] == "self" else "cb2"): "X", **{(1, line): lines[line] for line in shown}}


def saver(q, agi, tax, earlier_credits, year=2025):
    """Form 8880, or None without the entry. `tax` is Form 1040 line 18, `earlier_credits` Schedule 3 lines 2 and 3."""
    if "savers_credit" not in q:
        return None
    given, filers = q["savers_credit"], [who for who in ("taxpayer", "spouse") if who in q]
    if type(given) is not dict or set(given) != {*filers, "distributions", "facts"}:
        raise _no("savers_credit needs exactly: " + ", ".join([*filers, "distributions", "facts"]) + ".")
    _facts(given["facts"], SAVER_FACTS if year == 2025 else SAVER_FACTS_2026, "savers_credit")
    people = {}
    for who, column in zip(filers, "ab"):
        row = given[who]
        if type(row) is not dict or set(row) != {"ira", "deferrals"}:
            raise _no(f"savers_credit {who} needs exactly: deferrals, ira.")
        ira, deferrals = (_whole_amount(row[name], f"savers_credit {who} {name}") for name in ("ira", "deferrals"))
        if year == 2025 and ira > IRA_LIMIT:  # from 2026 the line also takes ABLE contributions, and only 2,000 counts
            raise _no(f"savers_credit {who} ira is over $8,000, the most anyone can put in for 2025.")
        deducted = _whole_amount(q.get("ira_deduction", {}).get(who, {}).get("contribution", "0"), "ira_deduction contribution")
        if ira < deducted:
            raise _no(f"savers_credit {who} ira must include the ${deducted:,.2f} in ira_deduction.")
        people[column] = {"iras": f"{ira:.2f}", "deferrals": f"{deferrals:.2f}", "eligible": True}
    taken = _whole_amount(given["distributions"], "savers_credit distributions")
    done = savers_credit(filing_status=q["filing_status"], persons=people, line4=dict.fromkeys(people, f"{taken:.2f}"),
                         line8_agi=f"{agi:.2f}", form1040_line18=f"{tax:.2f}", schedule3_credits=f"{earlier_credits:.2f}", reviewed=True,
                         tax_year=year)
    if not done["credit"]:
        raise _no("No credit is due for the retirement savings contributions.", "Remove the savers_credit entry.")
    return {**done, "people": people, "line4": taken, "line8": agi}


def saver_values(q, done):
    """Form 8880 print values. Column (b) is only for a joint return."""
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "w9"): str(int(done["line9"] * 10))}  # the form prints the decimal point
    for column, boxes in (("a", ("1", "2", "3", "4", "5", "6")), ("b", ("w3", "w4", "w5", "w6", "w7", "w8"))):
        if column in done["people"]:
            person = done["people"][column]
            ira, deferrals = Decimal(person["iras"]), Decimal(person["deferrals"])
            amounts = (ira, deferrals, ira + deferrals, done["line4"], max(ira + deferrals - done["line4"], Decimal(0)), done["line6"][column])
            out.update({(1, box): f"{value:.2f}" for box, value in zip(boxes, amounts)})
    out.update({(1, line): f"{value:.2f}" for line, value in (("7", done["line7"]), ("8", done["line8"]), ("10", done["line10"]),
                                                              ("11", done["line11"]), ("12", done["credit"]))})
    return out
