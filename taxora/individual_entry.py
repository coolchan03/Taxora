"""The fill-in form for a simple 2025 or 2026 Form 1040, shared by the desktop and web screens.

build() turns what was typed into the return file taxora.individual_simple takes; that module does all the
checking, so nothing is validated twice here.
"""
from taxora import individual_exchange as exchange, individual_farm as farm, individual_farm_rental as cropshare, individual_installment as installment, individual_uncollected as unpaid, individual_unreported_tips as untold
from taxora.form8863 import AOC_QUESTIONS
from taxora.individual_additional_2026 import EMPLOYERS, ENTRIES, OVERTIME_FACTS, TIP_FACTS
from taxora.individual_business import HEALTH_FACTS, SEP_FACTS, STOCK_FACTS, VEHICLE_ANSWERS
from taxora.individual_care_2026 import FACTS as CARE_FACTS
from taxora.individual_claimed import ENTRY as CLAIMED, FACT as NO_FORM_8615
from taxora.individual_early import EXCEPTIONS, FACTS as EARLY_FACTS
from taxora.individual_extra_payments import FACT as NO_RAILROAD_TAX
from taxora.individual_filing_1a import CAR_FACTS
from taxora.individual_filing_credits import BENEFIT_FACTS, BENEFITS, NO_BENEFITS, named_for
from taxora.individual_filing_savings import FREE, HSA_AMOUNTS, HSA_FACTS_2026, ONE_HSA, SAVER_FACTS_2026, SHARE
from taxora.individual_head import ANSWERS as RELEASED_ANSWERS, facts as released_facts
from taxora.individual_high_income import FACTS as HIGH_INCOME_FACTS
from taxora.individual_home import DIRECT, FACTS_2026 as HOME_FACTS, INDIRECT, SIMPLE_FACTS
from taxora.individual_ira_2026 import AGE_50, FACTS as IRA_FACTS
from taxora.individual_ira_basis import AMOUNTS_2026, FACTS as BASIS_FACTS
from taxora.individual_k1 import ACQUIRED, BASIS, FACTS as SHARE_FACTS, KINDS as SHARE_KINDS
from taxora.individual_other_income import FACTS as OTHER_FACTS, FOREIGN_TAX_FACTS, TAX_EXEMPT_FACTS
from taxora.individual_rental_2026 import FACTS as RENTAL_FACTS
from taxora.individual_rollovers import ENTRIES as UNTAXED, FACTS as UNTAXED_FACTS
from taxora.individual_schedules import ACCOUNT_FACTS
from taxora.individual_simple import CONFIRM_NOT, DEPENDENT, INCOME, INCOME_2026, OWN_CHILD, RELATIONS
from taxora.individual_simple_business import FIRST_ONLY
from taxora.individual_status import SURVIVOR_FACTS_2026

# kind: "text", "bool" (a check box), or a tuple of choices.
_BUSINESS_EXPENSES = (("8", "Advertising"), ("10", "Commissions and fees"), ("11", "Contract labor"),
                      ("15", "Insurance"), ("17", "Legal and professional services"), ("18", "Office expense"),
                      ("20b", "Rent of business property"), ("21", "Repairs and maintenance"), ("22", "Supplies"),
                      ("23", "Taxes and licenses"), ("24a", "Travel"), ("24b", "Deductible meals"), ("25", "Utilities"),
                      ("26", "Wages paid"))
NONE_APPLY = ("Apart from what I entered in this form, none of these apply: foreign accounts or trusts; any "
              "other income, adjustment or credit; tips, overtime or car loan deduction; marketplace insurance; household employee; "
              "tax-exempt interest; dependent care benefits or an HSA; deceased filer; identity protection PIN; nonresident or "
              "dual-status alien; main home outside the U.S.")

_PERSON = [("first", "First name and middle initial", "text"), ("last", "Last name", "text"),
           ("ssn", "Social security number", "text"), ("occupation", "Occupation", "text"),
           ("born_before_1961", "Born 65 or more years ago (before January 2, 1961; 1962 for 2026)", "bool"), ("blind", "Blind", "bool")]
_INCOME = {"wages": "Wages (W-2 box 1)", "medicare_wages": "Medicare wages (W-2 box 5)", "interest": "Taxable interest",
           "dividends": "Ordinary dividends", "qualified_dividends": "Qualified dividends",
           "ss_medicare_withheld": "Social security and Medicare tax withheld (W-2 boxes 4 and 6)",
           "pensions": "Pensions and annuities (1099-R box 1)", "pensions_taxable": "Taxable pensions (box 2a)",
           "ira_distributions": "IRA distributions (1099-R box 1)", "ira_taxable": "Taxable IRA amount (box 2a)",
           "social_security": "Social Security benefits (SSA-1099 box 5)",
           "unemployment": "Unemployment compensation (1099-G box 1)",
           "short_term_proceeds": "Short-term stock sales: proceeds (1099-B, basis reported, no adjustments)",
           "short_term_cost": "Short-term stock sales: cost basis",
           "long_term_proceeds": "Long-term stock sales: proceeds",
           "long_term_cost": "Long-term stock sales: cost basis",
           "capital_gain_distributions": "Capital gain distributions (1099-DIV box 2a)",
           "section_199a_dividends": "2026 only: section 199A dividends (1099-DIV box 5)",
           "reit_ptp_loss_from_2025": "2026 only, with those dividends: loss from line 17 of the 2025 Form 8995, 0 if none",
           "k1_short_term_gains": "2026 only: short-term capital gains on Schedules K-1",
           "k1_long_term_gains": "2026 only: long-term capital gains on Schedules K-1, with no collectibles or section 1250 gain",
           "short_term_loss_carryover": "2026 only: short-term capital loss carried over from 2025, as a positive amount",
           "long_term_loss_carryover": "2026 only: long-term capital loss carried over from 2025, as a positive amount"}
_DEPENDENT = {"first": "First name", "last": "Last name", "ssn": "Social security number",
              "relationship": "Relationship", "birth_date": "Birth date (YYYY-MM-DD)",
              "lived_with_you_over_half_year": "Lived with you more than half of the year", "lived_in_us": "In the U.S.",
              "full_time_student": "Full-time student", "disabled": "Permanently and totally disabled",
              "us_citizen_or_resident": "U.S. citizen, national or resident",
              "meets_dependent_tests": "I checked that this person meets the dependency tests"}
_BOOLS = ("lived_with_you_over_half_year", "lived_in_us", "full_time_student", "disabled", "us_citizen_or_resident",
          "meets_dependent_tests")
DEPENDENT_ROWS, PAYER_ROWS = 8, 5                  # a 2026 return file can list ten dependents
OTHER_ROWS = 5                                     # a 2026 return file can list nine
STUDENT_ROWS = 3                                   # a return file can list four
_AOC = ("Credit claimed for this student in 4 earlier years", "At least half-time in a degree program",
        "Finished the first 4 years of college before this year", "Felony drug conviction")


def _person(who, title):
    return (title, [(f"{who}.{name}", label, kind) for name, label, kind in _PERSON])


def _hsa(entry):
    return [(f"{entry}.age_55", "The owner was 55 or older at the end of the year", "bool"),
            (f"{entry}.contributions", "Contributions we made ourselves for the year, 0 if none", "text"),
            (f"{entry}.employer", "Contributions through an employer (W-2 box 12, code W), 0 if none", "text"),
            (f"{entry}.distributions", "Money taken out in the year (Form 1099-SA box 1), 0 if none", "text"),
            (f"{entry}.medical_expenses", "Medical costs paid with that money, 0 if none", "text"),
            (f"{entry}.free_of_the_20_percent_tax", "If some was spent on other things: the part taken out after age 65, disability or death", "text")]


_HOME_COSTS = (("16", "mortgage interest"), ("17", "real estate taxes"), ("18", "insurance"), ("19", "rent"),
               ("20", "repairs and maintenance"), ("21", "utilities"), ("22", "other expenses"))
