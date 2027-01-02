"""Drafts and approved filing copies of a simple 2025 or 2026 Form 1040, in the return file of versions 1.0.15 to 1.0.22.

Tax year 2026 uses this file format. For 2025 `individual_filing` covers many more situations with its own format; files
saved by those versions still work here, and `filing_approval` picks the module with `wants`.

Built: single, married filing jointly or head of household, with up to four dependents (child tax
credit, other dependent credit and Schedule 8812); W-2 wages, interest and dividends (with Schedule B),
pensions, IRA distributions, Social Security benefits and unemployment (Schedule 1); the earned income credit
(with Schedule EIC); itemized deductions (Schedule A); educator expenses and student loan
interest; sales
reported on 1099-B with basis and no adjustments, and capital gain distributions (Schedule D);
one profitable cash-method business (Schedules C and SE, Form 8995); standard deduction with the age 65 and blind
additions and the Schedule 1-A senior deduction; Tax Table and qualified dividend worksheet, withholding and
estimated payments, refund by check (the IRS has largely stopped mailing them: add direct deposit). Every other fact is confirmed absent or the return is refused.
Source: f1040--2025.pdf (standard deduction amounts are printed beside line 12e).
"""
import json
import re
from datetime import date as _date
from decimal import Decimal
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from . import individual_2026
from . import individual_care_2026
from . import individual_additional_2026
from . import individual_claimed
from . import individual_early
from . import individual_education
from . import individual_extra_payments
from . import individual_filing_savings
from . import individual_head
from . import individual_home_energy
from . import individual_high_income
from . import individual_ira_2026
from . import individual_ira_basis
from . import individual_farm, individual_farm_rental
from . import individual_exchange, individual_installment, individual_k1_2026, individual_uncollected, individual_unreported_tips
from . import individual_other_income
from . import individual_rental_2026
from . import individual_rollovers
from . import individual_schedules
from . import individual_simple_business as individual_business
from . import individual_status
from .corporate_filing import _stamped_page, mail_problems
from .diagnostics import refuse
from .eic_2025 import LIMIT
from .eic_2026 import LIMIT as LIMIT_2026
from .field_map_generated import mapped_lines
from .filing_approval import signed
from .form1040_from_data import form1040_from_data
from .individual_schedule_a import salt_limit
from .form1040_pdf import _convert, default_template_dir  # noqa: F401 - filing_approval uses it
from .print_set import build_return_set
from .schedule_1a_1040 import schedule_1a
from .social_security_taxable import taxable_benefits
from .text_fit import ssn_problems, too_wide

STANDARD_DEDUCTION = {"single": "15750", "mfj": "31500", "hoh": "23625", "mfs": "15750"}
# Qualifying surviving spouse is taken only for 2026 here; `individual_filing` takes it for 2025.
STATUS_BOX = {"single": "cb8", "mfj": "cb10", "hoh": "cb9", "mfs": "cb12"}
# Each must be answered False; True means the return needs something this printer does not do.
CONFIRM_NOT = ("age_65_or_blind", "claimed_as_dependent", "has_dependents", "itemizes", "foreign_accounts",
               "claims_earned_income_credit", "other_income", "other_adjustments_or_credits",
               "tips_overtime_or_car_loan_deduction", "marketplace_insurance", "household_employment",
               "tax_exempt_interest", "dependent_care_or_employer_hsa", "deceased", "identity_protection_pin",
               "nonresident_or_dual_status_alien", "main_home_outside_us")
SCHEDULE_B_LIMIT = Decimal("1500")
# 2025 earned income credit limits for 0, 1, 2 and 3 or more children (taxora.eic_2025.LIMIT). Below these the
# filer may be owed a credit that is not figured here.
CHILD_RELATIONS = ("Son", "Daughter", "Stepchild", "Foster child", "Brother", "Sister", "Stepsibling",
                   "Half sibling", "Grandchild", "Niece", "Nephew")
OWN_CHILD = ("Son", "Daughter", "Stepchild")
RELATIONS = CHILD_RELATIONS + ("Parent", "Grandparent", "Aunt", "Uncle")
DEPENDENT = ("first", "last", "ssn", "relationship", "birth_date", "lived_with_you_over_half_year", "lived_in_us",
             "full_time_student", "disabled", "us_citizen_or_resident", "meets_dependent_tests")
YES_NO = DEPENDENT[5:]
EIC_ASKED = ("taxpayer_birth_date", "spouse_birth_date", "could_be_qualifying_child_of_another",
             "no_prior_disallowance")
ADJUSTMENTS = ("educator_expenses", "spouse_educator_expenses", "student_loan_interest")
ITEMIZED = ("medical", "state_income_taxes", "real_estate_taxes", "personal_property_taxes", "mortgage_interest",
            "mortgage_average_balance", "cash_gifts")
EIC_RELATION = {"Stepsibling": "stepbrother", "Half sibling": "half brother", "Grandchild": "descendant",
                "Niece": "descendant", "Nephew": "descendant"}
# Box widths in points, from the pinned 2025 Form 1040.
WIDTHS = {"first": 215, "last": 214, "street": 381, "apt": 48, "city": 294, "state": 63, "zip": 70,
          "occupation": 101}
AGI_LIMIT = Decimal("200000")
INCOME = ("wages", "medicare_wages", "interest", "dividends", "qualified_dividends", "ss_medicare_withheld",
          "pensions", "pensions_taxable", "ira_distributions", "ira_taxable", "social_security", "unemployment",
          "short_term_proceeds", "short_term_cost", "long_term_proceeds", "long_term_cost",
          "capital_gain_distributions")
# 2026 only, all on Schedule D but the first two. Losses are entered as positive amounts.
INCOME_2026 = ("section_199a_dividends", "reit_ptp_loss_from_2025", "k1_short_term_gains", "k1_long_term_gains", "short_term_loss_carryover", "long_term_loss_carryover")
SALES = (("1a", "short_term", (1, "w3"), (1, "w4"), (1, "w6")),
         ("8a", "long_term", (1, "w19"), (1, "w20"), (1, "w22")))
PAYMENTS = ("w2_withholding", "form1099_withholding", "estimated_payments")
DETAILS_2026 = (individual_claimed.ENTRY, individual_farm.ENTRY, individual_farm_rental.ENTRY, individual_unreported_tips.ENTRY, individual_uncollected.ENTRY, individual_installment.ENTRY, individual_exchange.ENTRY, *individual_extra_payments.ENTRIES, "second_business", "surviving_spouse", "released_children", "energy_credit_from_2025", "rollovers", "charitable_ira_gifts", "public_safety_premiums", "foreign_accounts", "k1_income", "foreign_tax", "early_withdrawals", "no_early_withdrawals", "rentals", "ira_deduction", "ira_basis", "other_income", "tax_exempt", "direct_deposit", "identity_pins")
PARTS = {"filing_status", "taxpayer", "spouse", "address", "digital_assets", "confirm", "income", "payments",
         "dependents", "paid_over_half_cost_of_home", "interest_payers", "dividend_payers",
         "earned_income_credit", "itemized",
         "business", "adjustments",
         "tax_year", "citizen_or_work_authorized", "decline_earned_income_credit", "mfs", "education", "lived_apart_last_six_months", "child_care", "savers_credit", "hsa", "second_hsa", "high_income", *DETAILS_2026, *individual_additional_2026.ENTRIES}
ONLY_2026 = {"child_care", "savers_credit", "hsa", "second_hsa", "high_income", *DETAILS_2026, *individual_additional_2026.ENTRIES}
OPTIONAL = PARTS - {"filing_status", "taxpayer", "address", "digital_assets", "confirm", "income", "payments"}
# Added to the standard deduction for each box checked on line 12d (Standard Deduction Chart).
AGE_OR_BLIND = {"single": 2000, "hoh": 2000, "mfj": 1600, "mfs": 1600}
MFS = ("spouse_name", "spouse_ssn", "spouse_itemizes", "lived_apart_all_year")
FLAGS = ("born_before_1961", "blind")                  # born before January 2, 1961
BOXES_12D = {"taxpayer": ("cb5", "cb6"), "spouse": ("cb7", "cb8")}
PERSON = ("first", "last", "ssn", "occupation")
PERSON_BOXES = {"taxpayer": (("w14", "first"), ("w15", "last"), ("w16", "ssn")),
                "spouse": (("w17", "first"), ("w18", "last"), ("w19", "ssn"))}