_HOME = [(f"business.home_expenses.{key}", label, kind) for key, label, kind in (
    ("home_square_feet", "2026 only, home office by actual costs (Form 8829) instead: square feet of the whole home", "text"),
    ("office_square_feet", "Actual costs: square feet used for business", "text"),
    ("first_used", "Actual costs: date the home was first used for this business, YYYY-MM-DD", "text"),
    ("gross_income_from_home", "Actual costs: gross income from work done in the home", "text"),
    *((f"indirect.{line}", f"Whole home: {label}", "text") for line, label in _HOME_COSTS),
    *((f"direct.{line}", f"Only for the office: {label}", "text") for line, label in _HOME_COSTS if line in DIRECT),
    ("carryover_operating", "Operating costs carried from the 2025 Form 8829, line 43, 0 if none", "text"),
    ("carryover_depreciation", "Depreciation carried from the 2025 Form 8829, line 44, 0 if none", "text"),
    ("owns_home", "I own the home", "bool"),
    ("home_basis", "Cost of the home, or its value when first used for business if that was less, with the land; 0 if rented", "text"),
    ("land_value", "Part of that cost that is land, 0 if rented", "text"),
    ("facts_true", "Actual costs: all of these are true: the space is used only and regularly for business; it is my main place of business or "
     "where I meet clients; no other home or business uses it; it is not for daycare or rental; no business property was sold; it was used "
     "through the end of 2026; there was no casualty loss or home improvement; any mortgage was only to buy, build or improve the home", "bool"))]
_BASIS = (("nondeductible", "traditional IRA contributions for 2026 that aren't deducted"),
          ("paid_in_2027", "the part of those paid from January 1 through April 15, 2027"),
          ("earlier_basis", "IRA basis from earlier years (line 14 of the last Form 8606)"),
          ("year_end_value", "value of all traditional IRAs on December 31, 2026"),
          ("distributions", "traditional IRA withdrawals in 2026, without conversions"), ("converted", "converted to a Roth IRA in 2026"),
          ("roth_distributions", "Roth IRA withdrawals that weren't qualified"),
          ("roth_contributions", "Roth contributions not yet withdrawn before 2026"))
_RENTAL = (("street", "street address", "text"), ("apt", "apartment number", "text"), ("city", "city or town", "text"),
           ("state", "state, two letters", "text"), ("zip", "ZIP code", "text"),
           ("type", "kind: 1 single family, 2 multi-family, 4 commercial", ("1", "2", "4")),
           ("fair_rental_days", "days rented in 2026", "text"), ("rents", "rent received", "text"),
           *((line, f"line {line}, {label}", "text") for line, label in (
               ("5", "advertising"), ("6", "travel, with no car expenses"), ("7", "cleaning and maintenance"), ("8", "commissions"),
               ("9", "insurance"), ("10", "legal and other professional fees"), ("11", "management fees"),
               ("12", "mortgage interest paid to banks"), ("13b", "other interest"), ("14", "repairs"), ("15", "supplies"),
               ("16", "taxes"), ("17", "utilities"), ("18", "depreciation, from the depreciation schedule"), ("19", "other expenses"))),
           ("prior_unallowed_loss", "loss carried over from the 2025 Form 8582", "text"))
_SHARE = (("kind", "kind of business or trust", tuple(SHARE_KINDS)), ("owner", "whose it is", ("taxpayer", "spouse")),
          ("name", "its name", "text"), ("ein", "its EIN, such as 12-3456789", "text"),
          ("business_income", "ordinary business income (box 1; trust box 6), 0 if none", "text"),
          ("rental_income", "rental real estate income (box 2; trust box 7), 0 if none", "text"),
          ("other_rental_income", "other rental income (box 3; trust box 8), 0 if none", "text"),
          ("takes_part", "the owner works in the business (material participation)", "bool"),
          ("qualified_business_income", "qualified business income, from the Section 199A statement, 0 if none", "text"),
          ("amt_adjustment", "depreciation adjustment for the minimum tax (box 17 or 15, code A), 0 if none", "text"),
          ("guaranteed_payments", "partnership: guaranteed payments (box 4c), 0 if none", "text"),
          ("self_employment_earnings", "partnership: self-employment earnings (box 14, code A), 0 if none", "text"),
          ("distributions", "S corporation: distributions (box 16, code D), 0 if none", "text"),
          ("beginning_basis", "only with a distribution: stock basis on January 1, 2026", "text"),
          ("contributions", "only with a distribution: money or property put in during 2026, 0 if none", "text"),
          ("interest", "only with a distribution: interest income (box 4), 0 if none", "text"),
          ("dividends", "only with a distribution: ordinary dividends (box 5a), 0 if none", "text"),
          ("capital_gains", "only with a distribution: capital gains (boxes 7 and 8a), 0 if none", "text"),
          ("nondeductible_expenses", "only with a distribution: nondeductible expenses (box 16, code C), 0 if none", "text"),
          ("stock_acquired", "only with a distribution: how the stock was acquired", tuple(ACQUIRED)))
_SHARE_ONLY = {"guaranteed_payments": "partnership", "self_employment_earnings": "partnership", "distributions": "s_corporation"}


_RELEASED = (("first", "First name", "text"), ("last", "Last name", "text"), ("ssn", "Social security number", "text"),
             ("relationship", "Relationship", OWN_CHILD), ("birth_date", "Birth date (YYYY-MM-DD)", "text"),
             ("months_lived_with_you", "Months lived with you in 2026, 7 to 12 (12 for a child born in 2026)", "text"),
             ("student", "Full-time student", "bool"), ("disabled", "Permanently and totally disabled", "bool"),
             ("ssn_valid_for_work", "The social security number is valid for work", "bool"),
             ("facts_true", "All of these are true: I signed Form 8332 so the other parent can claim this child for 2026; the child is not married "
              "and lived with me in the United States for more than half of 2026", "bool"))