ADDRESS_BOXES = (("w20", "street"), ("w21", "apt"), ("w22", "city"), ("w23", "state"), ("w24", "zip"))


# Entries and answers that only this format has, for `wants`.
ONLY_HERE = {"tax_year", "lived_apart_last_six_months", "mfs", "paid_over_half_cost_of_home", "citizen_or_work_authorized", "decline_earned_income_credit"}
INSIDE = {"income": {"ss_medicare_withheld", *INCOME[6:]}, "taxpayer": {*FLAGS, "born_before_1962"}, "spouse": {*FLAGS, "born_before_1962"}}
WITHOUT_FACTS = {"earned_income_credit": set(EIC_ASKED), "itemized": set(ITEMIZED), "adjustments": set(ADJUSTMENTS),
                 "business": set(individual_business.FIELDS), "education": {"students", "no_refundable_aoc"}}


def wants(q):
    """Whether a return file is in this format rather than the one `individual_filing` takes."""
    if type(q) is not dict:
        return False
    people, payers = q.get("dependents"), [q.get("interest_payers"), q.get("dividend_payers")]
    return bool(ONLY_HERE & set(q)) or any(type(q.get(part)) is dict and names & set(q[part]) for part, names in INSIDE.items()) \
        or any(type(q.get(part)) is dict and set(q[part]) <= names for part, names in WITHOUT_FACTS.items()) \
        or type(people) is list and any(type(p) is dict and "meets_dependent_tests" in p for p in people) \
        or any(type(rows) is list and any(type(row) is list for row in rows) for rows in payers)


def _no(message, fix="Correct the return input."):
    return refuse("Form 1040", "filing copy", message, fix)


def _money(value, name):
    text = str(value)
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", text):
        raise _no(f"{name} must be an amount of zero or more, such as 1234.56.")
    return Decimal(text)


def _separate(q):
    """The facts a married-filing-separately return needs; no credit or deduction that takes a joint return."""
    given = q.get("mfs")
    if q["filing_status"] != "mfs":
        if given is not None:
            raise _no("mfs is only for a married filing separately return.")
        return
    if type(given) is not dict or set(given) != set(MFS):
        raise _no("A married filing separately return needs mfs with exactly: " + ", ".join(MFS) + ".")
    name, ssn = given["spouse_name"], given["spouse_ssn"]
    if not isinstance(name, str) or not name.strip():
        raise _no("mfs.spouse_name is missing.")
    if not isinstance(ssn, str) or not re.fullmatch(r"\d{3}-?\d{2}-?\d{4}", ssn):
        raise _no("mfs.spouse_ssn must have nine digits.")
    problems = mail_problems(None, {"spouse_name": name}) + too_wide([("spouse_name", name, 128)], 9)
    if problems:
        raise _no("; ".join(problems) + ".")
    if any(type(given[k]) is not bool for k in ("spouse_itemizes", "lived_apart_all_year")):
        raise _no("mfs.spouse_itemizes and mfs.lived_apart_all_year must be true or false.")
    if given["spouse_itemizes"] and "itemized" not in q:
        raise _no("When your spouse itemizes on a separate return, you must itemize too.", "Give itemized.")
    if "earned_income_credit" in q:
        raise _no("The earned income credit is not figured on a separate return.", "Remove earned_income_credit.")


def _checked(q):
    """Validate the input; return (income, payments) as Decimals."""
    if type(q) is not dict or set(q) - PARTS:
        raise _no("The return has unknown parts.", "Use only: " + ", ".join(sorted(PARTS)) + ".")
    missing = sorted(PARTS - OPTIONAL - set(q))
    if missing:
        raise _no("The return is missing: " + ", ".join(missing) + ".")
    status = q["filing_status"]
    year = _year(q)
    if not isinstance(status, str) or status not in YEARS[year]["standard"]:
        raise _no("filing_status must be single, mfj, mfs" + (", hoh or qss." if year == 2026 else " or hoh."))
    if year == 2026:
        _only_2026(q)
    elif ONLY_2026 & set(q):
        raise _no("This kind of return file takes this only for 2026: " + ", ".join(sorted(ONLY_2026 & set(q))) + ".", "Use the full 2025 screen, which takes it.")
    if (status == "mfj") != ("spouse" in q):
        raise _no("Give spouse exactly when the return is joint.")
    _separate(q)
    if type(q.get("lived_apart_last_six_months", False)) is not bool:
        raise _no("lived_apart_last_six_months must be true or false.")
    if q.get("lived_apart_last_six_months") and status not in ("mfs", "hoh"):
        raise _no("lived_apart_last_six_months is only for a separate return or a head of household.")
    dependents = _dependents(q)
    released = individual_head.released(q, year)
    if year == 2026:
        individual_status.check_survivor_2026(q)
        individual_claimed.check(q)
        individual_farm.check_beside(q)
        individual_farm_rental.check_beside(q)
    if status == "hoh":
        if q.get("paid_over_half_cost_of_home") is not True:
            raise _no("Head of household needs paid_over_half_cost_of_home to be true.")
        if not released and not any(d["lived_with_you_over_half_year"] or d["relationship"] == "Parent" for d in dependents):
            raise _no("Head of household here needs a listed dependent who lived with you over half the year, "
                      "a dependent parent" + (", or a child the other parent claims (released_children)." if year == 2026 else "."))
    confirm = q["confirm"]
    # has_dependents is true exactly when dependents are listed; every other answer is false.
    flagged = _flags(q)
    listed = {"has_dependents": bool(dependents), "age_65_or_blind": any(flagged.values()),
              "claims_earned_income_credit": "earned_income_credit" in q, "itemizes": "itemized" in q,
              "tips_overtime_or_car_loan_deduction": any(name in q for name in individual_additional_2026.ENTRIES),
              "tax_exempt_interest": "tax_exempt" in q, "identity_protection_pin": "identity_pins" in q,
              "foreign_accounts": "foreign_accounts" in q, "claimed_as_dependent": individual_claimed.ENTRY in q}
    unanswered = [name for name in CONFIRM_NOT if type(confirm) is not dict
                  or confirm.get(name) is not listed.get(name, False)]
    if unanswered or set(confirm) - set(CONFIRM_NOT):
        raise _no("A filing copy needs these answered: " + ", ".join(unanswered or sorted(confirm)) + ".",
                  "A return where one of these is true needs forms this printer does not produce.")
    if type(q["digital_assets"]) is not bool:
        raise _no("digital_assets must be true or false.")
    problems = []
    for who in ("taxpayer", "spouse"):
        if who not in q:
            continue
        person = q[who]
        flags = (YEARS[year]["aged"], "blind")
        if type(person) is not dict or set(person) - set(PERSON) - set(flags):
            raise _no(f"{who} takes only: " + ", ".join(PERSON) + ".")
        problems += [f"{who} {name} is missing" for name in PERSON
                     if not isinstance(person.get(name), str) or not person[name].strip()]
        text = {k: v for k, v in person.items() if k != "ssn" and k not in flags}
        problems += [f"{who} {p}" for p in mail_problems(None, text)]
        problems += too_wide([(f"{who} {k}", v, WIDTHS[k]) for k, v in text.items()], 10)
    address = q["address"]
    if type(address) is not dict or set(address) - {name for _, name in ADDRESS_BOXES} - {"apt"}:
        raise _no("address takes only street, apt, city, state and zip.")
    problems += [f"address {name} is missing" for name in ("street", "city", "state", "zip")
                 if not isinstance(address.get(name), str) or not address[name].strip()]
    problems += mail_problems(None, address)
    problems += too_wide([(f"address {k}", v, WIDTHS[k]) for k, v in address.items()], 10)
    numbers = {who: q[who].get("ssn") for who in ("taxpayer", "spouse") if who in q}
    numbers.update({f"dependent {n}": d["ssn"] for n, d in enumerate(dependents, 1)})
    problems += ssn_problems(numbers)
    if problems:
        raise _no("; ".join(problems) + ".")
    amounts = []
    for part, names in (("income", INCOME + (INCOME_2026 if year == 2026 else ())), ("payments", PAYMENTS)):
        given = q[part]
        if type(given) is not dict:
            raise _no(f"{part} takes only: " + ", ".join(names) + ".")
        if set(given) - set(names):
            raise _no(f"{part} takes only: " + ", ".join(names) + ". Others are not printed: "
                      + ", ".join(sorted(set(given) - set(names))) + ".")
        amounts.append({name: _money(given.get(name, "0"), name) for name in names})
    income, payments = amounts
    for name in INCOME_2026:
        income.setdefault(name, Decimal(0))
    if income["section_199a_dividends"] and income["section_199a_dividends"] + income["qualified_dividends"] > income["dividends"]:
        raise _no("section_199a_dividends and qualified_dividends together can't be more than dividends.",
                  "Copy boxes 1a, 1b and 5 of each Form 1099-DIV again.")
    if bool(income["section_199a_dividends"]) != ("reit_ptp_loss_from_2025" in q["income"]):
        raise _no("section_199a_dividends and reit_ptp_loss_from_2025 go together.",
                  "Enter the loss from line 17 of the 2025 Form 8995 as a positive amount, or 0 if there is none. Leave both out without these dividends.")
    if (income["k1_short_term_gains"] or income["k1_long_term_gains"]) and "k1_income" not in q:
        raise _no("k1_short_term_gains and k1_long_term_gains need the k1_income entry.", "Add the Schedule K-1 they came from.")
    told = income["told"] = individual_unreported_tips.figure(q, income["medicare_wages"], 2026) if individual_unreported_tips.ENTRY in q else None
    bare = income["bare"] = individual_uncollected.figure(q, income["medicare_wages"], 2026) if individual_uncollected.ENTRY in q else None
    if bare:
        income["wages"] += bare["income"]
    if told:
        income["wages"] += told["income"]       # line 1z from here on; lines 1a and 1c are set apart when printed
    swap = income["swap"] = individual_exchange.figure(q, 2026)
    notes = income["notes"] = individual_exchange.with_installments(individual_installment.figure(q, 2026), swap)
    for _line, term, *_boxes in SALES:
        have = [f"{term}_{part}" in q["income"] for part in ("proceeds", "cost")]
        if have[0] != have[1]:
            raise _no(f"Give both {term}_proceeds and {term}_cost.")
    gain = (income["short_term_proceeds"] - income["short_term_cost"] + income["long_term_proceeds"]
            - income["long_term_cost"] + income["capital_gain_distributions"]
            + income["k1_short_term_gains"] + income["k1_long_term_gains"] - income["short_term_loss_carryover"] - income["long_term_loss_carryover"]
            + (notes["short"] + notes["long"] if notes else 0))
    loss_limit = Decimal("-1500" if q["filing_status"] == "mfs" else "-3000")
    income["capital"] = max(gain, loss_limit)               # Schedule D line 21
    trades = None
    if _year(q) == 2026:
        trades = individual_business.both(q, income["wages"], _money, income["medicare_wages"])
        c, se = (trades["c"], individual_business.added(trades["sheets"])) if trades else (None, None)
    else:
        c, se = individual_business.figure(q, income["wages"], _money)
    income["trades"] = trades
    half = Decimal(se["lines"]["13"]) if se else Decimal(0)
    income["business"] = Decimal(c["line31"]) - half if c else Decimal(0)
    income["schedule_c"], income["schedule_se"] = c, se
    income["sep"], income["health"] = (-amount for amount in individual_business.adjustments(q, c, half)) if c else (Decimal(0),) * 2
    income["home"] = individual_business.home_costs(q, trades["parts"][0][1] if trades else c) if c else None
    given = q.get("adjustments", {})
    names = ADJUSTMENTS + (("early_withdrawal_penalty",) if _year(q) == 2026 else ())
    if type(given) is not dict or set(given) - set(names):
        raise _no("adjustments takes only: " + ", ".join(names) + ".")
    adjust = {name: _money(given.get(name, "0"), name) for name in (*ADJUSTMENTS, "early_withdrawal_penalty")}
    income["penalty"] = -adjust["early_withdrawal_penalty"]
    income["other_lines"] = individual_other_income.figure(q)
    if "7" in income["other_lines"]:
        raise _no("other_income does not take unemployment here.", "Enter unemployment under income.")
    income["other"] = sum(income["other_lines"].values(), Decimal(0))
    income["tax_exempt"] = individual_other_income.tax_exempt(q)
    if adjust["spouse_educator_expenses"] and q["filing_status"] != "mfj":
        raise _no("spouse_educator_expenses needs a joint return.")
    limit = YEARS[_year(q)]["educator"]
    income["lived_apart"] = q["filing_status"] == "mfs" and q["mfs"]["lived_apart_all_year"]
    income["educator"] = -(min(adjust["educator_expenses"], limit) + min(adjust["spouse_educator_expenses"], limit))
    income["hsa_income"], income["hsa_deduction"] = individual_filing_savings.hsa_income(q), -individual_filing_savings.hsa_deduction(q)
    # Form 8582 line 6 leaves out half of self-employment tax, social security and the student loan deduction.
    income["rental"] = income["ira_deduction"] = Decimal(0)
    share = individual_k1_2026.figure(q, income)
    income["k1_share"] = share
    income["k1"], income["k1_half"] = (share["net"], -share["half"]) if share else (Decimal(0),) * 2
    income["partner"] = share["work"]["profit"] - share["half"] if share and share["work"] else Decimal(0)
    if income["partner"] and share["half"]:
        income["schedule_se"], half = share["work"]["se"], share["half"]
    grown = income["grown"] = individual_farm.figure(q, income, 2026) if individual_farm.ENTRY in q else None
    income["farm"] = grown["profit"] - grown["half"] if grown else Decimal(0)
    if grown:
        income["partner"], half = income["farm"], grown["half"]                # earned the same way
        income["schedule_se"] = grown["se"] if half else None
    income["rent"] = individual_rental_2026.figure(q, sum(income[k] for k in TAXABLE) + half)
    income["rent"] = individual_farm_rental.figure(q, 2026) or income["rent"]        # never both
    income["rental"] = income["rent"]["net"] if income["rent"] else Decimal(0)
    income["ira_deduction"] = -individual_ira_2026.figure(q, sum(income[k] for k in TAXABLE), income["wages"], income["business"] + income["sep"] + income["partner"])
    income["untaxed"] = individual_rollovers.figure_2026(q, income) if year == 2026 else None
    individual_schedules.account_values(q)                         # refuses an entry that can't be printed
    income["basis"] = individual_ira_basis.figure_2026(q, income, income["wages"] + max(income["business"] + income["sep"] + income["partner"], Decimal(0)),
                                                       income["untaxed"]["ira"] if income["untaxed"] else Decimal(0))
    income["early"] = individual_early.figure_2026(
        q, income, sum(Decimal(sheet.get((2, "18"), "0")) for sheet in income["basis"])) if year == 2026 else None
    if adjust["student_loan_interest"] and q["filing_status"] == "mfs":
        raise _no("The student loan interest deduction is not allowed on a separate return.",
                  "Remove student_loan_interest.")
    income["student_loan_paid"], income["student_loan"] = adjust["student_loan_interest"], Decimal(0)
    # Student loan interest worksheet: income before this deduction, phased out over $15,000 ($30,000 joint).
    joint = q["filing_status"] == "mfj"
    over = _agi(q["filing_status"], income) - YEARS[_year(q)]["loan_start"][joint]
    allowed = min(income["student_loan_paid"], Decimal(2500))
    share = min(max(over, Decimal(0)) / (30000 if joint else 15000), Decimal(1))
    income["student_loan"] = allowed - (allowed * share).quantize(Decimal("0.01"))
    if "medicare_wages" not in q["income"] and income["wages"]:
        raise _no("medicare_wages (W-2 box 5) is missing.")
    ceiling = Decimal(125000) if status == "mfs" else AGI_LIMIT
    if year == 2025 and income["medicare_wages"] > ceiling:
        raise _no(f"Medicare wages over ${ceiling:,.0f} call for Form 8959, which is not printed.")
    earnings = Decimal(income["schedule_se"]["lines"]["6"]) if income["schedule_se"] else Decimal(0)
    shared = {"mfj": 250000, "mfs": 125000}.get(status, 200000)     # Form 8959 lines 5 and 9: one limit for pay and earnings
    if year == 2025 and earnings and income["medicare_wages"] + earnings > shared:
        raise _no(f"Medicare wages and self-employment earnings over ${shared:,.0f} together call for Form 8959, which is not printed.",
                  "Type this return in the 2025 Form 1040 form, which prints Form 8959.")
    if sum(_is_ctc(d, year) for d in dependents) >= 3 and "ss_medicare_withheld" not in q["income"]:
        raise _no("With three or more children give ss_medicare_withheld (W-2 boxes 4 and 6).")
    for taxable, gross in (("pensions_taxable", "pensions"), ("ira_taxable", "ira_distributions"),
                           ("qualified_dividends", "dividends")):
        if income[taxable] > income[gross]:
            raise _no(f"{taxable.replace('_', ' ')} can't be more than {gross.replace('_', ' ')}.")
    for name in ("interest", "dividends"):
        _payers(q, name, income[name])
    total = _agi(status, income)
    # The credit needs earned income; without a child it also stops at age 65.
    aged = YEARS[year]["aged"]
    children = len(dependents) + len(released)          # a released child still counts for this credit
    too_old = not children and all(flagged[f"{who} {aged}"] for who in ("taxpayer", "spouse") if who in q)
    limits = LIMIT_2026 if year == 2026 else LIMIT
    declined = year == 2026 and q.get("decline_earned_income_credit") is True
    # A separate filer gets the credit only when living apart from the spouse with a qualifying child.
    barred = status == "mfs" and not (children and q["mfs"]["lived_apart_all_year"])
    if individual_claimed.ENTRY in q:
        barred = True
        less = sum(income[k] for k in ("educator", "hsa_deduction", "penalty", "ira_deduction", "sep", "health"))      # all negative
        individual_claimed.check_unearned(q, total - less, income["wages"] + income["business"] + income["farm"])
    if (not barred and "earned_income_credit" not in q and (income["wages"] or income["business"] or income["partner"]) and not too_old
            and not declined and total < limits[status == "mfj"][min(3, children)]):
        if year == 2026:
            raise _no("Income this low may qualify for the earned income credit, which needs the 2026 Schedule 3-A.",
                      "Wait for Schedule 3-A, or set decline_earned_income_credit true to give the credit up.")
        raise _no("Income this low may qualify for the earned income credit.",
                  "Give earned_income_credit (birth dates and two answers) so it can be figured.")
    if year == 2025 and total > ceiling:
        raise _no(f"Income over ${ceiling:,.0f} can call for Forms 8959 and 8960, which are not printed.")
    return income, payments