SECTIONS = (
    [("Tax year", [("tax_year", "Tax year", ("2025", "2026")),
                   ("taxpayer_citizen", "2026 only: I am a U.S. citizen or authorized to work in the U.S.", ("no", "yes")),
                   ("spouse_citizen", "2026 only: my spouse is a citizen or authorized to work", ("no", "yes")),
                   ("decline_eic", "2026 only: I give up the earned income credit", "bool")]),
     ("Filing status", [("filing_status", "Filing status (qss: qualifying surviving spouse, 2026 only)", ("single", "mfj", "mfs", "hoh", "qss")),
                        ("paid_over_half_cost_of_home", "Head of household: I paid over half the cost of the home", "bool"),
                        ("lived_apart_last_six_months", "Separate or head of household: married, and I lived apart from my spouse "
                         "for the last 6 months of the year", "bool")]),
     ("Qualifying surviving spouse (2026 only)",
      [("surviving_spouse.facts_true", "All of these are true: my spouse died in 2024 or 2025; I had not remarried by December 31, 2026; we could "
        "have filed a joint return for the year of death; my child or stepchild, not a foster child, lived with me all year and is listed as a "
        "dependent; I paid over half the cost of keeping up the home", "bool")]),
     ("Claimed by someone else (single filers, 2026 only)",
      [("claimed.yes", "Someone else, such as a parent, can claim me as a dependent", "bool"),
       ("claimed.form_8615_not_needed", "If so, and more than $2,700 of my income is not from work: Form 8615 does not apply to me, because of my age "
        "or because my work paid over half of my support", "bool")]),
     _person("taxpayer", "You"), _person("spouse", "Spouse (joint returns)"),
     ("Married filing separately", [("mfs.spouse_name", "Spouse's full name", "text"),
                                    ("mfs.spouse_ssn", "Spouse's social security number", "text"),
                                    ("mfs.spouse_itemizes", "My spouse itemizes deductions", "bool"),
                                    ("mfs.lived_apart_all_year", "We lived apart all year", "bool")]),
     ("Address", [("address.street", "Street", "text"), ("address.apt", "Apartment", "text"),
                  ("address.city", "City", "text"), ("address.state", "State", "text"), ("address.zip", "ZIP", "text")]),
     ("Income", [(f"income.{name}", _INCOME[name], "text") for name in (*INCOME, *INCOME_2026)]),
     ("Payments", [("payments.w2_withholding", "Federal tax withheld on W-2s", "text"),
                   ("payments.form1099_withholding", "Federal tax withheld on 1099s and SSA-1099", "text"),
                   ("payments.estimated_payments", "Estimated tax payments for the year", "text")])]
    + [(f"Dependent {n + 1}", [(f"dependents.{n}.{name}", _DEPENDENT[name],
                                "bool" if name in _BOOLS else RELATIONS if name == "relationship" else "text")
                               for name in DEPENDENT]
                               + [(f"dependents.{n}.months_in_home", "Months lived with you in the U.S. (for the "
                                   "earned income credit)", "text"),
                                  (f"dependents.{n}.form_8332", "2026 only: my own child, who lived with the other parent, and I have that "
                                   "parent's signed Form 8332", "bool")]) for n in range(DEPENDENT_ROWS)]
    + [(f"Child {n + 1} the other parent claims (2026 only)",
        [(f"released_children.{n}.{name}", label, kind) for name, label, kind in _RELEASED]) for n in range(3)]
    + [("Earned income credit",
        [("claim_eic", "Figure the earned income credit", "bool"),
         ("earned_income_credit.taxpayer_birth_date", "Your birth date (YYYY-MM-DD)", "text"),
         ("earned_income_credit.spouse_birth_date", "Spouse birth date (YYYY-MM-DD)", "text"),
         ("could_be_child_of_another", "Someone else could claim me as their qualifying child", "bool"),
         ("no_prior_disallowance", "The IRS has never reduced or denied this credit for me", "bool")])]
    + [("Child and dependent care credit (2026 only)",
        [field for n in range(3) for field in (
            (f"child_care.providers.{n}.name", f"Care provider {n + 1}: name", "text"),
            (f"child_care.providers.{n}.street", f"Care provider {n + 1}: street", "text"),
            (f"child_care.providers.{n}.apt", f"Care provider {n + 1}: apartment, if any", "text"),
            (f"child_care.providers.{n}.city", f"Care provider {n + 1}: city", "text"),
            (f"child_care.providers.{n}.state", f"Care provider {n + 1}: state", "text"),
            (f"child_care.providers.{n}.zip", f"Care provider {n + 1}: ZIP", "text"),
            (f"child_care.providers.{n}.tin", f"Care provider {n + 1}: SSN or EIN", "text"),
            (f"child_care.providers.{n}.amount", f"Care provider {n + 1}: amount paid", "text"))]
        + [field for n in range(3) for field in (
            (f"child_care.children.{n}.dependent", f"Child {n + 1}: number of the dependent above, such as 1", "text"),
            (f"child_care.children.{n}.expenses", f"Child {n + 1}: care costs paid in the year", "text"))]
        + [("child_care.earned_income.taxpayer", "Joint return: your earned income", "text"),
           ("child_care.earned_income.spouse", "Joint return: your spouse's earned income", "text"),
           ("child_care.facts_true", "All of these are true: the care let us work; it was before age 13 or for a disabled dependent; no "
            "provider was my spouse, the child's parent, my dependent or my child under 19; any care benefits from an employer are entered below; no "
            "2025 costs paid in 2026; no provider was my household employee", "bool"),
           ("child_care.benefits.w2_box_10", "Only with employer benefits: dependent care benefits in W-2 box 10", "text"),
           ("child_care.benefits.forfeited_or_carried_to_2027", "Employer benefits: amount forfeited or carried to 2027, 0 if none", "text"),
           ("child_care.benefits.plan_maximum", "Employer benefits: the most the plan allows, usually 7,500", "text"),
           ("child_care.benefits.expenses_incurred", "Employer benefits: all care costs for the year. Above, leave out of each child's costs what the "
            "benefits paid", "text"),
           ("child_care.benefits.facts_true", "Employer benefits: all of these are true: box 10 leaves out amounts already in box 1 wages; no 2025 "
            "benefits were used in 2026; none came from our own business; the employer did not provide the care itself", "bool")])]
    + [(f"{title} (2026 only)",
        [(f"{name}.employers.{n}.{key}", f"Employer {n + 1}: {label}", "text") for n in range(EMPLOYERS)
         for key, label in (("name", "name"), ("ein", "employer ID number (W-2 box b)"), ("amount", f"W-2 box 12 amount with code {code}"))]
        + [(f"{name}.facts_true", "All of these are true: " + facts, "bool")]) for title, name, code, facts in (
            ("Tips deduction", "tips", "TP", "each person who got tips has a social security number valid for work; the job is on the IRS "
             "list of tipped occupations; customers gave the tips freely, in cash or by card; no tips went unreported to the employer"),
            ("Overtime deduction", "overtime", "TT", "each person who got overtime pay has a social security number valid for work; the "
             "amounts are only the extra half that federal overtime law requires"))]
    + [("Car loan interest deduction (2026 only)",
        [field for n in range(2) for field in (
            (f"car_loans.vehicles.{n}.vin", f"Vehicle {n + 1}: 17-character identification number (VIN)", "text"),
            (f"car_loans.vehicles.{n}.interest", f"Vehicle {n + 1}: loan interest paid in the year", "text"))]
        + [("car_loans.facts_true", "All of these are true: the loan started after 2024 and is a first lien on the vehicle; I bought it new "
            "for personal use, not leased; final assembly was in the United States; it is a car, van, SUV, pickup or motorcycle under "
            "14,000 pounds; the lender is not related to me; the interest is not deducted anywhere else", "bool")])]
    + [("Health savings account (2026 only)",
        [("has_hsa", "I, or my spouse on a joint return, had a health savings account (HSA)", "bool"),
         ("hsa.owner", "Whose HSA", ("taxpayer", "spouse")), ("hsa.coverage", "Health plan coverage", ("self", "family")),
         ("hsa.self_only_months", "Only if coverage changed in the year: months with self-only coverage", "text"),
         ("hsa.family_months", "Only if coverage changed in the year: months with family coverage", "text"),
         ("hsa.december", "Only if coverage changed in the year: coverage on December 1 (self, family or none)", "text"), *_hsa("hsa"),
         ("hsa.facts_true", "All of these are true: the plan was a high-deductible health plan; no Medicare or other coverage that rules out "
          "an HSA; contributions were made by April 15, 2027; no Archer MSA, IRA transfer, rollover or extra contribution taken back out; no "
          "HSA amount from an earlier year became taxable because coverage ended", "bool")]),
       ("The other spouse's health savings account (2026 only)",
        [("has_second_hsa", "Each of us had our own HSA, with the same coverage all year", "bool"), *_hsa("second_hsa"),
         ("second_hsa.family_limit_share", "Family coverage: the other spouse's share of the $8,750 limit (half is 4,375)", "text")])]
    + [("High pay (2026 only)",
        [("high_income.medicare_tax_withheld", "Only if W-2 box 5, or box 5 and self-employment earnings together, pass $200,000 ($250,000 together on a joint return, $125,000 on a separate one): Medicare tax withheld, "
          "box 6 of every W-2", "text"),
         ("high_income.facts_true", "No railroad retirement pay, unreported tips or uncollected social security tax on wages", "bool")])]
    + [("Retirement savings credit (2026 only)",
        [(f"savers_credit.{who}.{name}", f"{whose} {label}", "text") for who, whose in (("taxpayer", "You:"), ("spouse", "Spouse:"))
         for name, label in (("ira", "IRA and ABLE contributions for 2026, 0 if none"), ("deferrals", "401(k) and similar deferrals, 0 if none"))]
        + [("savers_credit.distributions", "Withdrawals from these plans after 2023 (both spouses together), 0 if none", "text"),
           ("savers_credit.facts_true", "All of these are true: no one contributing was a student or born after January 1, 2009; rollovers and "
            "employer contributions are left out; every withdrawal from 2024 to the filing date is in; any came in years we filed "
            "together", "bool")])]
    + [(f"Education credit: student {n + 1}",
        [(f"students.{n}.ssn", "Student's social security number (you, spouse or a dependent)", "text"),
         (f"students.{n}.credit", "Credit (aoc: American opportunity, llc: lifetime learning)", ("aoc", "llc")),
         (f"students.{n}.expenses", "Qualified expenses after tax-free aid", "text"),
         (f"students.{n}.institution.name", "School name", "text"),
         (f"students.{n}.institution.address", "School address", "text"),
         (f"students.{n}.institution.ein", "School employer ID number (Form 1098-T)", "text"),
         (f"students.{n}.institution.received_1098t", "Received Form 1098-T for this year", "bool"),
         (f"students.{n}.institution.prior_1098t_box7", "Last year's 1098-T had box 7 checked", "bool"),
         (f"students.{n}.institution.no_1098t_exception", "No 1098-T, but an instructions exception applies", "bool")]
        + [(f"students.{n}.{question}", label, "bool") for question, label in zip(AOC_QUESTIONS, _AOC)]
        + ([("no_refundable_aoc", "I am under 24 and cannot take the refundable part (Form 8863 line 7)", "bool")]
           if n == 0 else [])) for n in range(STUDENT_ROWS)]
    + [("Self-employment (Schedule C)",
        [("has_business", "I had a business (cash method)", "bool"),
         ("business.who", "Whose business (taxpayer or spouse; blank means you)", "text"),
         ("business.description", "Principal business or profession", "text"),
         ("business.code", "Six-digit business code", "text"), ("business.name", "Business name, if any", "text"),
         ("business.ein", "Employer ID number, if any", "text"),
         ("business.gross_receipts", "Gross receipts or sales", "text"),
         ("business.returns", "Returns and allowances", "text")]
        + [(f"business.expenses.{line}", label, "text") for line, label in _BUSINESS_EXPENSES]
        + [("business.expenses.9", "2026 only: car and truck expenses", "text"),
           ("business.home_office.home_square_feet", "2026 only, home office at $5 a square foot: square feet of the whole home", "text"),
           ("business.home_office.office_square_feet", "Home office: square feet used for business", "text"),
           ("business.home_office.months_used", "Home office: months used in the year, 1 to 12", "text"),
           ("business.home_office.gross_income_from_home", "Home office: gross income from work done in the home", "text"),
           ("business.home_office.facts_true", "Home office: all of these are true: the space is used only and regularly for business; it is my main "
            "place of business or where I meet clients; no other home or business uses it; it is not for daycare or rental; no business "
            "property was sold; the same area was used every month", "bool"),
           *_HOME,
           ("business.sep.contribution", "2026 only: my own SEP contribution", "text"),
           ("business.sep.facts_true", "SEP: the plan allows 25% of pay; it has no employees, and I have no other plan; it was or will be "
            "paid by the due date", "bool"),
           ("business.health_insurance.premiums", "2026 only: health insurance premiums for me and my family", "text"),
           ("business.health_insurance.facts_true", "Health insurance: the plan is set up under this business; in none of these months could I "
            "join a plan an employer helps pay for; none is Marketplace coverage or long-term care; none is also itemized", "bool"),
           ("business.vehicle.placed_in_service", "Vehicle: first used for business on (YYYY-MM-DD)", "text"),
           ("business.vehicle.business_miles", "Vehicle: business miles in the year", "text"),
           ("business.vehicle.commuting_miles", "Vehicle: commuting miles, 0 if none", "text"),
           ("business.vehicle.other_miles", "Vehicle: other miles, 0 if none", "text"),
           ("business.vehicle.available_off_duty", "Vehicle: available for personal use off duty", "bool"),
           ("business.vehicle.another_vehicle", "Vehicle: another one is available for personal use", "bool"),
           ("business.vehicle.evidence_is_written", "Vehicle: my mileage records are written", "bool"),
           ("business.inventory.method", "2026 only: goods for sale, how closing inventory is valued (lower: lower of cost or market)",
            ("cost", "lower")),
           ("business.inventory.beginning", "Inventory at the start of the year", "text"),
           ("business.inventory.purchases", "Goods bought, less any taken for personal use", "text"),
           ("business.inventory.labor", "Labor to make the goods, 0 if none", "text"),
           ("business.inventory.materials", "Materials and supplies for the goods, 0 if none", "text"),
           ("business.inventory.other_costs", "Other costs of the goods, 0 if none", "text"),
           ("business.inventory.ending", "Inventory at the end of the year", "text"),
           ("business.inventory.facts_true", "The opening inventory is last year's closing inventory, and it is counted and valued "
            "the same way as before", "bool")]
        + [field for n in range(OTHER_ROWS) for field in (
            (f"business.other_expenses.{n}.name", f"2026 only: other expense {n + 1}, what it was", "text"),
            (f"business.other_expenses.{n}.amount", f"Other expense {n + 1}, amount", "text"))]
        + [("business.social_security_wages", "2026 only: the owner's own W-2 boxes 3 and 7, 0 if none. Needed on a joint return with wages", "text"),
           ("business.qbi_loss_from_2025", "2026 only: business loss carried from 2025 (Form 8995, line 16), 0 if none", "text"),
           ("business.loss_all_at_risk", "2026 only: the business has a loss, and all I put into it is at risk", "bool"),
           ("business.materially_participated", "I materially participated", "bool"),
           ("business.no_1099_payments", "I made no payments that require Form 1099", "bool"),
           ("business.will_file_1099s", "2026 only: I made such payments, and filed or will file the Forms 1099", "bool")])]
    + [("Adjustments to income",
        [("adjustments.educator_expenses", "Your classroom expenses (K-12 educators)", "text"),
         ("adjustments.spouse_educator_expenses", "Spouse classroom expenses", "text"),
         ("adjustments.student_loan_interest", "Student loan interest paid (1098-E)", "text"),
         ("adjustments.early_withdrawal_penalty", "2026 only: penalty on early withdrawal of savings (1099-INT box 2)", "text")])]
    + [("Other income (2026 only)",
        [("other_income." + name, label, "text") for name, label in (
            ("taxable_state_refund", "Taxable part of a state income tax refund"), ("gambling_winnings", "Gambling winnings"),
            ("alaska_dividends", "Alaska Permanent Fund dividends"), ("jury_duty_pay", "Jury duty pay"), ("prizes", "Prizes and awards"))]
        + [("other_income.facts_true", "All of these are true: I figured the taxable state refund with the IRS worksheet; I repaid no "
            "unemployment; I kept any jury pay", "bool"),
           ("tax_exempt.interest", "Tax-exempt interest (1099-INT box 8)", "text"),
           ("tax_exempt.facts_true", "None of the tax-exempt interest is from private activity bonds", "bool")]),
       ("IRA contributions (2026 only)",
        [field for who, name in (("taxpayer", "Your"), ("spouse", "Your spouse's")) for field in (
            (f"ira_deduction.{who}.contribution", f"{name} traditional IRA contribution for 2026 that can be deducted, blank if none", "text"),
            (f"ira_deduction.{who}.covered_by_plan_at_work", f"{name} job had a retirement plan (W-2 box 13)", "bool"),
            (f"ira_deduction.{who}.age_50_by_end_of_2026", f"{'You were' if who == 'taxpayer' else 'Your spouse was'} 50 or older at the end of 2026", "bool"))]
        + [("ira_deduction.facts_true", "Both are true: the money went into a traditional IRA by April 15, 2027; nobody put money in a Roth "
            "IRA for 2026", "bool")]),
       ("IRA contributions not deducted, and Roth conversions (Form 8606, 2026 only)",
        [(f"ira_basis.{who}.{key}", f"{name}: {label}, 0 if none", "text") for who, name in (("taxpayer", "You"), ("spouse", "Spouse")) for key, label in _BASIS]
        + [("ira_basis.facts_true", "All of these are true: the figures cover every traditional, SEP and SIMPLE IRA each of us owns, and none "
            "was inherited; any earlier basis agrees with the last Form 8606 filed; no rollover was still open on December 31, 2026; no "
            "contribution was taken back out or switched between a traditional and a Roth IRA; none was a disaster withdrawal or was paid "
            "back; traditional and Roth contributions for 2026 add up to $7,500 or less for each of us ($8,600 at 50 or older)", "bool")]),
       ("Money taken out before age 59½ (2026 only)",
        [("no_early_withdrawals", "No taxable IRA or pension money was taken out before age 59½ (leave out Roth conversions)", "bool")]
        + [field for who, name in (("taxpayer", "You"), ("spouse", "Spouse")) for field in (
            (f"early_withdrawals.{who}.amount", f"{name}: taxable amount taken out early", "text"),
            (f"early_withdrawals.{who}.excepted", f"{name}: part with an exception to the 10% tax", "text"),
            (f"early_withdrawals.{who}.exception", f"{name}: exception number from the Form 5329 instructions", tuple(EXCEPTIONS)))]
        + [("early_withdrawals.code_1_on_every_1099r", "Box 7a of every one of these Forms 1099-R shows code 1", "bool"),
           ("early_withdrawals.facts_true", "All of these are true: none came from a SIMPLE IRA in its first two years; none came from a Roth "
            "account or a modified endowment contract; none was a disaster withdrawal or was paid back", "bool")]),
       ("IRA and pension money moved, given or used for premiums (2026 only)",
        [("rollovers.ira", "IRA money rolled over, 0 if none", "text"), ("rollovers.pension", "Pension money rolled over, 0 if none", "text"),
         ("rollovers.facts_true", "All of these are true: the money went straight to the new account or got there within 60 days; no more than one "
          "IRA-to-IRA rollover was made by hand in 12 months; nothing went into a Roth account from another kind", "bool"),
         ("charitable_ira_gifts.taxpayer", "Gifts your IRA paid to charity (QCD), 0 if none", "text"),
         ("charitable_ira_gifts.spouse", "Gifts your spouse's IRA paid to charity (QCD), 0 if none", "text"),
         ("charitable_ira_gifts.facts_true", "All of these are true: the giver was 70½ or older on the day of each gift; the IRA paid public charities "
          "directly and there are receipts; no IRA deduction was ever taken for a year the giver was 70½; the gifts are not also deducted; none came "
          "from an active SEP or SIMPLE IRA", "bool"),
         ("public_safety_premiums.amount", "Retired public safety officer: health or long-term care premiums paid from the pension, up to $3,000", "text"),
         ("public_safety_premiums.facts_true", "All of these are true: the officer retired because of age or disability; the premiums cover the officer, "
          "spouse or dependents; the plan is from the officer's former agency; the premiums are not also deducted", "bool")]),
       ("Foreign bank and brokerage accounts (Schedule B, 2026 only)",
        [("foreign_accounts.have", "I had an interest in, or could sign for, an account in a foreign country", "bool"),
         ("foreign_accounts.fbar_required", "I must file FinCEN Form 114 (FBAR)", "bool"),
         ("foreign_accounts.countries", "If so, the countries, separated by commas", "text"),
         ("foreign_accounts.facts_true", "All of these are true: nothing was received from or moved to a foreign trust; the accounts are under the Form "
          "8938 limits; all foreign income is entered", "bool")]),
       ("Rental property (Schedule E, 2026 only)",
        [(f"rentals.properties.{n}.{name}", f"Property {n + 1}: {label}", kind) for n in range(3) for name, label, kind in _RENTAL]
        + [("rentals.other_expense", "What the other rental expenses are", "text"),
           ("rentals.made_1099_payments", "The rentals made payments that need a Form 1099", "bool"),
           ("rentals.will_file_1099s", "Those Forms 1099 were filed or will be", "bool"),
           ("rentals.facts_true", "All of these are true: a filer owned at least 10% of every property and made its decisions, in 2026 and "
            "in any year a loss is carried over from; there are no other passive investments or passive credits; the filers could lose "
            "everything put into the rentals; no filer or relative used a property; there were no hotel-style services, and the average "
            "stay was over 7 days; there are no car or truck expenses; no depreciation, section 179 deduction or amortization started in "
            "2026; the rentals are not a trade or business for the qualified business income deduction; no property was rented to a "
            "filer's own business; none was sold in 2026", "bool")]),
       ("Farm land rented for a share of the crops (Form 4835, 2026 only)",
        [("farm_rental.actively_participated", "The filers took part in decisions, such as approving the tenant or the repairs, and owned at least 10%", "bool"),
         ("farm_rental.ein", "Employer ID number, if any", "text")]
        + [(f"farm_rental.income.{line}", f"{label} (line {line})", "text") for line, label in cropshare.INCOME_LABELS.items()]
        + [(f"farm_rental.expenses.{line}", f"{cropshare.EXPENSE_LABELS[line]} (line {line})", "text") for line in cropshare.expense_lines(2026)]
        + [field for n in range(cropshare.ROWS) for field in (
            (f"farm_rental.other_expenses.{n}.name", f"Other expense {n + 1}, what it was", "text"),
            (f"farm_rental.other_expenses.{n}.amount", f"Other expense {n + 1}, amount", "text"))]
        + [("farm_rental.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in cropshare.FACT_LABELS), "bool")]),
       ("Farm (Schedule F, cash method, 2026 only)",
        [("farm.owner", "Whose farm (taxpayer or spouse; blank means you)", "text"), ("farm.activity", "Main crop or activity", "text"),
         ("farm.code", "Six-digit activity code from Schedule F Part IV", "text"), ("farm.ein", "Employer ID number, if any", "text")]
        + [(f"farm.income.{line}", f"{farm.INCOME_LABELS[line]} (line {line})", "text") for line in farm.INCOME]
        + [(f"farm.expenses.{line}", f"{farm.EXPENSE_LABELS[line]} (line {line})", "text") for line in farm.expense_lines(2026)]
        + [field for n in range(farm.ROWS) for field in (
            (f"farm.other_expenses.{n}.name", f"Other farm expense {n + 1}, what it was", "text"),
            (f"farm.other_expenses.{n}.amount", f"Other farm expense {n + 1}, amount", "text"))]
        + [("farm.social_security_wages", "The owner's own W-2 boxes 3 and 7, 0 if none", "text"),
           ("farm.no_1099_payments", "The farm made no payments that require Form 1099", "bool"),
           ("farm.will_file_1099s", "It made such payments, and the Forms 1099 were or will be filed", "bool"),
           ("farm.loss_all_at_risk", "The farm has a loss, and all the money put into it is at risk", "bool"),
           ("farm.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in farm.FACT_LABELS)
            + ". The farm has no car and truck costs, depreciation or conservation costs to enter", "bool")]),
       ("Partnerships, S corporations, estates and trusts (Schedule K-1, 2026 only)",
        [(f"k1_income.schedules.{n}.{name}", f"K-1 number {n + 1}: {label}", kind) for n in range(4) for name, label, kind in _SHARE]
        + [("k1_income.qbi_loss_from_2025", "Without a business on Schedule C: business loss carried from the 2025 Form 8995, line 16, 0 if none", "text"),
           ("k1_income.social_security_wages", "With self-employment earnings: that partner's own W-2 boxes 3 and 7, 0 if none", "text"),
           ("k1_income.facts_true", "All of these are true: no Schedule K-1 has a loss, section 179 deduction, credit or other item "
            "not asked about here; any interest, dividends and capital gains on them are also entered under Income; none is a farm partnership, a "
            "publicly traded or foreign partnership, or a business that trades securities; no losses are carried over from earlier years, "
            "and no expenses the owner paid are deducted; the owner made no loans to an S corporation and kept the same shares all year", "bool")]),
       ("Foreign tax on dividends and interest (2026 only)",
        [("foreign_tax.tax_paid", "Foreign tax paid (1099-DIV box 7 and 1099-INT box 6), up to $300, or $600 on a joint return", "text"),
         ("foreign_tax.facts_true", "All of these are true: every amount is on a Form 1099-DIV or 1099-INT; there is no other foreign income; the "
          "shares were held at least 16 days; the tax was owed to a country the credit allows; it is not deducted on Schedule A", "bool")]),
       ("Tips not reported to an employer (Form 4137, 2026 only)",
        [(f"unreported_tips.employers.{n}.{key}", f"Employer {n + 1}: {label}", kind) for n in range(untold.ROWS) for key, label, kind in (
            ("who", "whose job", ("taxpayer", "spouse")), ("employer", "name", "text"), ("ein", "employer ID number (W-2 box b)", "text"),
            ("received", "all tips received there, counting the unreported ones", "text"), ("reported", "tips reported to that employer, 0 if none", "text"))]
        + [(f"unreported_tips.{who}.{key}", f"{title}: {label}", "text") for who, title in (("taxpayer", "You"), ("spouse", "Spouse")) for key, label in (
            ("under_20_in_a_month", "unreported tips from months with under $20 of tips from that employer, 0 if none"),
            ("social_security_wages", "boxes 3 and 7 of every W-2, 0 if none"))]
        + [("unreported_tips.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in untold.FACT_LABELS)
            + ". The IRS can add a penalty for not reporting tips, which isn't figured here", "bool")]),
       ("Wages with no social security tax withheld (Form 8919, 2026 only)",
        [(f"uncollected_tax_wages.firms.{n}.{key}", f"Firm {n + 1}: {label}", kind) for n in range(unpaid.ROWS) for key, label, kind in (
            ("who", "who worked there", ("taxpayer", "spouse")), ("firm", "name, as on the Form 1099", "text"), ("ein", "ID number", "text"),
            ("reason", "reason (A: IRS determination letter; C: other IRS mail; G: Form SS-8 filed, no reply; H: both a W-2 and a Form 1099)",
             tuple(code for code, _ in unpaid.REASONS)),
            ("letter_date", "date of the IRS letter, for reasons A and C, YYYY-MM-DD", "text"),
            ("form_1099", "it sent a Form 1099-NEC or 1099-MISC", "bool"), ("wages", "pay that is not on a W-2", "text"))]
        + [(f"uncollected_tax_wages.social_security_wages.{who}", f"{title}: boxes 3 and 7 of every W-2, 0 if none", "text")
           for who, title in (("taxpayer", "You"), ("spouse", "Spouse"))]
        + [("uncollected_tax_wages.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in unpaid.FACT_LABELS), "bool")]),
       ("Installment sales of land and other investments (Form 6252, 2026 only)",
        [(f"installment_sales.sales.{n}.{key}", f"Sale {n + 1}: {label}", kind) for n in range(installment.SALES) for key, label, kind in (
            ("description", "what was sold", "text"), ("personal_use", "it was for personal use, not an investment", "bool"),
            ("acquired", "date acquired, MM/DD/YYYY or INHERITED", "text"), ("sold", "date sold, MM/DD/YYYY", "text"),
            ("selling_price", "selling price, with any debt the buyer took over and no interest", "text"),
            ("debts_assumed", "debts the buyer took over, 0 if none", "text"), ("basis", "cost or other basis", "text"),
            ("selling_expenses", "costs of selling, 0 if none", "text"), ("payments_this_year", "payments received in 2026, without interest, 0 if none", "text"),
            ("payments_earlier", "payments received before 2026, without interest, 0 if none", "text"))]
        + [("installment_sales.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in installment.FACT_LABELS), "bool")]),
       ("Investment land swapped for other land (Form 8824, 2026 only)",
        [(f"land_exchange.{key}", label + (", MM/DD/YYYY; if it came within 45 days, the date it was received" if key == "identified" else ", MM/DD/YYYY" if key in exchange.DATES else ", 0 if none" if key in exchange.AMOUNTS[2:] else ""), "text") for key, label in exchange.FIELDS]
        + [("land_exchange.facts_true", "All of these are true: " + "; ".join(text[0].lower() + text[1:] for text in exchange.FACT_LABELS), "bool")]),
       ("Other payments (2026 only)",
        [("extension_payment", "Paid with a request for more time to file (Form 4868)", "text")]
        + [(f"excess_social_security.employers.{n}.{key}", f"Too much social security tax withheld, employer {n + 1}: {label}", kind)
           for n in range(EMPLOYERS) for key, label, kind in (("who", "whose job", ("taxpayer", "spouse")), ("employer", "name", "text"),
                                                              ("withheld", "W-2 box 4", "text"))]
        + [("excess_social_security.facts_true", "No railroad retirement tax was withheld. List every employer of a person who had two or more, "
            "when box 4 adds up to more than $11,439 for that person", "bool")]),
       ("Home energy credit from 2025 (2026 only)",
        [("energy_credit_from_2025", "Credit carried over from your 2025 Form 5695, line 16", "text")]),
       ("Direct deposit and IRS PINs (2026 only)",
        [("direct_deposit.routing_number", "Refund: bank routing number", "text"), ("direct_deposit.account_number", "Refund: account number", "text"),
         ("direct_deposit.account_type", "Refund: kind of account", ("checking", "savings")),
         ("identity_pins.taxpayer", "Your identity protection PIN from the IRS, if you have one", "text"),
         ("identity_pins.spouse", "Your spouse's identity protection PIN, if there is one", "text")])]
    + [("Itemized deductions (Schedule A)",
        [("itemize", "Itemize instead of taking the standard deduction", "bool")]
        + [(f"itemized.{name}", label, "text") for name, label in (
            ("medical", "Medical and dental expenses not reimbursed"),
            ("state_income_taxes", "State and local income taxes paid"),
            ("real_estate_taxes", "Real estate taxes"), ("personal_property_taxes", "Personal property taxes"),
            ("mortgage_interest", "Home mortgage interest (Form 1098 box 1)"),
            ("mortgage_average_balance", "Average mortgage balance in the year"),
            ("cash_gifts", "Cash gifts to charity"))])]
    + [(f"{title} payers (only over $1,500)",
        [(f"{part}.{n}.{key}", f"Payer {n + 1} {key}", "text") for n in range(PAYER_ROWS) for key in ("name", "amount")])
       for part, title in (("interest_payers", "Interest"), ("dividend_payers", "Dividend"))]
    + [("Questions", [("digital_assets", "Did you receive, sell or exchange a digital asset in the year?", ("no", "yes")),
                      ("none_apply", NONE_APPLY, "bool")])]
)


def _with_second(sections):
    """The sections with one for a second business after the first: the same questions, less those only the first takes."""
    at = next(n for n, (title, _) in enumerate(sections) if title == "Self-employment (Schedule C)")
    fields = [("has_second_business", "There was a second business, of the same owner or the other spouse", "bool"),
              *(("second_" + name, label.replace("2026 only: ", ""), kind) for name, label, kind in sections[at][1]
                if name.startswith("business.") and name.split(".")[1] not in FIRST_ONLY)]
    return [*sections[:at + 1], ("Second business (Schedule C, 2026 only)", fields), *sections[at + 1:]]


SECTIONS = _with_second(SECTIONS)


def _business(typed):
    """The return file's entry for one business; `typed` has its answers without the prefix."""
    business = dict(typed)
    on = lambda name: typed.get(name) == "1"
    expenses = {key.split(".", 1)[1]: business.pop(key) for key in list(business) if key.startswith("expenses.")}
    business.pop("no_1099_payments", None)
    business.pop("materially_participated", None)
    for name in ("vehicle", "inventory", "other_expenses", "home_office", "home_expenses", "sep", "health_insurance"):
        _group(business, name)
    if on("will_file_1099s"):
        business["will_file_1099s"] = True
    if business.pop("loss_all_at_risk", None):
        business["loss_all_at_risk"] = True
    return dict(business, who=business.get("who") or "taxpayer", expenses=expenses, materially_participated=on("materially_participated"),
                made_1099_payments=not on("no_1099_payments"))


def _group(business, name):
    """Move the flat answers of one group, such as vehicle.business_miles, into the shape the return file has."""
    found = {key.split(".", 1)[1]: business.pop(key) for key in list(business) if key.startswith(name + ".")}
    if name == "other_expenses":
        rows = [[found.get(f"{n}.name", ""), found.get(f"{n}.amount", "")] for n in range(OTHER_ROWS)]
        if any(map(any, rows)):
            business[name] = [row for row in rows if any(row)]
    elif found and name == "vehicle":
        miles = {key: int(v) if v.isdigit() else v for key, v in found.items() if key.endswith("_miles")}
        business[name] = {**found, **miles, **{key: found.get(key) == "1" for key in VEHICLE_ANSWERS}}
    elif found and name == "home_office":
        true = found.pop("facts_true", None) == "1"
        business[name] = {**{k: int(v) if v.isdigit() and k != "gross_income_from_home" else v for k, v in found.items()},
                          "facts": dict.fromkeys(SIMPLE_FACTS, true)}
    elif set(found) - {"owns_home", "facts_true"} and name == "home_expenses":
        whole = lambda text: int(text) if text.isdigit() else text
        business[name] = {**{key: found.get(key, "") for key in ("first_used", "gross_income_from_home", "carryover_operating",
                                                                 "carryover_depreciation", "home_basis", "land_value")},
                          **{key: whole(found.get(key, "")) for key in ("home_square_feet", "office_square_feet")},
                          "owns_home": found.get("owns_home") == "1", "facts": dict.fromkeys(HOME_FACTS, found.get("facts_true") == "1"),
                          **{column: {line: found[f"{column}.{line}"] for line in lines if f"{column}.{line}" in found}
                             for column, lines in (("indirect", INDIRECT), ("direct", DIRECT))}}
    elif name in ("sep", "health_insurance"):
        amount, facts = ("contribution", SEP_FACTS) if name == "sep" else ("premiums", HEALTH_FACTS)
        if amount in found:
            business[name] = {amount: found[amount], "facts": dict.fromkeys(facts, found.get("facts_true") == "1")}
    elif found and name != "home_expenses":
        true = found.pop("facts_true", None) == "1"
        business[name] = {**found, "facts": dict.fromkeys(STOCK_FACTS, true)}


def build(values):
    """The return file for what was typed: {field name: text}, check boxes "1" when ticked."""
    given = {k: str(v).strip() for k, v in values.items() if str(v).strip()}
    on = lambda name: given.get(name) == "1"
    part = lambda prefix: {k[len(prefix):]: v for k, v in given.items() if k.startswith(prefix)}

    def person(who):
        out = part(f"{who}.")
        for flag in ("born_before_1961", "blind"):
            if flag in out:
                out[flag] = out[flag] == "1"
        return out

    q = {"filing_status": given.get("filing_status", ""), "taxpayer": person("taxpayer"),
         "address": part("address."), "income": part("income."), "payments": part("payments.")}
    if q["filing_status"] == "mfj":
        q["spouse"] = person("spouse")
    if q["filing_status"] == "mfs":
        q["mfs"] = {"spouse_name": given.get("mfs.spouse_name", ""), "spouse_ssn": given.get("mfs.spouse_ssn", ""),
                    "spouse_itemizes": on("mfs.spouse_itemizes"),
                    "lived_apart_all_year": on("mfs.lived_apart_all_year")}
    if "digital_assets" in given:
        q["digital_assets"] = given["digital_assets"] == "yes"
    if q["filing_status"] == "hoh":
        q["paid_over_half_cost_of_home"] = on("paid_over_half_cost_of_home")
    if on("lived_apart_last_six_months"):
        q["lived_apart_last_six_months"] = True
    dependents = []
    for n in range(DEPENDENT_ROWS):
        row = part(f"dependents.{n}.")
        if row.get("first"):
            dependents.append({name: on(f"dependents.{n}.{name}") if name in _BOOLS else row.get(name, "")
                               for name in DEPENDENT})
            months = row.get("months_in_home", "")
            if months:
                dependents[-1]["months_in_home"] = int(months) if months.isdigit() else months
            if on(f"dependents.{n}.form_8332"):
                dependents[-1]["form_8332"] = True
    if dependents:
        q["dependents"] = dependents
    if q["filing_status"] == "qss":
        q["surviving_spouse"] = dict.fromkeys(SURVIVOR_FACTS_2026, on("surviving_spouse.facts_true"))
    released = []
    for n in range(3):
        row = part(f"released_children.{n}.")
        if row:
            months = row.get("months_lived_with_you", "")
            released.append({**{name: row.get(name, "") for name in ("first", "last", "ssn", "relationship", "birth_date")},
                             **{name: row.get(name) == "1" for name in RELEASED_ANSWERS},
                             **dict.fromkeys(released_facts(2026), row.get("facts_true") == "1"),
                             "months_lived_with_you": int(months) if months.isdigit() else months})
    if released:
        q["released_children"] = released
    if on("claimed.yes"):
        q[CLAIMED] = {NO_FORM_8615: on("claimed.form_8615_not_needed")}
    for name in ("energy_credit_from_2025", "extension_payment"):
        if name in given:
            q[name] = given[name]
    tips = part("unreported_tips.")
    rows = [{key: tips.get(f"employers.{n}.{key}", "") for key in untold.ROW} for n in range(untold.ROWS)]
    rows = [{**row, "who": row["who"] or "taxpayer"} for row in rows if any(row[key] for key in untold.ROW[1:])]
    if rows:
        q["unreported_tips"] = {"employers": rows, **{who: {key: tips.get(f"{who}.{key}", "") for key in untold.PERSON} for who in ("taxpayer", "spouse") if who in q},
                                "facts": dict.fromkeys(untold.FACTS, tips.get("facts_true") == "1")}
    sold = part("installment_sales.")
    rows = [{k.split(".", 2)[2]: v for k, v in sold.items() if k.startswith(f"sales.{n}.")} for n in range(installment.SALES)]
    rows = [{**{key: row.get(key, "") for key in installment.SALE}, "personal_use": row.get("personal_use") == "1"} for row in rows if set(row) - {"personal_use"}]
    if rows:
        q["installment_sales"] = {"sales": rows, "facts": dict.fromkeys(installment.FACTS, sold.get("facts_true") == "1")}
    swap = part("land_exchange.")
    if set(swap) - {"facts_true"}:
        q["land_exchange"] = {**{key: swap.get(key, "") for key, _ in exchange.FIELDS}, "facts": dict.fromkeys(exchange.FACTS, swap.get("facts_true") == "1")}
    bare = part("uncollected_tax_wages.")
    rows = [{k.split(".", 2)[2]: v for k, v in bare.items() if k.startswith(f"firms.{n}.")} for n in range(unpaid.ROWS)]
    rows = [{**{key: row.get(key, "") for key in unpaid.ROW}, "who": row.get("who", "taxpayer"), "form_1099": row.get("form_1099") == "1",
             **({"letter_date": row["letter_date"]} if "letter_date" in row else {})} for row in rows if set(row) - {"who", "form_1099"}]
    if rows:
        q["uncollected_tax_wages"] = {"firms": rows, "facts": dict.fromkeys(unpaid.FACTS, bare.get("facts_true") == "1"),
                                      "social_security_wages": {who: bare.get(f"social_security_wages.{who}", "") for who in ("taxpayer", "spouse") if who in q}}
    withheld = part("excess_social_security.")
    if any(key.endswith((".employer", ".withheld")) for key in withheld):
        rows = [{key: withheld.get(f"employers.{n}.{key}", "") for key in ("who", "employer", "withheld")} for n in range(EMPLOYERS)]
        q["excess_social_security"] = {"employers": [{**row, "who": row["who"] or "taxpayer"} for row in rows if row["employer"] or row["withheld"]],
                                       "facts": {NO_RAILROAD_TAX: withheld.get("facts_true") == "1"}}
    for payers in ("interest_payers", "dividend_payers"):
        rows = [[given.get(f"{payers}.{n}.name", ""), given.get(f"{payers}.{n}.amount", "0")]
                for n in range(PAYER_ROWS) if given.get(f"{payers}.{n}.name")]
        if rows:
            q[payers] = rows
    for entry in ("business", "second_business"):
        if on(f"has_{entry}"):
            q[entry] = _business(part(f"{entry}."))
    grown = part("farm.")
    if set(grown) - {"owner", "no_1099_payments"}:
        lines = lambda name: {key.split(".", 1)[1]: v for key, v in grown.items() if key.startswith(name + ".")}
        rows = [{"name": grown.get(f"other_expenses.{n}.name", ""), "amount": grown.get(f"other_expenses.{n}.amount", "")} for n in range(farm.ROWS)]
        paid = not on("farm.no_1099_payments")
        q["farm"] = {"owner": grown.get("owner", "taxpayer"), **{name: grown.get(name, "") for name in ("activity", "code", "social_security_wages")},
                     **({"ein": grown["ein"]} if "ein" in grown else {}),
                     "income": lines("income"), "expenses": lines("expenses"), "other_expenses": [row for row in rows if any(row.values())],
                     "made_1099_payments": paid, **({"will_file_1099s": on("farm.will_file_1099s")} if paid else {}),
                     **({"loss_all_at_risk": True} if on("farm.loss_all_at_risk") else {}),
                     "facts": dict.fromkeys(farm.FACTS, on("farm.facts_true"))}
    land = part("farm_rental.")
    if set(land) - {"actively_participated"}:
        lines = lambda name: {key.split(".", 1)[1]: v for key, v in land.items() if key.startswith(name + ".")}
        rows = [{"name": land.get(f"other_expenses.{n}.name", ""), "amount": land.get(f"other_expenses.{n}.amount", "")} for n in range(cropshare.ROWS)]
        q["farm_rental"] = {**({"ein": land["ein"]} if "ein" in land else {}), "actively_participated": land.get("actively_participated") == "1",
                            "income": lines("income"), "expenses": lines("expenses"), "other_expenses": [row for row in rows if any(row.values())],
                            "facts": dict.fromkeys(cropshare.FACTS, land.get("facts_true") == "1")}
    care = part("child_care.")
    if care:
        rows = {name: [dict(r) for r in ({k.split(".", 2)[2]: v for k, v in care.items() if k.startswith(f"{name}.{n}.")}
                                         for n in range(3)) if r] for name in ("providers", "children")}
        earned = {who: care.get(f"earned_income.{who}", "0") for who in ("taxpayer", "spouse")}
        q["child_care"] = {**rows, **({"earned_income": earned} if "spouse" in q else {}),
                           "facts": dict.fromkeys(CARE_FACTS, care.get("facts_true") == "1")}
        names = [named_for(name, 2026) for name in BENEFITS]
        if any(f"benefits.{name}" in care for name in names):
            q["child_care"]["facts"][NO_BENEFITS] = False
            q["child_care"]["benefits"] = {**{name: care.get(f"benefits.{name}", "") for name in names}, "facts": dict.fromkeys(
                (named_for(fact, 2026) for fact in BENEFIT_FACTS), care.get("benefits.facts_true") == "1")}
    for name, rows_name, limit, facts in (("tips", "employers", EMPLOYERS, TIP_FACTS), ("overtime", "employers", EMPLOYERS, OVERTIME_FACTS),
                                          ("car_loans", "vehicles", 2, CAR_FACTS)):
        found = part(f"{name}.")
        if found:
            rows = [{key: found.get(f"{rows_name}.{n}.{key}", "") for key in (("vin", "interest") if name == "car_loans" else ("name", "ein", "amount"))}
                    for n in range(limit)]
            q[name] = {rows_name: [row for row in rows if any(row.values())],
                       "facts": dict.fromkeys(facts, found.get("facts_true") == "1")}
    for entry in ("hsa", "second_hsa"):
        if not on(f"has_{entry}") or entry == "second_hsa" and "hsa" not in q:
            continue
        typed = part(f"{entry}.")
        account = {**{name: typed.get(name, "") for name in HSA_AMOUNTS}, "age_55_by_end_of_2026": typed.get("age_55") == "1",
                   **{name: typed[name] for name in (FREE, SHARE) if name in typed}}
        if entry == "hsa":
            months = {name: typed[name] for name in ("self_only_months", "family_months", "december") if name in typed}
            count = lambda text: int(text) if text.isdigit() else text
            account.update(owner=typed.get("owner") or "taxpayer", same_coverage_all_year=not months,
                           facts={**dict.fromkeys(HSA_FACTS_2026, typed.get("facts_true") == "1"), ONE_HSA: not on("has_second_hsa")})
            if months:
                account["part_year"] = {**{name: count(months.get(name, "0")) for name in ("self_only_months", "family_months")},
                                        "december": months.get("december", "")}
        if "part_year" not in account:
            account["coverage"] = typed.get("coverage") or (q["hsa"].get("coverage", "self") if entry == "second_hsa" else "self")
        q[entry] = account
    for name, facts in (("other_income", OTHER_FACTS), ("tax_exempt", TAX_EXEMPT_FACTS), ("foreign_tax", FOREIGN_TAX_FACTS)):
        found = part(f"{name}.")
        true = found.pop("facts_true", None) == "1"
        if found:
            q[name] = {**found, "facts": dict.fromkeys(facts, true)}
    for name, parts in UNTAXED.items():
        found = part(f"{name}.")
        if any(key in found for key in parts):
            q[name] = {**{key: found.get(key, "") for key in parts if key != "spouse" or "spouse" in q},
                       "facts": dict.fromkeys(UNTAXED_FACTS[name], found.get("facts_true") == "1")}
    abroad = part("foreign_accounts.")
    if abroad:                                         # anything typed here counts as having an account
        q["foreign_accounts"] = {"fbar_required": on("foreign_accounts.fbar_required"), "facts": dict.fromkeys(ACCOUNT_FACTS, abroad.get("facts_true") == "1"),
                                 **({"countries": abroad["countries"]} if "countries" in abroad else {})}
    iras = part("ira_deduction.")
    if any(name.endswith(".contribution") for name in iras):
        q["ira_deduction"] = {**{who: {"contribution": iras.get(f"{who}.contribution", "0"),
                                       **{name: iras.get(f"{who}.{name}") == "1" for name in ("covered_by_plan_at_work", AGE_50)}}
                                 for who in ("taxpayer", "spouse") if who in q},
                              "facts": dict.fromkeys(IRA_FACTS, iras.get("facts_true") == "1")}
    basis = part("ira_basis.")
    if set(basis) - {"facts_true"}:
        # A filer with nothing typed has no Form 8606. Once anything is typed, a blank is left blank, and is refused.
        blank = {who: "" if any(key.startswith(who + ".") for key in basis) else "0" for who in ("taxpayer", "spouse") if who in q}
        q["ira_basis"] = {**{who: {name: basis.get(f"{who}.{name}", none) for name in AMOUNTS_2026} for who, none in blank.items()},
                          "facts": dict.fromkeys(BASIS_FACTS, basis.get("facts_true") == "1")}
    if on("no_early_withdrawals"):
        q["no_early_withdrawals"] = True
    early = part("early_withdrawals.")
    if any(key.endswith((".amount", ".excepted")) for key in early):
        q["early_withdrawals"] = {**{who: {**{name: early.get(f"{who}.{name}", "0") for name in ("amount", "excepted")},
                                          "exception": early.get(f"{who}.exception") or ("none" if early.get(f"{who}.excepted", "0") == "0" else "")}
                                     for who in ("taxpayer", "spouse") if who in q},
                                  "code_1_on_every_1099r": early.get("code_1_on_every_1099r") == "1",
                                  "facts": dict.fromkeys(EARLY_FACTS, early.get("facts_true") == "1")}
    rent = part("rentals.")
    rows = [{k.split(".", 2)[2]: v for k, v in rent.items() if k.startswith(f"properties.{n}.")} for n in range(3)]
    if any(set(row) - {"type"} for row in rows):
        whole = lambda row: {**row, **({"fair_rental_days": int(row["fair_rental_days"])} if row.get("fair_rental_days", "").isdigit() else {})}
        q["rentals"] = {"properties": [whole(row) for row in rows if set(row) - {"type"}], "made_1099_payments": on("rentals.made_1099_payments"),
                        "facts": dict.fromkeys(RENTAL_FACTS, rent.get("facts_true") == "1"),
                        **({"will_file_1099s": on("rentals.will_file_1099s")} if on("rentals.made_1099_payments") else {}),
                        **({"other_expense": rent["other_expense"]} if "other_expense" in rent else {})}
    shares = part("k1_income.")
    rows = [{k.split(".", 2)[2]: v for k, v in shares.items() if k.startswith(f"schedules.{n}.")} for n in range(4)]
    rows = [row for row in rows if set(row) - {"kind", "owner", "takes_part"}]
    if rows:
        # A blank amount stays blank, and is refused. One that is only for another kind of Schedule K-1 is left out unless typed.
        paid = lambda row: row.get("distributions", "0") != "0"
        asked = lambda row: [name for name, *_ in _SHARE if name in row or (paid(row) if name in BASIS else _SHARE_ONLY.get(name, row.get("kind")) == row.get("kind"))]
        q["k1_income"] = {"schedules": [{name: row.get("takes_part") == "1" if name == "takes_part" else row.get(name, "") for name in asked(row)}
                                        for row in rows],
                          "facts": dict.fromkeys(SHARE_FACTS, shares.get("facts_true") == "1"),
                          **{name: shares[name] for name in ("qbi_loss_from_2025", "social_security_wages") if name in shares}}
    bank = part("direct_deposit.")
    if set(bank) - {"account_type"}:
        q["direct_deposit"] = {name: bank.get(name, "") for name in ("routing_number", "account_number", "account_type")}
    if part("identity_pins."):
        q["identity_pins"] = part("identity_pins.")
    high = part("high_income.")
    if high:
        q["high_income"] = {"medicare_tax_withheld": high.get("medicare_tax_withheld", ""),
                            "facts": {HIGH_INCOME_FACTS[0]: high.get("facts_true") == "1"}}
    saved = part("savers_credit.")
    if saved:
        q["savers_credit"] = {
            **{who: {name: saved.get(f"{who}.{name}", "") for name in ("ira", "deferrals")} for who in ("taxpayer", "spouse") if who in q},
            "distributions": saved.get("distributions", ""), "facts": dict.fromkeys(SAVER_FACTS_2026, saved.get("facts_true") == "1")}
    students = []
    for n in range(STUDENT_ROWS):
        row, school = part(f"students.{n}."), part(f"students.{n}.institution.")
        if not row.get("ssn"):
            continue
        flags = ("received_1098t", "prior_1098t_box7", "no_1098t_exception")
        student = {"ssn": row["ssn"], "credit": row.get("credit", ""), "expenses": row.get("expenses", ""),
                   "institution": {"name": school.get("name", ""), "address": school.get("address", ""),
                                   "ein": school.get("ein", ""),
                                   **{k: school.get(k) == "1" for k in flags[:2]},
                                   **({flags[2]: True} if school.get(flags[2]) == "1" else {})}}
        if student["credit"] == "aoc":
            student["answers"] = {q_: row.get(q_) == "1" for q_ in AOC_QUESTIONS}
        students.append(student)
    if students:
        q["education"] = {"students": students, "no_refundable_aoc": on("no_refundable_aoc")}
    adjustments = part("adjustments.")
    if adjustments:
        q["adjustments"] = adjustments
    if on("itemize"):
        q["itemized"] = part("itemized.")
    if on("claim_eic"):
        q["earned_income_credit"] = dict(part("earned_income_credit."),
                                         could_be_qualifying_child_of_another=on("could_be_child_of_another"),
                                         no_prior_disallowance=on("no_prior_disallowance"))
    q["confirm"] = {}
    if given.get("tax_year") == "2026":
        q["tax_year"] = 2026
        q["citizen_or_work_authorized"] = {w: given[f"{w}_citizen"] == "yes" for w in ("taxpayer", "spouse")
                                           if w in q and f"{w}_citizen" in given}
        if on("decline_eic"):
            q["decline_earned_income_credit"] = True
        for who in ("taxpayer", "spouse"):
            if "born_before_1961" in q.get(who, {}):
                q[who]["born_before_1962"] = q[who].pop("born_before_1961")
    if on("none_apply"):
        listed = {"has_dependents": bool(dependents), "claims_earned_income_credit": on("claim_eic"),
                  "itemizes": on("itemize"),
                  "tips_overtime_or_car_loan_deduction": any(name in q for name in ENTRIES),
                  "tax_exempt_interest": "tax_exempt" in q, "identity_protection_pin": "identity_pins" in q, "foreign_accounts": "foreign_accounts" in q, "claimed_as_dependent": CLAIMED in q,
                  "age_65_or_blind": any(q.get(w, {}).get(f) for w in ("taxpayer", "spouse")
                                         for f in ("born_before_1961", "born_before_1962", "blind"))}
        q["confirm"] = {name: listed.get(name, False) for name in CONFIRM_NOT}
    return q