def _flags(q):
    """{"taxpayer born_before_1961": bool, ...} for line 12d (born_before_1962 for 2026)."""
    out = {}
    for who in ("taxpayer", "spouse"):
        person = q.get(who) if type(q.get(who)) is dict else {}
        for flag in (YEARS[_year(q)]["aged"], "blind"):
            if type(person.get(flag, False)) is not bool:
                raise _no(f"{who} {flag} must be true or false.")
            out[f"{who} {flag}"] = person.get(flag, False)
    return out


def _payers(q, name, total):
    """Schedule B rows, needed over $1,500 of interest or of dividends."""
    part = "interest_payers" if name == "interest" else "dividend_payers"
    rows = q.get(part, [])
    if total <= SCHEDULE_B_LIMIT and not rows:
        return []
    if not rows:
        raise _no(f"Taxable {name} over $1,500 needs Schedule B: give {part}, a list of [payer name, amount].")
    limit = 14 if name == "interest" else 15
    if type(rows) is not list or len(rows) > limit or any(
            type(r) is not list or len(r) != 2 or not isinstance(r[0], str) or not r[0].strip() for r in rows):
        raise _no(f"{part} takes at most {limit} rows of [payer name, amount].")
    rows = [(r[0].strip(), _money(r[1], part)) for r in rows]
    if sum(amount for _, amount in rows) != total:
        raise _no(f"{part} must add up to income.{name}.")
    problems = [p for payer, _ in rows for p in mail_problems(None, {part: payer})]
    problems += too_wide([(part, payer, 250) for payer, _ in rows], 8)
    if problems:
        raise _no("; ".join(problems) + ".")
    return rows


# Rev. Proc. 2025-32 .14 for 2026.
YEARS = {2025: {"standard": STANDARD_DEDUCTION, "extra": AGE_OR_BLIND, "aged": "born_before_1961",
                "educator": Decimal(300), "loan_start": {False: Decimal(85000), True: Decimal(170000)}},
         2026: {"standard": {"single": Decimal("16100"), "mfj": Decimal("32200"), "hoh": Decimal("24150"),
                             "mfs": Decimal("16100"), "qss": Decimal("32200")},
                "extra": {"single": 2050, "hoh": 2050, "mfj": 1650, "mfs": 1650, "qss": 1650}, "aged": "born_before_1962",
                "educator": Decimal(350), "loan_start": {False: Decimal(85000), True: Decimal(175000)}}}


def _year(q):
    year = q.get("tax_year", 2025) if type(q) is dict else 2025
    if type(year) is not int or year not in YEARS:
        raise _no("tax_year must be 2025 or 2026.")
    return year


def template_dir(year):
    """The folder of official PDFs for the year, or None."""
    return default_template_dir(year=year)


def _only_2026(q):
    """Refuse what the 2026 copy cannot print yet."""
    if "itemized" in q:
        raise _no("The IRS has not posted the 2026 Schedule A, so a 2026 itemized return cannot be printed.",
                  "Wait for the final 2026 Schedule A.")
    later = [name for name in ("earned_income_credit",) if name in q]
    if later:
        raise _no(f"The 2026 copy does not print these yet: {', '.join(later)}.",
                  "Use the 2026 estimate screens, or wait for a later Taxora release.")
    given = q.get("citizen_or_work_authorized")
    if type(given) is not dict or any(type(given.get(w)) is not bool for w in ("taxpayer", "spouse") if w in q):
        raise _no("The 2026 Form 1040 asks: give citizen_or_work_authorized true or false for each filer.")


TAXABLE = ("wages", "interest", "dividends", "pensions_taxable", "ira_taxable", "unemployment", "capital", "business", "educator", "hsa_income", "hsa_deduction", "other", "penalty", "rental", "ira_deduction", "sep", "health", "k1", "k1_half", "farm")


def _social_security(status, income):
    other = sum(income[k] for k in TAXABLE)
    if other < 0 and (income["business"] < 0 or income["farm"] < 0 or income["rental"] < 0):
        raise _no("The business, farm or rental loss is more than the other income, which may leave a net operating loss.",
                  "Prepare the net operating loss by hand.")
    if status == "mfs":
        if not income["social_security"]:
            return Decimal(0)
        if not income["lived_apart"]:
            raise _no("Social Security on a separate return is figured here only when the spouses lived apart "
                      "all year.", "Figure it with IRS Publication 915, or prepare this return another way.")
        status = "mfs_apart"
    return Decimal(taxable_benefits(f"{income['social_security']:.2f}", status, f"{other:.2f}",
                                    adjustments=f"{income['tax_exempt']:.2f}"))


def _agi(status, income):
    return (sum(income[k] for k in TAXABLE) - income["student_loan"]
            + _social_security(status, income))


def apart(q):
    """(lived apart from the spouse for the last six months, line 6d applies): two boxes on Form 1040 page 1."""
    all_year = q["filing_status"] == "mfs" and q["mfs"]["lived_apart_all_year"]
    return (all_year or q.get("lived_apart_last_six_months") is True,
            all_year and bool(Decimal(str(q["income"].get("social_security") or "0"))))


def _itemized(q, agi, standard):
    """{line: Decimal} for Schedule A, or None when the standard deduction is taken."""
    if "itemized" not in q:
        return None
    given = q["itemized"]
    if type(given) is not dict or set(given) - set(ITEMIZED):
        raise _no("itemized takes only: " + ", ".join(ITEMIZED) + ".")
    v = {name: _money(given.get(name, "0"), name) for name in ITEMIZED}
    status = q["filing_status"]
    if v["mortgage_interest"]:
        if not v["mortgage_average_balance"]:
            raise _no("Give mortgage_average_balance, the average balance of the loan in 2025.")
        if v["mortgage_average_balance"] > (375000 if status == "mfs" else 750000):
            raise _no("A mortgage over $750,000 ($375,000 separate) needs the Publication 936 limit, which is not figured.")
    cents = Decimal("0.01")
    floor = (max(agi, 0) * Decimal("0.075")).quantize(cents)
    limit, _work = salt_limit(status, int(agi * 100))
    a = {"1": v["medical"], "2": agi, "3": floor, "4": max(v["medical"] - floor, Decimal(0)),
         "5a": v["state_income_taxes"], "5b": v["real_estate_taxes"], "5c": v["personal_property_taxes"]}
    a["5d"] = a["5a"] + a["5b"] + a["5c"]
    a["5e"] = a["7"] = min(a["5d"], Decimal(limit) / 100)
    a["8a"] = a["8e"] = a["10"] = v["mortgage_interest"]
    a["11"] = a["14"] = v["cash_gifts"]
    if v["cash_gifts"] > max(agi, 0) * Decimal("0.60"):
        raise _no("Cash gifts over 60% of income carry forward, which is not figured.")
    a["17"] = a["4"] + a["7"] + a["10"] + a["14"]
    if a["17"] <= standard:
        raise _no(f"Itemized deductions of {a['17']:,.2f} are not more than the standard deduction of "
                  f"{standard:,}; remove itemized.")
    return a


def _schedule1(income):
    """The entered Schedule 1 amounts, or None."""
    part1 = {line: f"{value:.2f}" for line, value in (("7", income["unemployment"]), ("8f", income["hsa_income"]), ("5", income["rental"] + income["k1"]), ("6", income["grown"]["profit"] if income["grown"] else Decimal(0)), *income["other_lines"].items())
             if value}
    part2 = {line: f"{value:.2f}" for line, value in (("11", -income["educator"]), ("13", -income["hsa_deduction"]), ("16", -income["sep"]), ("17", -income["health"]), ("18", -income["penalty"]), ("20", -income["ira_deduction"]), ("21", income["student_loan"]))
             if value}
    out = {**({"part1": part1} if part1 else {}), **({"part2": part2} if part2 else {})}
    return out or None


def _capital(q, income):
    """The Schedule D entries, or None without any sale or distribution."""
    notes = income["notes"]
    if not notes and not any(name in q["income"] for name in INCOME[-5:]) and not any(income[name] for name in INCOME_2026[2:]):
        return None
    out = {line: f"{income[term + '_proceeds'] - income[term + '_cost']:.2f}" for line, term, *_boxes in SALES}
    entries = {"line1a": out["1a"], "line8a": out["8a"], "line13": f"{income['capital_gain_distributions']:.2f}"}
    long_term = Decimal(out["8a"]) + income["capital_gain_distributions"] + income["k1_long_term_gains"] - income["long_term_loss_carryover"]
    short_term = Decimal(out["1a"]) + income["k1_short_term_gains"] - income["short_term_loss_carryover"]
    if any(income[name] for name in INCOME_2026[2:]):
        entries.update(line5=f"{income['k1_short_term_gains']:.2f}", line12=f"{income['k1_long_term_gains']:.2f}",
                       carryover={"line6": f"{income['short_term_loss_carryover']:.2f}", "line14": f"{income['long_term_loss_carryover']:.2f}"})
    if notes:
        entries.update(line4=f"{notes['short']:.2f}", line11=f"{notes['long']:.2f}")
        short_term, long_term = short_term + notes["short"], long_term + notes["long"]
    if _year(q) == 2026 and long_term > 0 and long_term + short_term > 0:
        # Plain stock sales and distributions: nothing for the 28% or section 1250 worksheets.
        entries["part3"] = {"line18": "0", "line19": "0", "filing_form4952": False, "reviewed": True}
    return entries


def _schedule_d(q, income, result):
    out = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"], (1, "cb2"): "X"}   # no opportunity fund
    for _line, term, proceeds, cost, gain in SALES:
        if income[term + "_proceeds"] or income[term + "_cost"]:
            out[proceeds] = f"{income[term + '_proceeds']:.2f}"
            out[cost] = f"{income[term + '_cost']:.2f}"
            out[gain] = f"{income[term + '_proceeds'] - income[term + '_cost']:.2f}"
    for key, value in result["lines"].items():
        for page in (1, 2):
            if key in ("7", "13", "15", "16", "18", "19", "21") and f"p{page}:{key}" in mapped_lines("1040sd", 2025):
                if Decimal(value):
                    out[(page, key)] = f"{abs(Decimal(value)):.2f}" if key == "21" else value
    answers = result["questions"]
    for number, yes, no in (("17", "cb1", "cb2"), ("20", "cb3", "cb4"), ("22", "cb5", "cb6")):
        if number in answers:
            out[(2, yes if answers[number] == "yes" else no)] = "X"
    return out


def _eic(q, income):
    """The eic= argument of form1040_from_data, or None when the credit is not claimed."""
    if "earned_income_credit" not in q:
        return None
    asked, joint = q["earned_income_credit"], q["filing_status"] == "mfj"
    if type(asked) is not dict or set(asked) - set(EIC_ASKED):
        raise _no("earned_income_credit takes only: " + ", ".join(EIC_ASKED) + ".")
    if asked.get("no_prior_disallowance") is not True:
        raise _no("A credit disallowed in an earlier year needs Form 8862, which is not printed; "
                  "no_prior_disallowance must be true.")
    if type(asked.get("could_be_qualifying_child_of_another")) is not bool:
        raise _no("earned_income_credit.could_be_qualifying_child_of_another must be true or false.")

    def person(who):
        born = asked.get(f"{who}_birth_date")
        _birth_date(born, f"{who}_birth_date")
        return {"birth_date": born, "valid_ssn_by_due_date": not q[who]["ssn"].startswith("9"),
                "nonresident_alien_part_of_2025": False, "files_form_2555": False,
                "main_home_in_us_over_half_2025": True, "can_be_claimed_as_dependent": False,
                "could_be_qualifying_child_of_another": asked["could_be_qualifying_child_of_another"]}

    children = []
    for n, d in enumerate(q.get("dependents") or [], 1):
        if d["relationship"] not in CHILD_RELATIONS:
            continue
        months = d.get("months_in_home")
        if type(months) is not int or not 0 <= months <= 12:
            raise _no(f"dependent {n}: give months_in_home (0 to 12 months lived with you in the United States).")
        children.append({"relationship": EIC_RELATION.get(d["relationship"], d["relationship"].lower()),
                         "birth_date": d["birth_date"], "permanently_totally_disabled": d["disabled"],
                         "full_time_student": d["full_time_student"], "valid_ssn": not d["ssn"].startswith("9"),
                         "days_lived_with_you_in_us": 365 if months >= 7 else months * 30})
    return {"filer": person("taxpayer"), "spouse": person("spouse") if joint else None, "children": children,
            "married": False, "earned_income": f"{income['wages'] + income['business']:.2f}",
            "investment_income": f"{income['interest'] + income['dividends'] + max(income['capital'], 0):.2f}",
            "no_disallowance_requiring_8862": True, "worksheet": "B" if "business" in q else "A"}


def _birth_date(value, name, year=2025):
    try:
        born = _date.fromisoformat(value)
    except (TypeError, ValueError):
        born = None
    if born is None or born.isoformat() != value or not 1900 <= born.year <= year:
        raise _no(f"{name} must be a birth_date through {year}, such as 1990-05-01.")
    return born


def _age(d, year=2025):
    return year - int(d["birth_date"][:4])      # age at the end of the tax year


def _is_child(d):
    """A qualifying child: one who lived with the filer, or whom the other parent released on Form 8332."""
    return d["relationship"] in CHILD_RELATIONS and (d["lived_with_you_over_half_year"] or d.get("form_8332", False))


def _is_ctc(d, year=2025):
    return (_age(d, year) < 17 and _is_child(d)
            and d["us_citizen_or_resident"] and not d["ssn"].startswith("9"))


def _dependents(q):
    given = q.get("dependents", [])
    if type(given) is not list or len(given) > (10 if _year(q) == 2026 else 4):
        raise _no("List at most ten dependents." if _year(q) == 2026 else
                  "List at most four dependents; more need a statement that is not printed.")
    for n, d in enumerate(given, 1):
        who = f"dependent {n}"
        if type(d) is not dict or set(d) - {"months_in_home", *(("form_8332",) if _year(q) == 2026 else ())} != set(DEPENDENT):
            raise _no(f"{who} needs exactly: " + ", ".join(DEPENDENT) + ".")
        if any(type(d[k]) is not bool for k in YES_NO):
            raise _no(f"{who}: " + ", ".join(YES_NO) + " must be true or false.")
        if type(d.get("form_8332", False)) is not bool:
            raise _no(f"{who}: form_8332 must be true or false.")
        if d.get("form_8332") and (d["lived_with_you_over_half_year"] or d["relationship"] not in OWN_CHILD):
            raise _no(f"{who}: form_8332 is only for the filer's own child who lived mainly with the other parent.", "Correct the answers about the child.")
        if not d["meets_dependent_tests"]:
            raise _no(f"{who}: confirm the dependency tests with meets_dependent_tests, or remove the person.")
        texts = {k: d[k] for k in ("first", "last", "relationship")}
        if any(not isinstance(v, str) or not v.strip() for v in texts.values()) or not isinstance(d["ssn"], str):
            raise _no(f"{who} needs a first name, last name, ssn and relationship.")
        if d["relationship"] not in RELATIONS:
            raise _no(f"{who} relationship must be one of: " + ", ".join(RELATIONS) + ".")
        _birth_date(d["birth_date"], who, _year(q))
        problems = mail_problems(None, texts) + too_wide([(f"{who} {k}", v, 106) for k, v in texts.items()], 8)
        if problems:
            raise _no(f"{who}: " + "; ".join(problems) + ".")
    return given


def compute(q):
    """Every printed Form 1040 amount for a simple return."""
    return _compute(q)[0]


def _qbi(q, income, year):
    """The qbi argument of form1040_from_data: the businesses, with any section 199A dividends, or None."""
    found, special = _trades(q, income, year), income["section_199a_dividends"]
    return {"trades": [], **(found or {}), "reit_ptp": f"{special:.2f}",
            "reit_ptp_loss_carryforward": f"{income['reit_ptp_loss_from_2025']:.2f}"} if special else found


def _trades(q, income, year):
    if income["grown"]:
        return {"trades": [{"qbi": row["qbi"], "materially_participates": True} for row in income["grown"]["qbi"]]}
    share = income["k1_share"]
    shares = individual_k1_2026.trades(share) if share else []
    if not income["schedule_c"]:
        if not shares:
            return None
        carried = f"{share['carried']:.2f}"
        return {"trades": shares, **({"qbi_loss_carryforward": carried, "qbi_loss_carryforward_active": carried} if share["carried"] else {})}
    if year == 2025:
        return {"trades": [{"qbi": f"{income['business'] + income['sep'] + income['health']:.2f}"}]}
    carried = f"{_money(q['business']['qbi_loss_from_2025'], 'qbi_loss_from_2025'):.2f}"
    # All of last year's loss counts as active: the business is one the owner works in, and that gives the smaller deduction.
    return {"trades": [*({"qbi": f"{amount:.2f}", "materially_participates": True} for *_, amount in individual_business.qualified(income)), *shares],
            **({"qbi_loss_carryforward": carried, "qbi_loss_carryforward_active": carried} if Decimal(carried) else {})}


def _compute(q):
    """(Form 1040 lines, Schedule 8812 result or None, Schedule 1-A result or None)."""
    income, payments = _checked(q)
    year = _year(q)
    dependents = q.get("dependents") or []
    children = None
    if dependents:
        kind = lambda ssn: "itin" if ssn.startswith("9") else "valid_ssn"
        children = {"filer_tins": [kind(q[w]["ssn"]) for w in ("taxpayer", "spouse") if w in q],
                    "dependents": [{"age_at_year_end": _age(d, year), "tin": kind(d["ssn"]),
                                    "qualifying_child": _is_child(d),
                                    "us_citizen_national_or_resident": d["us_citizen_or_resident"]}
                                   for d in dependents],
                    "ss_medicare_withheld": f"{income['ss_medicare_withheld']:.2f}"}
        if income["schedule_c"]:
            children["business_profit"] = income["schedule_c"]["line31"]
        elif income["grown"]:
            children["farm_profit"] = f"{income['grown']['profit']:.2f}"
        elif income["partner"]:
            children["business_profit"] = f"{income['k1_share']['work']['profit']:.2f}"
    withheld = payments["w2_withholding"] + payments["form1099_withholding"]
    status, flagged = q["filing_status"], _flags(q)
    social = _social_security(status, income)
    standard = individual_claimed.standard(q, Decimal(YEARS[year]["standard"][status]), income["wages"] + income["business"] + income["farm"]) + YEARS[year]["extra"][status] * sum(flagged.values())
    senior = None
    old = {who: flagged.get(f"{who} {YEARS[year]['aged']}") and not q[who]["ssn"].startswith("9")
           for who in ("taxpayer", "spouse") if who in q}
    if status == "mfs":                                  # the senior deduction needs a joint return
        old = {}
    if year == 2026:
        senior = individual_additional_2026.figure(q, income["wages"], _agi(status, income), old)
    elif any(old.values()):
        senior = schedule_1a(filing_status=status, line1=f"{_agi(status, income):.2f}", reviewed=True,
                             line36a_eligible=bool(old.get("taxpayer")), line36b_eligible=bool(old.get("spouse")))
    itemized = _itemized(q, _agi(status, income), standard)
    entered = {"1z": income["wages"], "2b": income["interest"], "3a": income["qualified_dividends"],
               "3b": income["dividends"], "4b": income["ira_taxable"], "5b": income["pensions_taxable"], "6b": social,
               "12e": itemized["17"] if itemized else standard, "13b": senior["44" if year == 2026 else "38"] if senior else 0, "25d": withheld,
               "26": payments["estimated_payments"], "30": 0}
    capital = _capital(q, income)
    education = individual_education.checked(q, year)
    high = individual_high_income.figure_2026(q, income, _agi(status, income)) if year == 2026 else None
    extra_medicare = Decimal(high["24"]) if high else Decimal(0)
    withheld += extra_medicare
    entered["25d"] = withheld
    spent = Decimal(individual_filing_savings.hsa_tax(q).get("17c", "0"))            # 20%; Schedule 2 line 13c for 2026
    amt = {"schedule1a_line43": senior["43"]} if year == 2026 and senior else {"schedule1a_line37": senior["37"]} if senior else {}
    rent_amt = income["rent"]["most_amt"] if income["rent"] else Decimal(0)               # the most it could be
    share_amt = income["k1_share"]["amt"] if income["k1_share"] else Decimal(0)
    if rent_amt or share_amt:
        amt["other_adjustments"] = {"2l": f"{rent_amt + share_amt:.2f}"}
    early_tax = income["early"]["tax"] if income["early"] else Decimal(0)
    bare_tax = income["bare"]["tax"] if income["bare"] else Decimal(0)
    tips_tax = income["told"]["tax"] if income["told"] else Decimal(0)
    given = dict(filing_status=q["filing_status"], itemized=bool(itemized), tax_year=year,
                                schedule_a_line7=f"{itemized['7']:.2f}" if itemized else None,
                                lines={line: f"{Decimal(v):.2f}" for line, v in entered.items()},
                                child_credits=children, eic=_eic(q, income), education=education,
                                capital={"schedule_d": capital} if capital else None,
                                schedule_c=income["schedule_c"], schedule_se=income["schedule_se"],
                                qbi=_qbi(q, income, year),
                                schedule1=_schedule1(income),
                                schedule2={line: value for line, value in (("5", f"{early_tax:.2f}"), ("16a", f"{tips_tax:.2f}"), ("16b", f"{bare_tax:.2f}"), ("11", high and high["18"]), ("13c", f"{spent:.2f}"),
                                                                           ("17b", high and high["12"])) if Decimal(value or "0")} or None,
                                amt=amt or None)
    schedule3 = {line: f"{v:.2f}" for line, v in individual_extra_payments.figure(q, income["medicare_wages"], year).items()} if year == 2026 else {}
    result = form1040_from_data(**given, schedule3=dict(schedule3) or None)
    # Each credit is limited by the tax less the credits before it, so each needs another pass.
    tax = Decimal(result["form1040"]["18"])
    foreign = individual_other_income.foreign_tax(q, income, tax)
    if foreign:
        schedule3["1"] = f"{foreign:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    care = individual_care_2026.figure(q, income["wages"], income["business"] + income["partner"], _agi(status, income), tax - foreign)
    if care and care["lines"]:
        schedule3["2"] = f"{care['lines']['line11']:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    saver = individual_filing_savings.saver(q, _agi(status, income), tax, sum(
        Decimal((result.get("schedule3") or {}).get(line) or "0") for line in ("1", "2", "3")), year)
    if saver:
        schedule3["4"] = f"{saver['credit']:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    energy = None
    if "energy_credit_from_2025" in q:
        energy = individual_home_energy.carried_2026(
            _money(q["energy_credit_from_2025"], "energy_credit_from_2025"),
            tax - sum(Decimal((result.get("schedule3") or {}).get(line) or "0") for line in ("1", "2", "3", "4")),
            Decimal(result["form1040"]["19"]), any(_is_ctc(d, year) for d in dependents))
        if energy["line3"]:
            schedule3["5a"] = f"{energy['line3']:.2f}"
            result = form1040_from_data(**given, schedule3=schedule3)
    lines = dict(result["form1040"])
    if income["k1_share"] and (result["trace"].get("qbi") or {}).get("minimum_2026", {}).get("needs_review"):
        raise _no("The minimum business deduction depends on how much of a Schedule K-1's qualified income is from the business its owner "
                  "takes part in and how much is rental.", "Prepare Form 8995 by hand.")
    se_tax = Decimal(income["schedule_se"]["lines"]["12"]) if income["schedule_se"] else Decimal(0)
    if Decimal(lines.get("17", "0")) and share_amt:
        raise _no("This return may owe the alternative minimum tax, with the depreciation adjustment on a Schedule K-1.",
                  "Prepare Form 6251 by hand.")
    if Decimal(lines.get("17", "0")) and rent_amt:
        raise _no("This return may owe the alternative minimum tax, counting all the rental depreciation and every loss carried over "
                  "as the adjustment.", "Prepare Form 6251 by hand with the true adjustment.")
    if Decimal(lines.get("17", "0")) or Decimal(lines.get("23", "0")) != se_tax + spent + early_tax + tips_tax + bare_tax + (Decimal(high["12"]) + Decimal(high["18"]) if high else 0):
        raise _no("This return owes additional taxes that need Schedule 2, which is not printed.")
    money = lambda v: f"{Decimal(v):.2f}"
    told, bare = income["told"], income["bare"]
    lines.update({"1a": money(income["wages"] - sum(one["income"] for one in (told, bare) if one)), **({"1g": money(bare["income"])} if bare else {}), **({"1c": money(told["income"])} if told else {}), "2a": money(income["tax_exempt"]), "4a": money(income["ira_distributions"]),
                  "5a": money(income["pensions"]), "6a": money(income["social_security"]),
                  "11b": lines["11a"], "25a": money(payments["w2_withholding"]),
                  "25b": money(payments["form1099_withholding"]), "25c": money(extra_medicare),
                  "35a": lines["34"], "36": "0.00"})
    lines.setdefault("7a", "0.00")
    if year == 2026:
        individual_other_income.direct_deposit(q, lines, year)        # refuses details that don't fit
        individual_other_income.pin_values(q)
    if year == 2026 and Decimal(lines.get("28", "0")):
        raise _no("The refundable child tax credit needs the 2026 Schedule 3-A, which the IRS has not posted.",
                  "Wait for the final Schedule 3-A.")
    if education:
        refundable, nonrefundable = (Decimal(lines.get(n) or "0") for n in ("29", "20"))
        if not refundable and not nonrefundable:
            raise _no("The education credit on this return is zero (income or tax leaves no room for it).",
                      "Remove education.")
        if year == 2026 and refundable:
            raise _no("The refundable American opportunity credit needs the 2026 Schedule 3-A, which the IRS has "
                      "not posted.", "Wait for the final Schedule 3-A.")
    schedule1 = {}
    if income["unemployment"]:
        schedule1.update({(1, "7"): f"{income['unemployment']:.2f}", (1, "10"): lines["8"]})
    if income["schedule_c"]:
        schedule1.update({(1, "3"): income["schedule_c"]["line31"], (1, "10"): lines["8"]})
    for line, value in (_schedule1(income) or {}).get("part2", {}).items():
        schedule1.update({(2, line): value, (2, "26"): lines["10"]})
    if se_tax:
        schedule1.update({(2, "15"): lines["10"], (2, "26"): lines["10"]})
    extra = {"schedule1": schedule1 or None, "se_tax": se_tax,
             "qbi": result["trace"].get("qbi"), "result": result,
             "eic": result["trace"].get("eic"), "care": care, "energy": energy, "rent": income["rent"], "basis": income["basis"], "untaxed": income["untaxed"], "early": income["early"], "saver": saver, "high": high, "schedule_a": itemized,
             "education": result["trace"]["form8863"] if education else None,
             "schedule_d": result["trace"]["schedule_d"] if capital else None, "income": income}
    return lines, result["trace"].get("schedule8812") if children else None, senior, extra


def _schedule_8812(q, s8812):
    """{(page, map key): text} for Schedule 8812."""
    lines, skipped = s8812["lines"], set(s8812["skipped_lines"])
    known = mapped_lines("1040s8", 2025)
    amount = lambda key: Decimal(str(lines.get(key) or "0"))
    if not amount("16a"):        # line 16a says stop: Part II stays blank
        skipped |= {key for key in lines if key.startswith(("16", "17", "18", "19", "2"))}
    out = {}
    for key, value in lines.items():
        for page in (1, 2):
            if f"p{page}:{key}" in known and key not in skipped and value not in ("0.00", None):
                out[(page, key)] = str(value)
    people = [q[w] for w in ("taxpayer", "spouse") if w in q]
    out[(1, "w1")] = " & ".join(f"{p['first']} {p['last']}" for p in people)
    out[(1, "w2")] = q["taxpayer"]["ssn"]
    out[(1, "cb2" if amount("8") > amount("11") else "cb1")] = "X"
    if amount("16a") and amount("16b"):
        out[(2, "w1")] = str(lines["4"])
        out[(2, "cb2" if amount("18a") > 2500 else "cb1")] = "X"
        out[(2, "cb4" if amount("16b") >= 5100 else "cb3")] = "X"
    return out


def _names(q):
    return " & ".join(f"{q[w]['first']} {q[w]['last']}" for w in ("taxpayer", "spouse") if w in q)


def _schedule_1a(q, senior):
    out = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"], (1, "1"): senior["1"], (1, "3"): senior["3"]}
    for key in ("31", "32", "33", "34", "35", "36a", "36b", "37", "38"):
        if Decimal(senior[key]):
            out[(2, key)] = senior[key]
    return out


def _schedule_b(q, interest, dividends):
    out = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"]}
    for n, (payer, amount) in enumerate(interest):
        out[(1, f"w{3 + 2 * n}")], out[(1, f"w{4 + 2 * n}")] = payer, f"{amount:.2f}"
    for n, (payer, amount) in enumerate(dividends):
        name = 31 if n == 0 else 31 + 2 * n
        out[(1, f"w{name}")] = payer
        out[(1, "w63" if name == 45 else f"w{name + 1}")] = f"{amount:.2f}"
    if interest:
        total = f"{sum(a for _, a in interest):.2f}"
        out[(1, "2")] = out[(1, "4")] = total
    if dividends:
        out[(1, "6")] = f"{sum(a for _, a in dividends):.2f}"
    accounts = individual_schedules.account_values(q) if "foreign_accounts" in q else {(1, "cb2"): "X"}
    out.update({**accounts, (1, "cb6"): "X"})      # no foreign trusts (confirmed)
    return out


def _schedule_eic(q, tested):
    """Schedule EIC for up to three qualifying children."""
    kids = [d for d in q["dependents"] if d["relationship"] in CHILD_RELATIONS]
    rows = [d for d, r in zip(kids, tested) if r["qualifies"] and r["valid_ssn"]][:3]
    out = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"]}
    for i, d in enumerate(rows):
        out[(1, f"w{3 + i}")] = f"{d['first'].strip()} {d['last'].strip()}"
        out[(1, f"w{6 + i}")] = d["ssn"]
        for n, digit in enumerate(d["birth_date"][:4]):
            out[(1, f"w{9 + 4 * i + n}")] = digit
        if _age(d) >= 19:                                # lines 4a and 4b are skipped under 19
            if d["full_time_student"]:
                out[(1, f"cb{1 + 2 * i}")] = "X"
            elif d["disabled"]:
                out[(1, f"cb{2 + 2 * i}")] = out[(1, f"cb{7 + 2 * i}")] = "X"
        out[(1, f"w{21 + i}")] = d["relationship"]
        out[(1, f"w{24 + i}")] = str(d["months_in_home"])
    return out


def digest(q):
    lines, s8812, senior, extra = _compute(q)
    content = {"input": q, "lines": lines, "schedule8812": s8812 and s8812["lines"],
               "schedule1a": senior and senior["38"]}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def approve(q, *, reviewer, date, digest):
    signed(reviewer, date)
    if digest != globals()["digest"](q):
        raise _no("The return has changed since it was reviewed.", "Review the current draft and approve its digest.")
    return {"form": "1040", "tax_year": _year(q), "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(approval, q):
    if type(approval) is not dict or approval.get("form") != "1040" or approval.get("tax_year") != _year(q):
        raise _no("This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    if approval.get("digest") != digest(q):
        raise _no("The return has changed since it was approved.", "Review it again and record a new approval.")


def _header_values(q):
    """{(page, map key): text} for the name, address, status, digital asset and occupation boxes."""
    out = {(2, BOXES_12D[who][i]): "X" for who in ("taxpayer", "spouse") if who in q
           for i, flag in enumerate(FLAGS) if q[who].get(flag)}
    out |= {(1, STATUS_BOX[q["filing_status"]]): "X", (1, "cb14" if q["digital_assets"] else "cb15"): "X",
           (1, "cb5"): "X"}   # main home in the U.S. for more than half of 2025
    for who, slots in PERSON_BOXES.items():
        for key, name in slots if who in q else ():
            value = str(q[who][name]).strip()
            out[(1, key)] = value.replace("-", "") if name == "ssn" else value
    for key, name in ADDRESS_BOXES:
        if str(q["address"].get(name, "")).strip():
            out[(1, key)] = str(q["address"][name]).strip()
    for who, key in (("taxpayer", "w8"), ("spouse", "w10")):
        if str(q.get(who, {}).get("occupation", "")).strip():
            out[(2, key)] = q[who]["occupation"].strip()
    for i, d in enumerate(q.get("dependents") or []):
        out[(1, f"w{31 + i}")], out[(1, f"w{35 + i}")] = d["first"].strip(), d["last"].strip()
        out[(1, f"w{39 + i}")] = d["ssn"].replace("-", "")
        out[(1, f"w{43 + i}")] = d["relationship"]
        if d["lived_with_you_over_half_year"]:
            out[(1, f"cb{16 + i}")] = "X"
            if d["lived_in_us"]:
                out[(1, f"cb{21 + i}")] = "X"
        if d["full_time_student"]:
            out[(1, f"cb{25 + 2 * i}")] = "X"
        if d["disabled"]:
            out[(1, f"cb{26 + 2 * i}")] = "X"
        if _is_ctc(d):
            out[(1, f"cb{33 + 2 * i}")] = "X"
        elif d["us_citizen_or_resident"]:
            out[(1, f"cb{34 + 2 * i}")] = "X"
    if q["filing_status"] == "mfs":
        out[(1, "w28")] = q["mfs"]["spouse_name"].strip()
        out[(1, PERSON_BOXES["spouse"][2][0])] = q["mfs"]["spouse_ssn"].replace("-", "")
        if q["mfs"]["spouse_itemizes"]:
            out[(2, "cb3")] = "X"
    out.update({(1, key): "X" for key, on in zip(("cb41", "cb51"), apart(q)) if on})
    return out


def build_pdf(q, template_dir, *, approval=None):
    """Form 1040 (and Schedule 8812 with dependents): stamped unless ``approval`` matches this exact return."""
    lines, s8812, senior, extra = _compute(q)
    if approval is not None:
        check(approval, q)
    interest = _payers(q, "interest", Decimal(lines["2b"]))
    dividends = _payers(q, "dividends", Decimal(lines["3b"]))
    if _year(q) == 2026:
        kids = [(d, _is_ctc(d, 2026)) for d in q.get("dependents") or []]
        schedule_b = _schedule_b(q, interest, dividends) if interest or dividends or "foreign_accounts" in q else None
        sales = {}
        if extra["schedule_d"]:
            sales = {k: v for k, v in _schedule_d(q, extra["income"], extra["schedule_d"]).items()
                     if k in [box for row in SALES for box in row[2:4]]}
        study = individual_education.pages(q, extra["education"], _names(q)) if extra["education"] else None
        pdf = individual_2026.build(q, lines, extra["result"], kids, schedule_b, sales, senior, income=extra["income"],
                                    names=_names(q), template_dir=template_dir, education=study, care=extra["care"],
                                    saver=extra["saver"], high=extra["high"], rent=extra["rent"], basis=extra["basis"], early=extra["early"], untaxed=extra["untaxed"], energy=extra["energy"])
        return pdf if approval is not None else _stamped(pdf)
    values = _convert("1040", lines, 2025)
    values.update(_header_values(q))
    forms = {"1040": values}
    if s8812 and (Decimal(lines["19"]) or Decimal(lines["28"])):
        forms["1040s8"] = _schedule_8812(q, s8812)
    if senior:
        forms["1040s1a"] = _schedule_1a(q, senior)
    if interest or dividends:
        forms["1040sb"] = _schedule_b(q, interest, dividends)
    if extra["schedule1"]:
        forms["1040s1"] = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"],
                           **extra["schedule1"]}
    if extra["schedule_a"]:
        forms["1040sa"] = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"],
                           **{(1, k): f"{v:.2f}" for k, v in extra["schedule_a"].items()
                              if v and f"p1:{k}" in mapped_lines("1040sa", 2025)}}
    if extra["income"]["schedule_c"]:
        forms.update(individual_business.printed(q, extra["income"]["schedule_c"], extra["income"]["schedule_se"],
                                                 extra["qbi"], _names(q)))
    if extra["schedule_d"]:
        forms["1040sd"] = _schedule_d(q, extra["income"], extra["schedule_d"])
    if Decimal(lines["27a"]) and q.get("dependents"):
        rows = extra["eic"]["schedule_eic"]["children"]
        if any(r["qualifies"] for r in rows):
            forms["1040sei"] = _schedule_eic(q, rows)
    if extra["education"]:
        forms["8863"] = individual_education.pages(q, extra["education"], _names(q))
        if Decimal(lines["20"]):
            forms["1040s3"] = {(1, "w1"): _names(q), (1, "w2"): q["taxpayer"]["ssn"],
                               (1, "3"): lines["20"], (1, "8"): lines["20"]}
    pdf, manifest = build_return_set("1040", forms, template_dir, required=sorted(set(forms) - {"1040"}))
    pdf = _without_blank_firsts(pdf, manifest)
    return pdf if approval is not None else _stamped(pdf)


def _without_blank_firsts(pdf, manifest):
    """Further students take only page 2 of Form 8863; drop the unused page 1 of those copies."""
    extra = {f["first_page"] - 1 for f in manifest["forms"] if f["form"] == "8863" and f["instance"] > 1}
    if not extra:
        return pdf
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(pdf)))
    for index in sorted(extra, reverse=True):
        del writer.pages[index]
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _stamped(pdf):
    writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
    for page in writer.pages:
        page.merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
