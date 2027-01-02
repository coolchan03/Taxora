"""The questions for a 2025 Form 1040 filing copy, for a screen to draw, and the return they make.

`screens()` describes the form as plain data. `to_return` turns typed text into the input of
`individual_filing`, and `from_return` turns a saved return back into typed text. This module checks only
that every question shown is answered; `individual_filing` checks the answers. A field's `when` lists
(path, value) pairs: it is shown while any of them holds.
"""
from calendar import month_name

from .diagnostics import refuse
from . import individual_exchange, individual_farm, individual_farm_rental, individual_home, individual_simple, individual_adoption, individual_child_election, individual_installment, individual_uncollected, individual_unreported_tips
from .individual_business import SAME_ADDRESS
from .individual_equipment import YEARS
from .individual_filing_1a import ENTRIES, SEVERAL_JOBS_NOTE
from .individual_schedules import MOST_DEPENDENTS, SPECIAL

YES_NO = (("yes", "Yes"), ("no", "No"))
JOINT = (("filing_status", "mfj"),)
HOH = (("filing_status", "hoh"),)
_BY_PARENT = (("home_person.kind", "parent"),)
_BY_RELATIVE = (("home_person.kind", "relative"),)
BENEFITS = "child_care.has_benefits"
SEP, HEALTH = "business.has_sep", "business.has_health_insurance"
DRIVES = "depreciation.depreciates_vehicle"
HOME_METHOD = "business.home_office_method"
NOT_IN_A_SECOND = ("no_home_office", "no_depreciation_or_form_4562", "no_health_insurance_or_retirement_plan_deduction")
SAME = "business.same_address"          # typed answers that are stored another way
MONTHS = "months"
SHARED = {"shared.ssns": "filer_ssns_valid_for_work", "shared.form_8867": "form_8867", "shared.no_8862": "no_form_8862"}


def _f(path, label, kind="text", *, help="", optional=False, choices=(), when=()):
    return {"path": path, "label": label, "kind": kind, "help": help, "optional": optional,
            "choices": [list(c) for c in choices], "when": [list(w) for w in when]}


def _money(path, label, help="", **more):
    return _f(path, label, "money", help=help, optional=more.pop("optional", True), **more)


def _ask(path, label, help="", **more):
    return _f(path, label, "yesno", help=help, choices=YES_NO, **more)


def _fact(path, label, **more):
    return _f(path, label, "fact", **more)


def _screen(title, fields=(), *, gate=None, tables=(), when=(), note=""):
    return {"title": title, "gate": gate, "fields": list(fields), "tables": list(tables), "when": [list(w) for w in when],
            "note": note}


def _hsa_excess(entry):
    """Questions on HSA money over the limit that stays in the account (Form 5329 Part VII)."""
    path, over = f"{entry}.excess_left_in_the_account.", ((f"{entry}.has_excess", "yes"),)
    return [_ask(f"{entry}.has_excess", "Was more put in than the limit, and left in the account?",
                 "It owes 6% tax on Form 5329. Answer No if the extra is taken out before the return is due."),
            _money(path + "account_value", "Value of the HSA on December 31, 2025", "Add 2025 contributions made in 2026.",
                   optional=False, when=over),
            _fact(path + "facts.none_over_the_limit_from_2024", "No HSA money over the limit was left from 2024", when=over)]


def _table(path, title, add, limit, fields, **more):
    return {"path": path, "title": title, "add": add, "limit": limit, "fields": fields, "optional": more.get("optional", False)}


KIDDIE = "claimed_by_another.has_parent"
_KIDDIE_YES = ((KIDDIE, "yes"),)
_KIDDIE_FIELDS = (
    _f("claimed_by_another.parent.name", "Parent's name", when=_KIDDIE_YES,
       help="Use the joint return of parents who file together. Otherwise use the parent the Form 8615 instructions pick, often the one with more taxable income."),
    _f("claimed_by_another.parent.ssn", "Parent's SSN", when=_KIDDIE_YES),
    _f("claimed_by_another.parent.filing_status", "Parent's filing status", "choice", when=_KIDDIE_YES, choices=(
        ("single", "Single"), ("mfj", "Married filing jointly"), ("mfs", "Married filing separately"), ("hoh", "Head of household"),
        ("qss", "Qualifying surviving spouse"))),
    _money("claimed_by_another.parent.taxable_income", "Parent's taxable income (Form 1040 line 15)", optional=False, when=_KIDDIE_YES),
    _money("claimed_by_another.parent.tax", "Parent's tax (Form 1040 line 16)", optional=False, when=_KIDDIE_YES),
    _money("claimed_by_another.parent.other_children_line_5", "Line 5 of the other children's Forms 8615", "Enter 0 when this parent has no other child with the form.",
           optional=False, when=_KIDDIE_YES),
    _fact("claimed_by_another.parent.facts.right_parent_chosen", "This is the parent whose return the Form 8615 instructions say to use", when=_KIDDIE_YES),
    _fact("claimed_by_another.parent.facts.parent_tax_from_table_or_computation_worksheet",
          "The parent's tax came from the Tax Table or the Tax Computation Worksheet, with no Form 2555, 4972 or 8814", when=_KIDDIE_YES))


_BASIS_FACTS = (
    ("figures_cover_every_traditional_sep_and_simple_ira", "The figures cover every traditional, SEP and SIMPLE IRA each filer owns, and none was inherited"),
    ("earlier_basis_agrees_with_the_last_form_8606", "Any earlier basis agrees with the last Form 8606 filed"),
    ("no_rollover_was_open_at_year_end", "No rollover was still open on December 31, 2025"),
    ("no_returned_or_recharacterized_contribution", "No contribution was taken back out or switched between a traditional and a Roth IRA"),
    ("no_disaster_distribution_or_repayment", "None was a disaster withdrawal or was paid back"),
    ("contributions_within_the_yearly_limit",
     "Each filer's traditional and Roth contributions for 2025 add up to $7,000 or less ($8,000 at 50 or older)"))


def _basis(who, name, when=()):
    path = f"ira_basis.{who}."
    return [_f(path + key, f"{name}: {label}", "money", when=when, help=note) for key, label, note in (
        ("nondeductible", "IRA contributions for 2025 that aren't deducted", "To a traditional IRA. Enter 0 for none."),
        ("paid_in_2026", "the part of those paid in 2026", "From January 1 through April 15, 2026. Enter 0 for none."),
        ("earlier_basis", "IRA basis from earlier years", "Line 14 of the last Form 8606. Enter 0 for none."),
        ("year_end_value", "value of all traditional IRAs on December 31, 2025", "From Form 5498 or the year-end statements. Leave out Roth IRAs."),
        ("distributions", "traditional IRA withdrawals in 2025", "Leave out conversions. Enter 0 for none."),
        ("converted", "converted to a Roth IRA in 2025", "Enter 0 for none."),
        ("roth_distributions", "Roth IRA withdrawals that weren't qualified", "Box 7 of Form 1099-R usually shows J or T. Enter 0 for none."),
        ("roth_contributions", "Roth contributions not yet withdrawn before 2025", "Every year's contributions, less earlier withdrawals. Enter 0 for none."))]


def _ira(who, name, when=()):
    path = f"ira_deduction.{who}."
    return [_f(path + "contribution", f"{name}'s IRA contribution for 2025", "money", when=when, help="Enter 0 for none."),
            _ask(path + "covered_by_plan_at_work", f"Was the {who} covered by a retirement plan at work?",
                 "Form W-2 box 13. A SEP for a business counts too.", when=when),
            _ask(path + "age_50_by_end_of_2025", f"Was the {who} 50 or older at the end of 2025?", when=when)]


_HOME_COSTS = (("16", "mortgage interest"), ("17", "real estate taxes"), ("18", "insurance"), ("19", "rent"),
               ("20", "repairs and maintenance"), ("21", "utilities"), ("22", "other expenses"))


def _home(path, when, more):
    """The questions both home office methods ask, with this method's own ones in the middle."""
    return [_f(path + "home_square_feet", "Square feet of the whole home", "whole", when=when),
            _f(path + "office_square_feet", "Square feet used for business", "whole", when=when),
            _f(path + "gross_income_from_home", "Gross income from work done in the home", "money", when=when,
               help="The gross income above if all the work is done there."), *more,
            _fact(path + "facts.regular_and_exclusive_business_use", "The space is used regularly and only for business", when=when),
            _fact(path + "facts.main_place_of_business_or_meets_clients_there",
                  "It is the main place of business, where clients are met, or a separate building", when=when),
            _fact(path + "facts.only_home_and_only_business_using_it", "Only one home, and no other business uses the space", when=when),
            _fact(path + "facts.not_daycare_or_rental", "Not a daycare or a rental", when=when),
            _fact(path + "facts.no_sale_of_business_assets", "No business property was sold in 2025", when=when)]


def _person(who, name, when=()):
    return [_f(f"{who}.first", f"{name} first name and middle initial", when=when), _f(f"{who}.last", f"{name} last name", when=when),
            _f(f"{who}.ssn", f"{name} SSN", help="Nine digits, such as 123-45-6789.", when=when),
            _f(f"{who}.occupation", f"{name} occupation", when=when)]


_EXPENSES = (("8", "Advertising"), ("9", "Car and truck expenses"), ("10", "Commissions and fees"), ("11", "Contract labor"),
             ("12", "Depletion"), ("14", "Employee benefit programs"), ("15", "Insurance (other than health)"),
             ("16a", "Mortgage interest paid to banks"), ("16b", "Other interest"), ("17", "Legal and professional services"),
             ("18", "Office expense"), ("19", "Pension and profit-sharing plans"), ("20a", "Rent: vehicles, machinery and equipment"),
             ("20b", "Rent: other business property"), ("21", "Repairs and maintenance"), ("22", "Supplies"),
             ("23", "Taxes and licenses"), ("24a", "Travel"), ("24b", "Deductible meals"), ("25", "Utilities"),
             ("26", "Wages"))
_RENTAL_COSTS = (("5", "Advertising"), ("6", "Travel, with no car expenses"), ("7", "Cleaning and maintenance"), ("8", "Commissions"),
                 ("9", "Insurance"), ("10", "Legal and other professional fees"), ("11", "Management fees"),
                 ("12", "Mortgage interest paid to banks"), ("13", "Other interest"), ("14", "Repairs"), ("15", "Supplies"),
                 ("16", "Taxes"), ("17", "Utilities"), ("18", "Depreciation"), ("19", "Other expenses"))
_RENTAL_FACTS = (
    ("actively_managed_every_property", "A filer owned at least 10% of every property and made its decisions, such as approving tenants, in 2025 and in any year a loss is carried over from"),
    ("rentals_are_the_only_passive_activities_and_there_are_no_passive_credits",
     "No other passive investments or losses carried over from them, and no passive credits"),
    ("all_amounts_at_risk", "The filers could lose everything put into the rentals"),
    ("no_personal_use", "No filer or relative used a property in 2025"),
    ("no_hotel_style_services_or_average_stays_of_seven_days_or_less", "No hotel-style services, and the average stay was over 7 days"),
    ("no_car_expenses", "No car or truck expenses"),
    ("nothing_else_first_depreciated_in_2025_and_no_section_179_or_amortization",
     "No depreciation that started in 2025 except the buildings and appliances listed, and no section 179 deduction or new amortization"),
    ("not_a_trade_or_business_for_the_qualified_business_deduction",
     "The rentals are not a trade or business for the qualified business income deduction"),
    ("not_rented_to_the_filers_own_business", "No property was rented to a filer's own business"),
    ("no_rental_property_sold_in_2025", "No rental property was sold in 2025"))
_DEPENDENTS = tuple((str(n), f"Dependent {n}") for n in range(1, MOST_DEPENDENTS + 1))
_CARE_FACTS = (
    ("care_was_so_the_filers_could_work", "The care let every filer work or look for work"),
    ("care_was_before_age_13_or_for_a_disabled_dependent", "The costs are only for days before a child turned 13, or for a disabled dependent"),
    ("providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19",
     "No provider was the spouse, a parent of the child, a dependent, or a filer's child under 19"),
    ("no_2024_expenses_paid_in_2025", "No 2024 care costs were paid in 2025"),
    ("no_household_employee", "No provider was the filers' household employee"))
_BENEFIT_FACTS = (
    ("box_10_leaves_out_amounts_already_in_box_1_wages", "The box 10 amount entered leaves out any part already taxed in box 1"),
    ("no_2024_benefits_used_in_2025", "No benefits carried over from 2024 were used in 2025"),
    ("no_benefits_from_the_filers_own_business", "No benefits came from a filer's own business or partnership"),
    ("employer_did_not_provide_the_care_itself", "The employer didn't provide the care itself, such as a day care at work"))
_STUDENT_FACTS = (
    ("expenses_reduced_by_scholarships_and_refunds", "The costs leave out tax-free scholarships, grants and refunds"),
    ("not_deducted_or_used_for_another_benefit", "The costs are not deducted or used for a 529 plan or another benefit"),
    ("student_not_claimed_by_anyone_else", "No student is claimed on anyone else's return"),
    ("no_education_credit_denied_before", "No education credit was denied before (no Form 8862)"),
    ("filers_and_students_had_tins_by_the_due_date", "Every filer and student has an SSN or ITIN by the due date of the return"),
    ("form_1098t_received_or_not_required", "Each student has a Form 1098-T, or the school didn't have to send one"))
_SAVER_FACTS = (
    ("no_contributor_was_a_student_or_born_after_january_1_2008",
     "No filer with contributions was a full-time student in 5 months of 2025 or born after January 1, 2008"),
    ("rollovers_and_employer_contributions_left_out", "The amounts leave out rollovers and employer contributions"),
    ("all_distributions_since_2023_entered",
     "Retirement plan and IRA withdrawals since January 1, 2023 are all entered, except the kinds Form 8880 leaves out"),
    ("distributions_on_a_joint_return_came_in_years_filed_jointly", "Any spouse's withdrawals came in years with a joint return"))
_HSA_FACTS = (
    ("high_deductible_health_plan", "The coverage was a high-deductible health plan that allows an HSA"),
    ("no_other_disqualifying_coverage_or_medicare", "No Medicare or other health coverage that rules out an HSA"),
    ("contributions_made_by_april_15_2026", "All contributions were made by April 15, 2026"),
    ("no_archer_msa_or_ira_funding_distribution", "No Archer MSA, and no transfer from an IRA to the HSA"),
    ("no_rollover_or_excess_withdrawn", "No rollover between HSAs, and no extra contribution taken back out"),
    ("no_testing_period_failed_in_2025", "No HSA amount from an earlier year became taxable because coverage ended"))
_GOODS_FACTS = (
    ("clothing_and_household_items_in_good_used_condition_or_better", "Clothes and household goods were in good used condition or better"),
    ("nothing_worth_more_than_it_cost", "Nothing was worth more than it cost"),
    ("no_vehicle_boat_aircraft_securities_or_business_inventory", "No vehicle, boat, aircraft, stock or business inventory was given"),
    ("given_outright_to_public_charities", "Everything was given outright, with nothing in return, to public charities"),
    ("written_acknowledgment_for_each_gift_of_250_or_more", "There is a written receipt from the charity for each gift of $250 or more"))
_OTHER_INCOME = (("unemployment", "Unemployment pay", "Box 1 of Form 1099-G."),
                 ("taxable_state_refund", "Taxable state income tax refund", "Only the part the worksheet makes taxable."),
                 ("gambling_winnings", "Gambling winnings", "Before any losses."), ("prizes", "Prizes and awards", ""),
                 ("jury_duty_pay", "Jury duty pay", ""), ("alaska_dividends", "Alaska Permanent Fund dividends", ""))
_OTHER_FACTS = (
    ("taxable_state_refund_figured_with_the_worksheet", "Any state refund was figured with the worksheet in the Form 1040 instructions"),
    ("no_unemployment_repaid", "No 2025 unemployment pay was paid back"),
    ("jury_pay_kept", "No jury pay was handed over to an employer"))
_HIGH_FACTS = (
    ("no_railroad_pay_form_4137_or_form_8919", "No railroad retirement pay, unreported tips or uncollected social security tax on wages"),
    ("no_annuity_outside_a_retirement_plan", "No annuity income from outside a retirement plan"),
    ("no_foreign_company_or_special_nii_adjustment", "No income from a controlled foreign company, and no special adjustment on Form 8960"))
_LIMIT_FACTS = (
    ("wages_reported_to_social_security_on_time", "The wages are on W-2s sent to Social Security within 60 days of the due date"),
    ("no_aggregation_with_another_business", "The business is not combined with another one for this deduction"),
    ("not_a_cooperative_patron", "The owner is not a member of a farm cooperative"),
    ("no_publicly_traded_partnership_income", "No publicly traded partnership income"))
_MARKET_FACTS = (
    ("every_form_1095a_is_entered", "Every Form 1095-A is included, with policies for the same month added together"),
    ("covers_only_people_on_this_return", "The policies cover only people on this return"),
    ("no_one_eligible_for_other_coverage_in_these_months",
     "In these months no one covered could get Medicare, Medicaid or affordable insurance through a job"),
    ("premiums_paid_by_april_15_2026", "The filers' share of every premium was paid by April 15, 2026"),
    ("benchmark_premiums_are_right", "Column B is filled in and reflects every move or change in the family"),
    ("no_dependent_must_file_a_return", "No dependent has to file their own tax return"),
    ("everyone_lawfully_present", "Everyone covered was lawfully present in the United States"))
_ENERGY_FACTS = (
    ("main_home_at_the_address_on_this_return", "Everything was installed at the filers' main home, at the address on this return"),
    ("installed_in_2025_and_first_used_by_the_filers", "Everything was new, and its installation was finished in 2025"),
    ("should_last_five_years", "Everything should last at least 5 years"),
    ("rebates_subsidies_and_business_use_left_out", "The costs leave out utility rebates, subsidized loans and any part for business use"),
    ("no_one_outside_this_return_shared_the_cost", "No one outside this return shared the cost, and it is not a share of a condominium's or co-op's cost"),
    ("not_part_of_building_the_home", "None of it was part of building a new home"),
    ("products_qualify_with_proof_kept", "Each item meets the credit's energy standards, and the maker's certification is kept with the records"),
    ("installation_labor_left_out_of_insulation_doors_and_windows", "Insulation, door and window costs leave out installation labor"),
    ("battery_holds_at_least_3_kilowatt_hours", "Any battery entered holds at least 3 kilowatt hours"),
    ("audit_had_an_inspection_and_report_by_a_certified_auditor", "Any energy audit entered had an inspection and a written report by a certified auditor"))
_ENERGY_PRODUCTS = (("door", "Outside door"), ("window", "Window or skylight"), ("air_conditioner", "Central air conditioner"),
                    ("gas_water_heater", "Gas, propane or oil water heater"), ("furnace", "Gas, propane or oil furnace or boiler"),
                    ("heat_pump", "Heat pump"), ("heat_pump_water_heater", "Heat pump water heater"), ("biomass", "Biomass stove or boiler"))
_HOUSEHOLD_FACTS = (
    ("only_cash_wages_that_count_are_entered",
     "The wages leave out a spouse, a child under 21, a parent, anyone under 18 whose main job isn't household work, and food, lodging and transit passes"),
    ("no_employee_was_paid_over_176100", "No employee was paid more than $176,100"),
    ("wages_are_on_forms_w2", "The wages agree with the Forms W-2 and W-3 for 2025"))
_STATE_FACTS = (
    ("paid_to_one_state_only", "Unemployment contributions went to only one state"),
    ("paid_by_april_15_2026", "All the 2025 state contributions were paid by April 15, 2026"),
    ("all_federal_unemployment_wages_were_taxed_by_the_state", "The state also taxed all the wages subject to federal unemployment tax"))
_K1_FACTS = (
    ("only_the_boxes_asked_about_have_amounts",
     "No Schedule K-1 has a loss, section 179 deduction, credit or other item this form doesn't ask about"),
    ("interest_and_dividends_are_entered_on_their_own_screens", "Any interest, dividends and capital gains on them are also entered in those sections"),
    ("any_self_employment_earnings_are_not_from_farming", "None is a farm partnership"),
    ("no_publicly_traded_foreign_or_securities_trading_entity", "None is a publicly traded partnership, a foreign partnership or a business that trades securities"),
    ("no_losses_carried_over_and_no_unreimbursed_expenses", "No losses are carried over from earlier years, and no expenses the owner paid are deducted"),
    ("no_loans_to_the_corporation_and_one_block_of_stock_kept_all_year",
     "For an S corporation, the owner made no loans to it and kept the same shares all year"))
_SSN_FACT = ("ssn_valid_for_work", "Each filer who received this pay has an SSN valid for work")
_TIP_FACTS = (_SSN_FACT,
    ("listed_occupation_and_voluntary_cash_or_charged_tips", "The job is on the IRS list of tipped occupations, and customers gave the tips freely"),
    ("one_employer_and_one_occupation", "All the tips came from one job with one employer"),
    ("in_w2_box_7_with_box_5_of_176100_or_less", "The tips are in box 7 of that W-2, and its box 5 is $176,100 or less"),
    ("no_form_4137", "No tips went unreported to the employer (no Form 4137)"))
_EMPLOYER_FACTS = (_SSN_FACT, _TIP_FACTS[1],
    ("one_tipped_occupation_for_each_person", "Each person who got tips did the same kind of tipped work at every job"),
    ("in_w2_box_7_with_box_5_of_176100_or_less", "The tips are in box 7 of the Forms W-2, and box 5 of each one is $176,100 or less"),
    _TIP_FACTS[4])
_OVERTIME_FACTS = (_SSN_FACT,
    ("only_the_premium_the_fair_labor_standards_act_requires",
     "The amount is only the extra half-time pay that federal law (the Fair Labor Standards Act) requires"),
    ("included_in_w2_box_1", "The overtime pay is in box 1 of a W-2"))
_CAR_FACTS = (
    ("loan_after_2024_secured_by_a_first_lien", "Each loan was made after December 31, 2024 and is secured by a first lien on the vehicle"),
    ("bought_new_for_personal_use_not_leased", "Each vehicle was bought new for personal use, not leased"),
    ("final_assembly_in_the_united_states", "Each vehicle had its final assembly in the United States"),
    ("passenger_vehicle_under_14000_pounds", "Each is a car, minivan, van, SUV, pickup or motorcycle rated under 14,000 pounds"),
    ("lender_not_related", "No lender is related to a filer"),
    ("interest_not_deducted_elsewhere", "None of the interest is deducted on another schedule"))
_CONFIRM = (("other_income", "Is there any other income this form doesn't ask about?"),
            ("other_adjustments_or_credits", "Are there adjustments or credits this form didn't ask about?"),
            ("dependent_care_or_employer_hsa", "Are there dependent care benefits, or HSA contributions not entered above?"),
            ("deceased", "Did a filer die?"),
            ("nonresident_or_dual_status_alien", "Was a filer a nonresident or dual-status alien?"),
            ("main_home_outside_us", "Was the main home outside the United States for half of 2025 or more?"))
_BOXES = (("A", "A: short-term, 1099-B, cost reported"), ("B", "B: short-term, 1099-B, cost not reported"),
          ("C", "C: short-term, no 1099-B"), ("D", "D: long-term, 1099-B, cost reported"),
          ("E", "E: long-term, 1099-B, cost not reported"), ("F", "F: long-term, no 1099-B"),
          ("G", "G: digital asset, short-term, 1099-DA, cost reported"), ("H", "H: digital asset, short-term, 1099-DA, cost not reported"),
          ("I", "I: digital asset, short-term, no form"), ("J", "J: digital asset, long-term, 1099-DA, cost reported"),
          ("K", "K: digital asset, long-term, 1099-DA, cost not reported"), ("L", "L: digital asset, long-term, no form"))
_PAYER = [_f("name", "Payer"), _money("amount", "Amount", optional=False)]


def _age(who, name, when=()):
    return [_ask(f"age_blind.{who}.born_before_1961_01_02", f"{name}: born before January 2, 1961?", when=when),
            _ask(f"age_blind.{who}.blind", f"{name}: blind?", when=when),
            _ask(f"age_blind.{who}.ssn_valid_for_work", f"{name}: SSN valid for work?", when=when)]


_EXCEPTIONS = (("none", "None"), ("01", "01 Left the job at 55 or older"), ("02", "02 Equal payments for life"), ("03", "03 Disability"),
               ("04", "04 Death of the owner"), ("05", "05 Medical costs over 7.5% of income"), ("06", "06 Divorce order"),
               ("07", "07 Health insurance while unemployed"), ("08", "08 College costs"), ("09", "09 First home"), ("10", "10 IRS levy"),
               ("11", "11 Reservist on active duty"), ("12", "12 Wrong code; was 59½ or older"), ("20", "20 Terminal illness"))


def _withdrawn(who, label, when=()):
    path = f"early_withdrawals.{who}."
    return [_money(path + "amount", f"{label}: taxable amount taken out early", "Enter 0 for none." if when else
                   "Also part of the taxable IRA or pension amount above. Enter 0 for none.", optional=False, when=when),
            _money(path + "excepted", f"{label}: part with an exception to the 10% tax", "Enter 0 for none.", optional=False, when=when),
            _f(path + "exception", f"{label}: reason for the exception", "choice", choices=_EXCEPTIONS, when=when,
               help="Numbers from the Form 5329 instructions. 01 and 06 are not for IRAs; 07, 08 and 09 are only for IRAs." if not when else "")]


def _trade(b):
    """The first questions about a business, at paths that begin with `b`."""
    same, car = b + "same_address", ((b + "has_vehicle", "yes"),)
    goods = ((b + "has_inventory", "yes"),)
    return [
        _f(b + "owner", "Owner", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))),
        _f(b + "profession", "Business or profession"),
        _f(b + "code", "Business code", help="Six digits from the Schedule C instructions."),
        _f(b + "name", "Business name", optional=True), _f(b + "ein", "Employer ID number (EIN)", optional=True),
        _ask(same, "Is the business address the same as on the return?"),
        _f(b + "address.street", "Business street address", when=((same, "no"),)),
        _f(b + "address.city_state_zip", "Business city, state and ZIP code", when=((same, "no"),)),
        _f(b + "accounting_method", "Accounting method", "choice", choices=(("cash", "Cash"), ("accrual", "Accrual"))),
        _ask(b + "started_in_2025", "Did the business start in 2025?"),
        _ask(b + "made_1099_payments", "Did it make payments that need a Form 1099?"),
        _ask(b + "will_file_1099s", "Were or will those Forms 1099 be filed?", when=((b + "made_1099_payments", "yes"),)),
        _money(b + "gross_receipts", "Gross receipts", optional=False),
        _money(b + "returns", "Returns and allowances", "Enter 0 for none.", optional=False),
        _money(b + "social_security_wages", "Owner's W-2 social security wages (boxes 3 and 7)", "Enter 0 without a W-2.",
               optional=False),
        *(_money(f"{b}expenses.{line}", f"Line {line}: {label}",
                 "After the 50% limit." if line == "24b" else "") for line, label in _EXPENSES),
        _ask(b + "has_inventory", "Does the business sell goods it buys or makes (inventory)?"),
        _f(b + "inventory.method", "How the closing inventory is valued", "choice", when=goods,
           choices=(("cost", "Cost"), ("lower", "Lower of cost or market"))),
        *(_f(f"{b}inventory.{name}", label, "money", help=note, when=goods) for name, label, note in (
            ("beginning", "Inventory on January 1, 2025", "Enter 0 for none."),
            ("purchases", "Goods bought in 2025", "Leave out anything taken for personal use. Enter 0 for none."),
            ("labor", "Labor to make the goods", "Leave out pay to the owner and wages on line 26. Enter 0 for none."),
            ("materials", "Materials and supplies for the goods", "Enter 0 for none."),
            ("other_costs", "Other costs of the goods", "Such as freight in. Enter 0 for none."),
            ("ending", "Inventory on December 31, 2025", "Enter 0 for none."))),
        _fact(b + "inventory.facts.beginning_inventory_agrees_with_last_years_closing", "The January 1 inventory is the same as last year's closing inventory", when=goods),
        _fact(b + "inventory.facts.no_change_in_how_inventory_is_counted_or_valued", "How inventory is counted and valued didn't change in 2025", when=goods),
        _ask(b + "has_vehicle", "Are there car and truck expenses on line 9?"),
        _f(b + "vehicle.placed_in_service", "Vehicle first used for business", "date", when=car),
        _f(b + "vehicle.business_miles", "Business miles in 2025", "whole", when=car),
        _f(b + "vehicle.commuting_miles", "Commuting miles in 2025", "whole", when=car),
        _f(b + "vehicle.other_miles", "Other miles in 2025", "whole", when=car),
        _ask(b + "vehicle.available_off_duty", "Available for personal use off duty?", when=car),
        _ask(b + "vehicle.another_vehicle", "Is another vehicle available for personal use?", when=car),
        _ask(b + "vehicle.evidence_is_written", "Is the evidence for the miles in writing?", when=car)]


def _loss(b, what="business"):
    return _ask(b + "loss_all_at_risk", f"If there is a loss, is all the money put into the {what} at risk?",
             "Leave blank if there is no loss.", optional=True)


def _trade_facts(b):
    return [
        _fact(b + "facts.materially_participated", "The owner took an active part (material participation)"),
        _fact(b + "facts.not_a_statutory_employee", "Not a statutory employee"),
        _fact(b + "facts.income_is_qualified_business_income", "All the profit is qualified business income"),
        _fact(b + "facts.no_qbi_loss_carried_forward", "No qualified business loss carried over from 2024")]


def _farm():
    """Schedule F questions."""
    f = "farm."
    return _screen("Farm (Schedule F)", [
        _f(f + "owner", "Owner", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))),
        _f(f + "activity", "Main crop or activity", help="Such as corn, dairy or cattle."),
        _f(f + "code", "Activity code", help="The six digits in Schedule F Part IV."),
        _f(f + "ein", "Employer ID number", optional=True, help="Leave blank without one."),
        _ask(f + "made_1099_payments", "Did the farm make payments that need a Form 1099?"),
        _ask(f + "will_file_1099s", "Were or will those Forms 1099 be filed?", when=((f + "made_1099_payments", "yes"),)),
        *(_money(f"{f}income.{line}", f"{individual_farm.INCOME_LABELS[line]} (line {line})") for line in individual_farm.INCOME),
        *(_money(f"{f}expenses.{line}", f"{individual_farm.EXPENSE_LABELS[line]} (line {line})") for line in individual_farm.expense_lines(2025)),
        _money(f + "social_security_wages", "Owner's W-2 social security wages (boxes 3 and 7)", "Enter 0 for none.", optional=False),
        _loss(f, "farm"),
        *(_fact(f"{f}facts.{name}", label) for name, label in zip(individual_farm.FACTS, individual_farm.FACT_LABELS))],
        gate=_ask("gate.farm", "Is there a farm?", "A farm on the cash method. It can't be combined with a business or a Schedule K-1, and "
                  "car and truck costs, depreciation and conservation costs are not taken."),
        tables=[_other_expenses(f, individual_farm.ROWS)])


def _farm_rental():
    """Form 4835 questions."""
    f, kit = "farm_rental.", individual_farm_rental
    return _screen("Farm land rented for a share of the crops (Form 4835)", [
        _ask(f + "actively_participated", "Did a filer take part in decisions about the farm?",
             "Such as approving the tenant or the repairs. Answer no if the filers owned less than 10% at any time in the year."),
        _f(f + "ein", "Employer ID number", optional=True, help="Leave blank without one."),
        *(_money(f"{f}income.{line}", f"{label} (line {line})") for line, label in kit.INCOME_LABELS.items()),
        *(_money(f"{f}expenses.{line}", f"{kit.EXPENSE_LABELS[line]} (line {line})") for line in kit.expense_lines(2025)),
        *(_fact(f"{f}facts.{name}", label) for name, label in zip(kit.FACTS, kit.FACT_LABELS))],
        gate=_ask("gate.farm_rental", "Was farm land rented out for a share of the crops or livestock?",
                  "Only with a profit. Land rented for cash goes under rentals. It can't be combined with rentals or a Schedule K-1."),
        tables=[_other_expenses(f, kit.ROWS)])


def _other_expenses(b, most=9):
    return _table(b + "other_expenses", "Other expense", "Add another expense", most,
                       [_f("name", "Expense"), _money("amount", "Amount", optional=False)], optional=True)


def screens():
    c = "second_business."
    b, g, e, r, a = "business.", "capital_gains.", "earned_income_credit.", "retirement.", "itemized."
    j = "adjustments."
    sep, health, help_ = ((SEP, "yes"),), ((HEALTH, "yes"),), ((BENEFITS, "yes"),)
    v = "depreciation.vehicle."
    newer, older = ((DRIVES, "2025"),), ((DRIVES, "before"),)
    driven = newer + older
    staffed = (("household.paid_1000_in_a_quarter", "yes"),)
    steady = (("marketplace.same_every_month", "yes"),)
    same, changed = ((("hsa.same_coverage_all_year", answer),) for answer in ("yes", "no"))
    d, periods = "depreciation.", [(n, f"{n} years") for n in YEARS]
    h, x = b + "home_office.", b + "home_expenses."
    simple, actual = ((HOME_METHOD, "simplified"),), ((HOME_METHOD, "actual"),)
    return [
        _screen("Filers and address", [
            _f("filing_status", "Filing status", "choice",
               choices=(("single", "Single"), ("mfj", "Married filing jointly"), ("hoh", "Head of household"),
                        ("mfs", "Married filing separately"), ("qss", "Qualifying surviving spouse"))),
            *_person("taxpayer", "Taxpayer"), *_person("spouse", "Spouse", JOINT),
            _f("address.street", "Street address"), _f("address.apt", "Apartment number", optional=True),
            _f("address.city", "City"), _f("address.state", "State", help="Two letters."), _f("address.zip", "ZIP code"),
            _ask("digital_assets", "Did a filer receive, sell or exchange digital assets in 2025?")]),
        _screen("Married filing separately", [
            _f("separate.first", "Spouse's first name"), _f("separate.last", "Spouse's last name"), _f("separate.ssn", "Spouse's SSN"),
            _ask("separate.spouse_itemizes", "Does the spouse itemize deductions?", "If so, this filer must itemize too."),
            _ask("separate.lived_apart_all_year", "Did the spouses live apart all of 2025?"),
            _ask("separate.lived_apart_last_six_months", "Did they live apart for the last 6 months of 2025?"),
            _fact("separate.facts.no_community_property_state_in_2025",
                  "Neither spouse lived in AZ, CA, ID, LA, NV, NM, TX, WA or WI in 2025 (community property states)"),
            _fact("separate.facts.spouse_has_an_ssn", "The spouse has an SSN")], when=(("filing_status", "mfs"),)),
        _screen("Surviving spouse", [
            _fact("surviving_spouse.spouse_died_in_2023_or_2024", "The spouse died in 2023 or 2024"),
            _fact("surviving_spouse.not_remarried_by_december_31_2025", "The filer had not remarried by December 31, 2025"),
            _fact("surviving_spouse.could_have_filed_jointly_in_the_year_of_death", "They could have filed a joint return for the year of death"),
            _fact("surviving_spouse.child_or_stepchild_not_foster_lived_with_the_filer_all_year",
                  "The filer's child or stepchild, not a foster child, lived with them all of 2025"),
            _fact("surviving_spouse.paid_over_half_of_home_costs", "The filer paid over half the cost of keeping up the home")],
            when=(("filing_status", "qss"),)),
        _screen("Wages, interest and payments", [
            _money("income.wages", "Wages (W-2 box 1)"),
            _money("income.medicare_wages", "Medicare wages (W-2 box 5)", "Enter 0 without a W-2.", optional=False),
            _money("income.interest", "Taxable interest"), _money("income.dividends", "Ordinary dividends"),
            _money("income.qualified_dividends", "Qualified dividends", "Part of the ordinary dividends."),
            _money("income.section_199a_dividends", "Section 199A dividends (1099-DIV box 5)",
                   "Part of the ordinary dividends, usually from real estate funds. Count only shares held more than 45 days."),
            _money("payments.w2_withholding", "Federal tax withheld on W-2s"),
            _money("payments.form1099_withholding", "Federal tax withheld on 1099s"),
            _money("payments.estimated_payments", "2025 estimated tax payments"),
            _money("extension_payment", "Paid with a request for more time to file", "With Form 4868. It goes on Schedule 3 line 10.")]),
        _screen("Tips not reported to an employer (Form 4137)", [
            *(_money(f"unreported_tips.{who}.{name}", f"{title}: {label}", help, optional=False, when=when)
              for who, title, when in (("taxpayer", "Taxpayer", ()), ("spouse", "Spouse", JOINT))
              for name, label, help in (("under_20_in_a_month", "unreported tips from months with under $20 of tips", "For one employer in one month. Enter 0 for none."),
                                        ("social_security_wages", "W-2 social security wages and tips (boxes 3 and 7)", "Add up every W-2. Enter 0 for none."))),
            *(_fact(f"unreported_tips.facts.{name}", label) for name, label in zip(individual_unreported_tips.FACTS, individual_unreported_tips.FACT_LABELS))],
            gate=_ask("gate.unreported_tips", "Were there tips an employer wasn't told about, or allocated tips in box 8 of a W-2?",
                      "They are income, and owe social security and Medicare tax. The IRS can add a penalty, which isn't figured here."),
            tables=[_table("unreported_tips.employers", "Employer", "Add an employer", 10, [
                _f("who", "Whose job", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))), _f("employer", "Employer's name"),
                _f("ein", "Employer's ID number", help="Box b of the W-2."),
                _money("received", "All tips received there in 2025", "Count the unreported ones too.", optional=False),
                _money("reported", "Tips reported to that employer", "Enter 0 for none.", optional=False)])]),
        _screen("Wages with no social security tax withheld (Form 8919)", [
            *(_money(f"uncollected_tax_wages.social_security_wages.{who}", f"{title}: W-2 social security wages and tips (boxes 3 and 7)",
                     "Add up every W-2. Enter 0 for none.", optional=False, when=when)
              for who, title, when in (("taxpayer", "Taxpayer", ()), ("spouse", "Spouse", JOINT))),
            *(_fact(f"uncollected_tax_wages.facts.{name}", label) for name, label in zip(individual_uncollected.FACTS, individual_uncollected.FACT_LABELS))],
            gate=_ask("gate.uncollected", "Did a firm treat a filer as a contractor when they were really an employee?",
                      "Only with an IRS letter, a Form SS-8, or both a W-2 and a Form 1099 from the same firm."),
            tables=[_table("uncollected_tax_wages.firms", "Firm", "Add a firm", 10, [
                _f("who", "Who worked there", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))), _f("firm", "Firm's name", help="As on the Form 1099."),
                _f("ein", "Firm's ID number"), _f("reason", "Reason", "choice", choices=individual_uncollected.REASONS),
                _f("letter_date", "Date of the IRS letter", "date", optional=True, help="Only for reasons A and C."),
                _ask("form_1099", "Did the firm send a Form 1099-NEC or 1099-MISC?"),
                _money("wages", "Pay that is not on a W-2", optional=False)])]),
        _screen("Too much social security tax withheld", [
            _fact("excess_social_security.facts.no_railroad_retirement_tax_withheld", "No railroad retirement tax was withheld")],
            gate=_ask("gate.excess_social_security", "Did one person have two or more employers that withheld over $10,918.20 of social security tax in all?",
                      "Add box 4 of that person's Forms W-2. Count each spouse alone."),
            tables=[_table("excess_social_security.employers", "Employer", "Add an employer", 10, [
                _f("who", "Whose job", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))), _f("employer", "Employer's name"),
                _money("withheld", "Social security tax withheld", "Box 4 of the W-2.", optional=False)])]),
        _screen("Foreign tax credit", [
            _money("foreign_tax.tax_paid", "Foreign tax paid", "Box 7 of Form 1099-DIV and box 6 of Form 1099-INT, in U.S. dollars.", optional=False),
            _fact("foreign_tax.facts.all_on_forms_1099_int_and_1099_div", "All the foreign income and tax is on Forms 1099-DIV and 1099-INT"),
            _fact("foreign_tax.facts.no_other_foreign_income", "There is no other foreign income, such as wages, rent or business income"),
            _fact("foreign_tax.facts.shares_held_at_least_16_days",
                  "The shares were held at least 16 days around each dividend date (longer for some preferred stock)"),
            _fact("foreign_tax.facts.owed_to_a_country_the_credit_allows",
                  "The tax was legally owed, can't be refunded, and was not paid to a sanctioned country"),
            _fact("foreign_tax.facts.not_deducted_on_schedule_a", "None of it is deducted on Schedule A")],
            gate=_ask("gate.foreign_tax", "Claim a credit for foreign tax paid on interest or dividends?",
                      "Up to $300, or $600 on a joint return. More needs Form 1116, which Taxora can't print here.")),
        _screen("Foreign accounts (Schedule B, Part III)", [
            _ask("foreign_accounts.fbar_required", "Must a foreign account report (FinCEN Form 114) be filed?",
                 "Yes when all the accounts together were over $10,000 at any time in 2025, with a few exceptions. It is filed online with "
                 "FinCEN, not with this return."),
            _f("foreign_accounts.countries", "Countries where the accounts are", when=(("foreign_accounts.fbar_required", "yes"),),
               help="Separate them with commas."),
            _fact("foreign_accounts.facts.no_foreign_trust_distribution_or_transfer", "No money from, or transfer to, a foreign trust"),
            _fact("foreign_accounts.facts.under_the_form_8938_limits",
                  "Foreign assets were $50,000 or less on December 31 and never over $75,000 (on a joint return, $100,000 and $150,000)"),
            _fact("foreign_accounts.facts.all_foreign_income_is_entered", "The income from these accounts is entered on this return")],
            gate=_ask("confirm.foreign_accounts", "Was there a foreign bank or investment account, or a foreign trust?",
                      "Include an account a filer could sign for.")),
        _screen("Schedule B", [_ask("foreign_trust", "Was there a distribution from, or a transfer to, a foreign trust?")],
                gate=_ask("gate.schedule_b", "List the payers on Schedule B?",
                          "Needed when interest or ordinary dividends are over $1,500."),
                tables=[_table("interest_payers", "Interest", "Add an interest payer", 14, _PAYER, optional=True),
                        _table("dividend_payers", "Dividends", "Add a dividend payer", 15, _PAYER, optional=True)]),
        _screen("A child's interest and dividends (Form 8814)", [
            *(_fact(f"child_income.facts.{name}", label) for name, label in zip(individual_child_election.FACTS, individual_child_election.FACT_LABELS))],
            gate=_ask("gate.child_income", "Report a child's interest and dividends on this return?",
                      "Instead of the child filing a return. It can cost more tax than the child's own return."),
            tables=[_table("child_income.children", "Child", "Add a child", individual_child_election.CHILDREN, [
                _f("name", "Child's full name"), _f("ssn", "Child's SSN"), _money("interest", "Taxable interest", "Enter 0 for none.", optional=False),
                _money("ordinary_dividends", "Ordinary dividends", "Form 1099-DIV, box 1a. Enter 0 for none.", optional=False),
                _money("qualified_dividends", "Qualified dividends", "Box 1b, part of box 1a. Enter 0 for none.", optional=False),
                _money("capital_gain_distributions", "Capital gain distributions", "Box 2a. Enter 0 for none.", optional=False)])]),
        _screen("Other income (Schedule 1)", [
            *(_money("other_income." + name, label, note) for name, label, note in _OTHER_INCOME),
            *(_fact("other_income.facts." + name, label) for name, label in _OTHER_FACTS)],
            gate=_ask("gate.other_income", "Was there unemployment pay, a state tax refund, winnings or a prize?")),
        _screen("Tax-exempt interest", [
            _money("tax_exempt.interest", "Tax-exempt interest", "Box 8 of Form 1099-INT and box 12 of Form 1099-DIV.", optional=False),
            _fact("tax_exempt.facts.none_from_private_activity_bonds", "None came from private activity bonds")],
            gate=_ask("confirm.tax_exempt_interest", "Is there tax-exempt interest?")),
        _screen("Household employees (Schedule H)", [
            _f("household.employer", "Employer", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))),
            _f("household.ein", "Employer ID number (EIN)", help="Such as 12-3456789. An SSN can't be used."),
            _ask("household.paid_one_employee_2800", "Was any one employee paid $2,800 or more in cash in 2025?"),
            _money("household.wages", "Cash wages of everyone paid $2,800 or more", "All their 2025 wages, added up.", optional=False,
                   when=(("household.paid_one_employee_2800", "yes"),)),
            _money("household.income_tax_withheld", "Federal income tax withheld from employees", "Enter 0 for none.", optional=False),
            _ask("household.paid_1000_in_a_quarter", "Did cash wages to all employees reach $1,000 in any quarter of 2024 or 2025?"),
            _f("household.unemployment.state", "State where unemployment contributions were paid", help="Two letters.", when=staffed),
            _money("household.unemployment.contributions", "Contributions paid to the state unemployment fund",
                   "Enter 0 only if the state gave a 0% rate.", optional=False, when=staffed),
            _money("household.unemployment.federal_unemployment_wages", "Wages subject to federal unemployment tax",
                   "The first $7,000 paid to each employee in 2025.", optional=False, when=staffed),
            *(_fact("household.unemployment.facts." + name, label, when=staffed) for name, label in _STATE_FACTS),
            *(_fact("household.facts." + name, label) for name, label in _HOUSEHOLD_FACTS)],
            gate=_ask("confirm.household_employment", "Did a filer pay a household employee, such as a nanny or housekeeper?")),
        _screen("Claimed by someone else", [
            _ask("claimed_by_another.form_8615_not_needed", "Is Form 8615 (tax on a child's investment income) ruled out?",
                 "Matters only when more than $2,700 of the income isn't from work. It is ruled out at 24 or older, at 19 or "
                 "older when not a full-time student, at 18 or older when the filer's own work paid over half of their support, and when both parents have died."),
            _ask(KIDDIE, "Print Form 8615 with a parent's figures?",
                 "Needed when the form isn't ruled out and more than $2,700 of the income isn't from work."),
            *_KIDDIE_FIELDS],
            gate=_ask("confirm.claimed_as_dependent", "Can someone else claim a filer as a dependent?", "Such as a parent of a student. Only for a single filer.")),
        _screen("IRS identity PIN", [
            _f("identity_pins.taxpayer", "Taxpayer's PIN", optional=True, help="The six digits in IRS notice CP01A or the IRS online account."),
            _f("identity_pins.spouse", "Spouse's PIN", optional=True, when=JOINT)],
            gate=_ask("confirm.identity_protection_pin", "Does a filer have an IRS identity protection PIN?")),
        _screen("Dependents", gate=_ask("confirm.has_dependents", "Are there dependents?"), tables=[
            _table("dependents", "Dependent", "Add a dependent", MOST_DEPENDENTS, [
                _f("first", "First name"), _f("last", "Last name"), _f("ssn", "SSN"),
                _f("relationship", "Relationship", help="Such as daughter, son or niece."),
                _f("birth_date", "Birth date", "date"),
                _ask("qualifying_child", "A qualifying child (not a qualifying relative)?"),
                _ask("lived_with_you", "Lived with the filer more than half of 2025?"),
                _ask("lived_in_us", "And in the United States?"),
                _ask("form_8332", "If the child lived with the other parent, is there a signed Form 8332 for 2025?",
                     "Only for a child of divorced or separated parents who lived mainly with the other parent. Attach the form to the return. "
                     "Otherwise leave this blank.", optional=True),
                _ask("student", "Full-time student?"),
                _ask("disabled", "Permanently and totally disabled?"),
                _ask("us_citizen_national_or_resident", "U.S. citizen, national or resident?"),
                _ask("ssn_valid_for_work", "SSN valid for work?"),
                _f(MONTHS, "Months lived with the filer in the United States", "whole", when=(("gate.eic", "yes"),),
                   help="For the earned income credit. Enter 7 for just over half the year, 12 for a child born in 2025.")])]),
        _screen("Children the other parent claims", gate=_ask(
            "gate.released", "Did a child live mainly with a filer, but the other parent claims the child?",
            "For divorced or separated parents, when the filer signed Form 8332. The child can still count for head of household and the "
            "earned income credit. Don't list the child as a dependent."), tables=[
            _table("released_children", "Child", "Add a child", 3, [
                _f("first", "First name"), _f("last", "Last name"), _f("ssn", "SSN"),
                _f("relationship", "Relationship", help="Son, daughter or stepchild."),
                _f("birth_date", "Birth date", "date"),
                _f("months_lived_with_you", "Months lived with the filer in the United States", "whole",
                   help="Enter 7 for just over half the year, 12 for a child born in 2025."),
                _ask("student", "Full-time student?"), _ask("disabled", "Permanently and totally disabled?"),
                _ask("ssn_valid_for_work", "SSN valid for work?"),
                _fact("unmarried", "Unmarried on December 31, 2025"),
                _fact("lived_with_you_in_us_over_half_of_2025", "Lived with the filer in the United States more than half of 2025"),
                _fact("form_8332_signed_for_2025", "The filer signed Form 8332 for 2025")])]),
        _screen("Head of household through a parent or relative", [
            _f("home_person.kind", "Who is it?", "choice",
               choices=(("parent", "The filer's mother or father"), ("relative", "Another relative who lived with the filer"))),
            _f("home_person.dependent", "Which dependent", "choice", choices=_DEPENDENTS),
            _fact("home_person.facts.filers_own_parent", "This is the filer's own mother or father", when=_BY_PARENT),
            _fact("home_person.facts.paid_over_half_of_the_parents_main_home_all_year",
                  "The filer paid over half the cost of the parent's main home for all of 2025", when=_BY_PARENT),
            _fact("home_person.facts.related_by_blood_marriage_or_adoption_closely_enough",
                  "Related as a child, grandchild, brother, sister, grandparent, aunt, uncle, niece, nephew, in-law, step-parent or step-sibling (not a cousin)",
                  when=_BY_RELATIVE),
            _fact("home_person.facts.not_claimed_under_a_multiple_support_agreement", "Not claimed under a multiple support agreement")],
            gate=_ask("gate.home_person", "Is the filer head of household through a parent or another relative?",
                      "Answer No when a qualifying child lived with the filer. The person must be a dependent on this return."), when=HOH),
        _screen("Payroll tax withheld", [
            _money("payroll_taxes_withheld.social_security", "Social security tax withheld (W-2 box 4)", "Add up every W-2.", optional=False),
            _money("payroll_taxes_withheld.medicare", "Medicare tax withheld (W-2 box 6)", "Add up every W-2.", optional=False),
            _fact("payroll_taxes_withheld.facts.no_additional_medicare_tax_withheld_or_owed", "No Additional Medicare Tax was withheld or is owed"),
            _fact("payroll_taxes_withheld.facts.no_railroad_retirement_tax", "No railroad retirement (RRTA) tax was withheld"),
            _fact("payroll_taxes_withheld.facts.no_social_security_withheld_over_the_yearly_limit",
                  "No filer had more than $10,918.20 of social security tax withheld")],
            gate=_ask("gate.payroll_withheld", "Enter the payroll tax withheld from wages?",
                      "Needed for the child tax credit with three or more children and little earned income. Taxora tells you when."),
            when=(("confirm.has_dependents", "yes"),)),
        _screen("Credit and head of household questions", [
            _f("shared.form_8867", "Paid preparer's Form 8867", "choice",
               choices=(("not a paid preparer", "Not a paid preparer"), ("prepared by hand", "Prepared by hand"))),
            _ask("shared.ssns", "Does every filer have an SSN valid for work?"),
            _fact("shared.no_8862", "No child, dependent or earned income credit was denied before (no Form 8862)"),
            _fact("claims.unmarried_on_dec_31", "Unmarried on December 31, 2025", when=HOH),
            _fact("claims.paid_over_half_of_home_costs", "Paid over half the cost of keeping up the home", when=HOH)],
            when=(("confirm.has_dependents", "yes"), ("filing_status", "hoh"), ("gate.eic", "yes"))),
        _screen("Age 65 or over, or blind", [*_age("taxpayer", "Taxpayer"), *_age("spouse", "Spouse", JOINT)],
                gate=_ask("confirm.age_65_or_blind", "Is a filer 65 or over, or blind?")),
        _screen("IRA, pension and social security", [
            _money(r + "ira.gross", "IRA distributions, total", "Include money rolled over, converted or given to charity."), _money(r + "ira.taxable", "IRA distributions, taxable part"),
            _money(r + "pension.gross", "Pensions and annuities, total"),
            _money(r + "pension.taxable", "Pensions and annuities, taxable part"),
            _money(r + "social_security", "Social security benefits (box 5)", "Taxora figures the taxable part."),
            _fact(r + "facts.taxable_amounts_confirmed", "The taxable amounts above are checked"),
            _fact(r + "facts.no_lump_sum_election", "No lump-sum election for social security"),
            _fact(r + "facts.no_disability_pension_before_retirement_age", "No disability pension before retirement age")],
            gate=_ask("gate.retirement", "Is there IRA, pension or social security income?")),
        _screen("Rollovers", [
            _money("rollovers.ira", "IRA money rolled over", "Enter 0 for none. Count it in the IRA total above, not the taxable part.", optional=False),
            _money("rollovers.pension", "Pension or work plan money rolled over", "Enter 0 for none. Count it in the pension total above, not the taxable part.", optional=False),
            _fact("rollovers.facts.moved_directly_or_within_60_days", "The money went straight to the new account, or was put in within 60 days"),
            _fact("rollovers.facts.no_more_than_one_ira_to_ira_rollover_by_hand_in_12_months",
                  "No filer had more than one IRA-to-IRA rollover in 12 months, not counting transfers straight to the new account"),
            _fact("rollovers.facts.nothing_moved_to_a_roth_account_from_another_kind", "None of it went from a traditional account to a Roth account")],
            gate=_ask("gate.rollovers", "Was IRA or pension money rolled over to another account?"), when=(("gate.retirement", "yes"),)),
        _screen("IRA gifts to charity", [
            _money("charitable_ira_gifts.taxpayer", "Taxpayer's gifts paid straight from an IRA", "Enter 0 for none. Count them in the IRA total above, not the taxable part.", optional=False),
            _money("charitable_ira_gifts.spouse", "Spouse's gifts paid straight from an IRA", "Enter 0 for none.", optional=False, when=JOINT),
            _fact("charitable_ira_gifts.facts.each_giver_was_70_and_a_half_on_the_day_of_each_gift", "Each giver was at least 70½ on the day of each gift"),
            _fact("charitable_ira_gifts.facts.paid_by_the_ira_directly_to_public_charities_with_receipts",
                  "The IRA paid public charities directly, and there is a receipt for each gift"),
            _fact("charitable_ira_gifts.facts.no_ira_deduction_ever_taken_for_a_year_the_giver_was_70_and_a_half",
                  "No giver has deducted an IRA contribution made at 70½ or older"),
            _fact("charitable_ira_gifts.facts.not_also_deducted_on_schedule_a", "The gifts are not also in the charity gifts on Schedule A"),
            _fact("charitable_ira_gifts.facts.not_from_an_active_sep_or_simple_ira", "None came from a SEP or SIMPLE IRA that still gets employer contributions")],
            gate=_ask("gate.ira_gifts", "Did an IRA pay a charity directly (a qualified charitable distribution)?"), when=(("gate.retirement", "yes"),)),
        _screen("Retired public safety officer", [
            _money("public_safety_premiums.amount", "Health or long-term care premiums paid with the pension", "Up to $3,000. Leave it out of the taxable pension above.", optional=False),
            _fact("public_safety_premiums.facts.retired_public_safety_officer_because_of_age_or_disability",
                  "The officer retired because of disability or reaching normal retirement age"),
            _fact("public_safety_premiums.facts.premiums_for_the_officer_spouse_or_dependents", "The premiums cover the officer, the spouse or dependents"),
            _fact("public_safety_premiums.facts.plan_is_from_the_officers_former_agency", "The pension is from the agency the officer retired from"),
            _fact("public_safety_premiums.facts.premiums_not_also_deducted", "The premiums are not also deducted as medical costs")],
            gate=_ask("gate.officer", "Is a filer a retired police officer, firefighter, chaplain or rescue worker whose pension pays health premiums?"),
            when=(("gate.retirement", "yes"),)),
        _screen("IRA basis and Roth conversions (Form 8606)", [
            *_basis("taxpayer", "Taxpayer"), *_basis("spouse", "Spouse", JOINT),
            *(_fact("ira_basis.facts." + name, label) for name, label in _BASIS_FACTS)],
            gate=_ask("gate.ira_basis", "Were there IRA contributions without a deduction, a Roth conversion, or a Roth withdrawal?",
                      "Also answer Yes when an earlier Form 8606 shows basis and money was taken out in 2025. The IRA total above must "
                      "include conversions and Roth withdrawals.")),
        _screen("Money taken out before age 59½ (Form 5329)", [
            *_withdrawn("taxpayer", "Taxpayer"), *_withdrawn("spouse", "Spouse", JOINT),
            _ask("early_withdrawals.code_1_on_every_1099r", "Does box 7 of every one of these Forms 1099-R show code 1?"),
            _fact("early_withdrawals.facts.no_simple_ira_in_its_first_two_years", "None came from a SIMPLE IRA in its first two years"),
            _fact("early_withdrawals.facts.no_roth_or_modified_endowment_distribution", "None came from a Roth account or a modified endowment contract"),
            _fact("early_withdrawals.facts.no_disaster_distribution_or_repayment", "None was a disaster withdrawal or was paid back")],
            gate=_ask("gate.early", "Was IRA or pension money taken out before age 59½?",
                      "Code 1 in box 7 of Form 1099-R usually means this.")),
        _screen("Business (Schedule C)", [
            *_trade(b),
            _f(HOME_METHOD, "Home office deduction", "choice", choices=(
                ("none", "None"), ("simplified", "Simplified: $5 a square foot, up to 300"),
                ("actual", "Actual expenses (Form 8829)"))),
            *_home(h, simple, (_f(h + "months_used", "Months used for business in 2025", "whole", when=simple,
                                  help="Count only months with 15 or more days of use."),)),
            _fact(h + "facts.same_area_every_month_used", "The space was the same size in every month it was used", when=simple),
            *_home(x, actual, (
                _f(x + "first_used", "Home first used for the business", "date", when=actual),
                _ask(x + "owns_home", "Does the owner own the home?", when=actual),
                _f(x + "home_basis", "Home's cost, or its value when first used if lower", "money", when=actual,
                   help="Include the land. Enter 0 for a rented home."),
                _f(x + "land_value", "Land included in that amount", "money", when=actual, help="Enter 0 for a rented home."),
                *(_money(f"{x}indirect.{line}", f"Whole home: {label}", "Only for the months of business use.", when=actual)
                  for line, label in _HOME_COSTS),
                *(_money(f"{x}direct.{line}", f"Office only: {label}", when=actual)
                  for line, label in _HOME_COSTS if line in individual_home.DIRECT),
                _f(x + "carryover_operating", "Operating expenses carried over from 2024", "money", when=actual,
                   help="2024 Form 8829 line 43. Enter 0 for none."),
                _f(x + "carryover_depreciation", "Depreciation carried over from 2024", "money", when=actual,
                   help="2024 Form 8829 line 44. Enter 0 for none."))),
            _fact(x + "facts.used_through_the_end_of_2025", "The space was still used for business at the end of 2025", when=actual),
            _fact(x + "facts.no_casualty_loss_or_home_improvement", "No casualty loss and no improvement to the home", when=actual),
            _fact(x + "facts.mortgage_only_to_buy_build_or_improve",
                  "Any mortgage was only to buy, build or improve the home", when=actual),
            _loss(b),
            _ask(SEP, "Deduct the owner's own SEP contribution?"),
            _f(b + "sep.contribution", "SEP contribution for 2025", "money", when=sep),
            _fact(b + "sep.facts.plan_allows_twenty_five_percent", "The SEP plan allows contributions of 25% of pay", when=sep),
            _fact(b + "sep.facts.no_employees_in_the_plan_and_no_other_plan", "No employees in the SEP, and no other plan for the business", when=sep),
            _fact(b + "sep.facts.paid_by_the_due_date", "The SEP contribution was paid by the due date of the return, with extensions", when=sep),
            _ask(HEALTH, "Deduct self-employed health insurance?"),
            _f(b + "health_insurance.premiums", "Health insurance premiums paid in 2025", "money", when=health),
            _fact(b + "health_insurance.facts.plan_set_up_under_this_business",
                  "The health plan is in the owner's or the business's name", when=health),
            _fact(b + "health_insurance.facts.no_month_eligible_for_a_subsidized_employer_plan",
                  "No health premiums for a month when an employer's subsidized plan was available", when=health),
            _fact(b + "health_insurance.facts.no_marketplace_coverage", "The health plan is not Marketplace coverage", when=health),
            _fact(b + "health_insurance.facts.no_long_term_care_premiums", "No long-term care premiums", when=health),
            _fact(b + "health_insurance.facts.not_also_on_schedule_a", "The health premiums are not also entered as medical costs", when=health),
            *_trade_facts(b)],
            gate=_ask("gate.business", "Is there a business?", "A sole proprietorship. A second one has its own section."),
            tables=[_other_expenses(b)]),
        _screen("Second business (Schedule C)", [*_trade(c), _loss(c), *_trade_facts(c)],
            gate=_ask("gate.second_business", "Is there a second business?",
                      "Of the same owner, or one of each spouse. Put any equipment, home office, SEP or health insurance with the first."),
            when=(("gate.business", "yes"),), tables=[_other_expenses(c)]),
        _screen("Equipment and depreciation (Form 4562)", [
            _money(d + "section_179_carryover", "Section 179 deduction carried over from 2024", "Enter 0 for none.", optional=False),
            _f(DRIVES, "Depreciate a car or truck?", "choice",
               choices=(("no", "No"), ("2025", "Yes, first used in 2025"), ("before", "Yes, first used before 2025")),
               help="Choose No with the standard mileage rate or a lease. Its miles go in the business section."),
            _f(v + "description", "Type of vehicle", when=driven, help="Such as Automobile or Pickup truck."),
            _f(v + "acquired", "Date the vehicle was bought", "date", when=newer),
            _f(v + "cost", "Cost of the vehicle", "money", when=driven, help="The full cost, before business use."),
            _f(v + "depreciable_basis", "Basis for depreciation of the vehicle", "money", when=older,
               help="Column (e) of line 26 or 27 on the first year's Form 4562."),
            _f(v + "earlier_depreciation", "All vehicle depreciation before 2025", "money", when=older,
               help="Include any special allowance and section 179 deduction."),
            _f(v + "first_year_business_percent", "Business use in the vehicle's first year, as a percent", "money", when=older,
               help="Such as 100. If 2025 differs, Taxora can figure it only when no special allowance or section 179 deduction was taken."),
            _f(v + "method", "Vehicle depreciation method", "choice", when=older,
               choices=(("MACRS", "MACRS, over 50% business use"), ("ADS", "Straight line, 50% or less"))),
            _f(v + "convention", "Vehicle convention", "choice", when=older, help="The one used in the first year.",
               choices=(("HY", "Half-year"), ("MQ", "Mid-quarter"))),
            _ask(v + "passenger_automobile", "Is its weight rating 6,000 pounds or less?", when=driven),
            _fact(v + "uses_actual_expenses", "Line 9 has actual costs, not the standard mileage rate", when=driven),
            _fact(d + "facts.every_depreciated_item_is_listed", "Every item still being depreciated is listed"),
            _fact(d + "facts.no_vehicle_or_listed_property", "No other vehicle or listed property is depreciated"),
            _fact(d + "facts.no_building_improvement_or_amortization", "No buildings, building improvements or amortization"),
            _fact(d + "facts.nothing_sold_or_retired_in_2025", "Nothing was sold, traded or retired in 2025"),
            _fact(d + "facts.general_system_without_elections_out",
                  "General depreciation system, with no election out of the special allowance"),
            _fact(d + "facts.bought_from_unrelated_sellers_for_this_business",
                  "Bought from unrelated sellers, and used for no other business")],
            gate=_ask("gate.depreciation", "Does the business depreciate or expense any equipment or vehicle?"),
            when=(("gate.business", "yes"),),
            tables=[
                _table(d + "equipment_2025", "Item first used in 2025", "Add an item first used in 2025", 50, [
                    _f("description", "Description"),
                    _f("acquired", "Date bought", "date", help="The contract date, if there was a binding contract."),
                    _f("placed_in_service", "Date first used", "date"),
                    _f("recovery_years", "Recovery period", "choice", choices=periods),
                    _money("cost", "Cost", optional=False),
                    _money("section_179", "Section 179 deduction chosen", "Enter 0 for none.", optional=False)], optional=True),
                _table(d + "older_equipment", "Older item", "Add an item first used before 2025", 50, [
                    _f("description", "Description"), _f("placed_in_service", "Date first used", "date"),
                    _f("recovery_years", "Recovery period", "choice", choices=periods),
                    _money("basis", "Basis for depreciation", "Cost less any section 179 deduction and special allowance.",
                           optional=False),
                    _f("convention", "Convention", "choice", choices=(("HY", "Half-year"), ("MQ", "Mid-quarter")),
                       help="The one used in the first year.")], optional=True)]),
        _screen("Rental property (Schedule E)", [
            _ask("rentals.made_1099_payments", "Did the rentals make payments that need a Form 1099?"),
            _ask("rentals.will_file_1099s", "Were those Forms 1099 filed, or will they be?", when=(("rentals.made_1099_payments", "yes"),)),
            _f("rentals.other_expense", "What the other expenses are", optional=True, help="Needed with an amount for other expenses."),
            *(_fact("rentals.facts." + name, label) for name, label in _RENTAL_FACTS)],
            gate=_ask("gate.rentals", "Is there rent from a house, apartment building or commercial property?"),
            tables=[_table("rentals.properties", "Property", "Add a property", 3, [
                _f("address", "Street, city, state and ZIP code"),
                _f("type", "Kind of property", "choice",
                   choices=(("1", "Single family home"), ("2", "Multi-family building"), ("4", "Commercial"))),
                _f("fair_rental_days", "Days rented in 2025", "whole"), _money("rents", "Rent received", optional=False),
                *(_money(line, f"Line {line}: {label}", "From the depreciation schedule, for things first used after 1986 and before 2025." if line == "18" else "")
                  for line, label in _RENTAL_COSTS),
                _money("new_appliances", "Appliances, carpets and furniture bought for this rental after January 19, 2025",
                       "Deducted in full. They must be in use by the end of 2025."),
                _f("building_first_rented", "Date the building was first rented, if in 2025", "date", optional=True,
                   help="Taxora then figures its depreciation."),
                _money("building_basis", "Basis of a building first rented in 2025",
                       "Without the land. For a former home, its cost or its value when first rented, whichever is less."),
                _money("prior_unallowed_loss", "Loss carried over from 2024", "The unallowed loss for this property on the 2024 Form 8582.")])]),
        _farm(),
        _farm_rental(),
        _screen("Partnerships, S corporations and trusts (Schedule K-1)", [
            _money("k1_income.social_security_wages", "Partner's W-2 social security wages (boxes 3 and 7)",
                   "Only when a partnership below has self-employment earnings. Enter 0 without a W-2."),
            *(_fact("k1_income.facts." + name, label) for name, label in _K1_FACTS)],
            gate=_ask("gate.k1", "Is there income on a Schedule K-1 from a partnership, S corporation, estate or trust?"),
            tables=[_table("k1_income.schedules", "Schedule K-1", "Add a Schedule K-1", 6, [
                _f("kind", "Kind", "choice", choices=(("partnership", "Partnership (Form 1065)"), ("s_corporation", "S corporation (Form 1120-S)"),
                                                      ("trust", "Estate or trust (Form 1041)"))),
                _f("owner", "Whose it is", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))),
                _f("name", "Name of the partnership, corporation, estate or trust"),
                _f("ein", "Its employer ID number (EIN)", help="Such as 12-3456789."),
                _money("business_income", "Ordinary business income", "Box 1, or box 6 from an estate or trust. Enter 0 for none.", optional=False),
                _money("rental_income", "Net rental real estate income", "Box 2, or box 7 from an estate or trust. Enter 0 for none.", optional=False),
                _money("other_rental_income", "Other net rental income", "Box 3, or box 8 from an estate or trust. Enter 0 for none.", optional=False),
                _ask("takes_part", "Did the owner take an active part in the business (material participation)?", "Answer No for an estate or trust."),
                _money("qualified_business_income", "Qualified business income", "From the Section 199A statement. Taxora takes off a partner's self-employment tax deduction. Enter 0 for none.", optional=False),
                _money("amt_adjustment", "Depreciation adjustment for the alternative minimum tax",
                       "Code A in box 17 (partnership) or box 15 (S corporation). Enter 0 for none.", optional=False),
                _money("guaranteed_payments", "Partnership: guaranteed payments", "Box 4c. Needed for every partnership. Enter 0 for none."),
                _money("self_employment_earnings", "Partnership: self-employment earnings",
                       "Box 14, code A. Needed for every partnership. Enter 0 for none."),
                _money("distributions", "S corporation: distributions", "Box 16, code D. Needed for every S corporation. Enter 0 for none."),
                _money("beginning_basis", "S corporation: stock basis on January 1, 2025", "This and the questions below are needed only with a distribution."),
                _money("contributions", "S corporation: money or property put in during 2025", "Enter 0 for none."),
                _money("interest", "S corporation: interest income", "Box 4. Enter 0 for none."),
                _money("dividends", "S corporation: ordinary dividends", "Box 5a. Enter 0 for none."),
                _money("capital_gains", "S corporation: capital gains", "Boxes 7 and 8a, added up. Enter 0 for none."),
                _money("nondeductible_expenses", "S corporation: nondeductible expenses", "Box 16, code C. Enter 0 for none."),
                _f("stock_acquired", "S corporation: how the stock was acquired", "choice", optional=True,
                   choices=(("original", "Original shareholder"), ("purchased", "Purchased"), ("inherited", "Inherited"), ("gift", "Gift")))])]),
        _screen("Student loan, teacher and savings deductions", [
            _money(j + "student_loan_interest", "Student loan interest paid", "Form 1098-E box 1. Taxora applies the limits."),
            _money(j + "educator_taxpayer", "Taxpayer's classroom costs as a teacher", "Up to $300 is deducted."),
            _f(j + "educator_spouse", "Spouse's classroom costs as a teacher", "money", when=JOINT, optional=True, help="Up to $300 is deducted."),
            _money(j + "early_withdrawal_penalty", "Penalty on early withdrawal of savings", "Form 1099-INT box 2."),
            _fact(j + "facts.student_loans_were_the_filers_own_for_education",
                  "Any student loan was the filer's own to repay, and only for education"),
            _fact(j + "facts.educators_worked_900_hours_in_a_school",
                  "Any teacher worked at least 900 hours in a K-12 school")],
            gate=_ask("gate.adjustments", "Is there student loan interest, teacher costs or an early withdrawal penalty?")),
        _screen("Tips (Schedule 1-A)", [
            _money("tips.amount", "Qualified tips", "From box 7 of the W-2.", optional=False),
            *(_fact("tips.facts." + name, label) for name, label in _TIP_FACTS)],
            gate=_ask("gate.tips", "Deduct tips from one job?")),
        _screen("Tips from more than one job (Schedule 1-A)", [_fact("tips_by_employer.facts." + name, label) for name, label in _EMPLOYER_FACTS],
            gate=_ask("gate.tips_by_employer", "Deduct tips from more than one job?", "On a joint return, count both spouses' jobs."),
            tables=[_table("tips_by_employer.employers", "Employer", "Add an employer", 10, [
                _f("employer", "Employer's name"),
                _money("amount", "Qualified tips from this employer", "From box 7 of the W-2.", optional=False)])],
            note=SEVERAL_JOBS_NOTE),
        _screen("Overtime (Schedule 1-A)", [
            _money("overtime.amount", "Qualified overtime pay", "With time-and-a-half pay, one-third of the total overtime pay.", optional=False),
            *(_fact("overtime.facts." + name, label) for name, label in _OVERTIME_FACTS)],
            gate=_ask("gate.overtime", "Deduct overtime pay?")),
        _screen("Car loan interest (Schedule 1-A)", [_fact("car_loans.facts." + name, label) for name, label in _CAR_FACTS],
            gate=_ask("gate.car_loans", "Deduct interest on a car loan?"),
            tables=[_table("car_loans.vehicles", "Vehicle", "Add a vehicle", 2, [
                _f("vin", "Vehicle identification number (VIN)", help="17 letters and digits, in capitals."),
                _money("interest", "Interest paid in 2025", optional=False)])]),
        _screen("Child care credit (Form 2441)", [
            _f("child_care.earned_income.taxpayer", "Taxpayer's earned income", "money", when=JOINT,
               help="Wages, and business profit less half of self-employment tax."),
            _f("child_care.earned_income.spouse", "Spouse's earned income", "money", when=JOINT,
               help="Together they must equal the wages and business income on the return."),
            *(_fact("child_care.facts." + name, label) for name, label in _CARE_FACTS),
            _ask(BENEFITS, "Does a W-2 show dependent care benefits in box 10?"),
            _f("child_care.benefits.w2_box_10", "Dependent care benefits (W-2 box 10)", "money", when=help_, help="Add up every W-2."),
            _f("child_care.benefits.forfeited_or_carried_to_2026", "Benefits forfeited or carried over to 2026", "money", when=help_,
               help="Enter 0 if there were none."),
            _f("child_care.benefits.plan_maximum", "The most the employer's plan allows", "money", when=help_,
               help="Often 5,000. The form uses no more than 5,000."),
            _f("child_care.benefits.expenses_incurred", "All care costs for 2025, with what the benefits paid", "money", when=help_),
            *(_fact("child_care.benefits.facts." + name, label, when=help_) for name, label in _BENEFIT_FACTS)],
            gate=_ask("gate.child_care", "Were there child or dependent care costs, for a credit or for W-2 box 10 benefits?"), when=(("confirm.has_dependents", "yes"),),
            tables=[_table("child_care.providers", "Care provider", "Add a care provider", 3, [
                        _f("name", "Care provider's name"), _f("address", "Street, city, state and ZIP code"),
                        _f("tin", "Provider's SSN or EIN", help="Such as 123-45-6789 or 12-3456789."),
                        _money("amount", "Amount paid in 2025", optional=False)]),
                    _table("child_care.children", "Person cared for", "Add a person cared for", 3, [
                        _f("dependent", "Which dependent", "choice", choices=_DEPENDENTS),
                        _money("expenses", "Care costs paid in 2025 for this person", "Leave out costs that W-2 box 10 benefits paid. Enter 0 if they paid everything.", optional=False)])]),
        _screen("Education credits (Form 8863)", [
            _ask("education.refundable_part_not_allowed", "Was the filer under 24 and barred from the refundable part?",
                 "Yes only for a filer who isn't filing jointly, had a living parent, and was under 18, or was 18 or a full-time student "
                 "and earned less than half of their own support."),
            _f("education.form_8867", "Paid preparer's Form 8867 for the education credit", "choice",
               choices=(("not a paid preparer", "Not a paid preparer"), ("prepared by hand", "Prepared by hand"))),
            *(_fact("education.facts." + name, label) for name, label in _STUDENT_FACTS)],
            gate=_ask("gate.education", "Claim a credit for college or course costs?"),
            tables=[_table("education.students", "Student", "Add a student", 6, [
                _f("student", "Who is the student", "choice",
                   choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"), *_DEPENDENTS)),
                _f("credit", "Credit", "choice", choices=(("aoc", "American opportunity"), ("llc", "Lifetime learning")),
                   help="American opportunity is for the first 4 years of college."),
                _money("expenses", "Qualified costs paid in 2025", "Tuition and required fees, less scholarships and refunds.", optional=False),
                _f("school", "School name"), _f("school_address", "School street, city, state and ZIP code"),
                _f("school_ein", "School's EIN", optional=True, help="On Form 1098-T. Needed if the school sent one, and for the American opportunity credit."),
                _ask("form_1098t_2025", "Did the school send a 2025 Form 1098-T?"),
                _ask("form_1098t_2024_box_7", "Did it send a 2024 Form 1098-T with box 7 checked?"),
                _ask("claimed_four_years_before", "Was the American opportunity credit claimed for 4 earlier years?"),
                _ask("half_time_in_a_degree_program", "At least half-time in a degree program in 2025?"),
                _ask("finished_four_years_before_2025", "Were the first 4 years of college finished before 2025?"),
                _ask("drug_felony", "Was the student convicted of a drug felony before the end of 2025?")])]),
        _screen("Saver's credit (Form 8880)", [
            _money("savers_credit.taxpayer.ira", "Taxpayer: traditional and Roth IRA contributions", optional=False),
            _money("savers_credit.taxpayer.deferrals", "Taxpayer: 401(k) and similar contributions", "Box 12 of the W-2, such as codes D, E, G, S, AA and BB.", optional=False),
            _money("savers_credit.spouse.ira", "Spouse: traditional and Roth IRA contributions", optional=False, when=JOINT),
            _money("savers_credit.spouse.deferrals", "Spouse: 401(k) and similar contributions", optional=False, when=JOINT),
            _money("savers_credit.distributions", "Retirement withdrawals since January 1, 2023", "On a joint return, both filers' together.", optional=False),
            *(_fact("savers_credit.facts." + name, label) for name, label in _SAVER_FACTS)],
            gate=_ask("gate.savers", "Claim the credit for retirement savings?")),
        _screen("Health savings account (Form 8889)", [
            _f("hsa.owner", "Whose HSA", "choice", choices=(("taxpayer", "Taxpayer"), ("spouse", "Spouse"))),
            _ask("hsa.same_coverage_all_year", "Was the health plan coverage the same on the first day of every month of 2025?"),
            _f("hsa.coverage", "Health plan coverage", "choice", choices=(("self", "Self-only"), ("family", "Family")), when=same),
            _f("hsa.part_year.self_only_months", "Months with self-only coverage", "whole", when=changed,
               help="Count a month when the plan was in force on its first day. Enter 0 for none."),
            _f("hsa.part_year.family_months", "Months with family coverage", "whole", when=changed),
            _f("hsa.part_year.december", "Coverage on December 1, 2025", "choice", when=changed,
               choices=(("self", "Self-only"), ("family", "Family"), ("none", "None")),
               help="Coverage on December 1 allows the whole year's limit. Keep an HSA plan through December 31, 2026, or the extra "
                    "is taxed later with 10% added."),
            _ask("hsa.age_55_by_end_of_2025", "Was the owner 55 or older at the end of 2025?"),
            _money("hsa.contributions", "Contributions the filers made for 2025", "Not through an employer.", optional=False),
            _money("hsa.employer", "Contributions through an employer", "Box 12 of the W-2, code W.", optional=False),
            _money("hsa.distributions", "Money taken out of the HSA in 2025", "Box 1 of Form 1099-SA.", optional=False),
            _money("hsa.medical_expenses", "Medical costs paid with that money", "Not also deducted on Schedule A.", optional=False),
            _money("hsa.free_of_the_20_percent_tax", "Of the rest, the part taken out after age 65, disability or death",
                   "Needed only when more was taken out than the medical costs. Enter 0 for none. Any other part owes 20% more tax."),
            *_hsa_excess("hsa"),
            *(_fact("hsa.facts." + name, label) for name, label in _HSA_FACTS)],
            gate=_ask("gate.hsa", "Was there a health savings account (HSA)?")),
        _screen("The other spouse's HSA (Form 8889)", [
            _f("second_hsa.coverage", "The other spouse's health plan coverage", "choice", choices=(("self", "Self-only"), ("family", "Family")),
               help="If either spouse had family coverage, choose Family for both. The coverage must be the same all year."),
            _f("second_hsa.family_limit_share", "The other spouse's share of the $8,550 family limit", "money",
               when=(("second_hsa.coverage", "family"),), help="Half is 4,275. The spouses may agree on any other split."),
            _ask("second_hsa.age_55_by_end_of_2025", "Was the other spouse 55 or older at the end of 2025?"),
            _money("second_hsa.contributions", "Contributions the filers made for 2025", "Not through an employer.", optional=False),
            _money("second_hsa.employer", "Contributions through an employer", "Box 12 of the W-2, code W.", optional=False),
            _money("second_hsa.distributions", "Money taken out of the HSA in 2025", "Box 1 of Form 1099-SA.", optional=False),
            _money("second_hsa.medical_expenses", "Medical costs paid with that money", "Not also deducted on Schedule A.", optional=False),
            _money("second_hsa.free_of_the_20_percent_tax", "Of the rest, the part taken out after age 65, disability or death",
                   "Needed only when more was taken out than the medical costs. Enter 0 for none. Any other part owes 20% more tax."),
            *_hsa_excess("second_hsa")],
            gate=_ask("gate.second_hsa", "Does each spouse have their own HSA?"), when=JOINT,
            note="The statements checked for the first HSA must be true for this one too."),
        _screen("Marketplace health insurance (Form 8962)", [
            _f("marketplace.region", "Home state", "choice", choices=(("48", "DC or a state other than Alaska and Hawaii"), ("AK", "Alaska"), ("HI", "Hawaii"))),
            _ask("marketplace.same_every_month", "Were all 12 months covered, with the same amounts in columns A and B every month?",
                 "Look at lines 21 to 32 of Form 1095-A. If not, add each month of coverage below."),
            _money("marketplace.annual.premiums", "Premiums for the year", "Form 1095-A, line 33, column A.", optional=False, when=steady),
            _money("marketplace.annual.benchmark", "Second lowest cost silver plan premiums for the year", "Line 33, column B.",
                   optional=False, when=steady),
            _money("marketplace.annual.advance", "Advance payments for the year", "Line 33, column C. Enter 0 for none.",
                   optional=False, when=steady),
            *(_fact("marketplace.facts." + name, label) for name, label in _MARKET_FACTS)],
            gate=_ask("confirm.marketplace_insurance", "Was there health insurance from the Marketplace (Form 1095-A)?"),
            tables=[_table("marketplace.months", "Month of coverage", "Add a month of coverage", 12, [
                _f("month", "Month", "choice", choices=[(str(n), month_name[n]) for n in range(1, 13)]),
                _money("premiums", "Premium (column A)", optional=False), _money("benchmark", "Silver plan premium (column B)", optional=False),
                _money("advance", "Advance payment (column C)", optional=False)], optional=True)]),
        _screen("Adoption credit (Form 8839)", [
            _money("adoption.carryforward_from_2024", "Adoption credit carried over from 2024", "Enter 0 for none.", optional=False),
            *(_fact(f"adoption.facts.{name}", label) for name, label in zip(individual_adoption.FACTS, individual_adoption.FACT_LABELS))],
            gate=_ask("gate.adoption", "Claim a credit for adopting a child?"),
            tables=[_table("adoption.children", "Adopted child", "Add a child", individual_adoption.CHILDREN, [
                _f("first", "First name"), _f("last", "Last name"), _f("birth_year", "Year of birth"), _f("ssn", "SSN, ATIN or ITIN"),
                _f("final", "Is the adoption final?", "choice", choices=individual_adoption.FINAL),
                _ask("disabled", "Is the child unable to care for themselves because of a disability?"),
                _ask("special_needs", "Did a state or tribe decide the child has special needs?", "Keep proof of the decision. A disability alone is not enough."),
                _ask("foreign", "Was the child not a U.S. citizen or resident when the adoption began?"),
                _money("expenses", "Adoption expenses for line 5", "Enter 0 for a child with special needs whose adoption became final in 2025.", optional=False),
                _money("used_before", "Expenses used on an earlier Form 8839", "Add lines 3 and 6 of the last Form 8839 for this child. Leave blank if none was filed.")])]),
        _screen("Home energy credits (Form 5695)", [
            _money("home_energy.solar_electric", "Solar panels", "Costs here include installation. Enter 0 for none.", optional=False),
            _money("home_energy.battery", "Battery storage", "Enter 0 for none.", optional=False),
            _money("home_energy.solar_water", "Solar water heating", "Enter 0 for none.", optional=False),
            _money("home_energy.small_wind", "Small wind turbine", "Enter 0 for none.", optional=False),
            _money("home_energy.geothermal", "Geothermal heat pump", "Enter 0 for none.", optional=False),
            _money("home_energy.carryforward_2024", "Credit carried over from 2024", "2024 Form 5695, line 16. Enter 0 for none.", optional=False),
            _money("home_energy.insulation", "Insulation and air sealing", "Materials only. Enter 0 for none.", optional=False),
            _money("home_energy.audit", "Home energy audit", "Enter 0 for none.", optional=False),
            *(_fact("home_energy.facts." + name, label) for name, label in _ENERGY_FACTS)],
            gate=_ask("gate.home_energy", "Claim a credit for solar panels or energy-saving home improvements?"),
            tables=[_table("home_energy.products", "Item installed", "Add a door, window, heater or cooler", 14, [
                _f("kind", "What was installed", "choice", choices=_ENERGY_PRODUCTS),
                _f("qmid", "Manufacturer number (QMID)", help="Four letters or digits from the maker. The IRS requires it for 2025."),
                _money("cost", "Cost", "Materials only for doors and windows. Include installation for the rest.", optional=False)], optional=True)]),
        _screen("Income over $200,000 (Forms 8959 and 8960)", [
            _money("high_income.medicare_tax_withheld", "Medicare tax withheld", "Box 6 of every W-2, added up.", optional=False),
            _money("high_income.state_tax_on_investment_income", "State income tax on interest, dividends, gains and rent",
                   "The part of the Schedule A amount for that income, or 0.", optional=False),
            *(_fact("high_income.facts." + name, label) for name, label in _HIGH_FACTS)],
            gate=_ask("gate.high", "Is total income, or wages plus business profit, over $200,000?",
                      "Over $125,000 when married filing separately. On a joint return or for a surviving spouse with Medicare pay of $200,000 "
                      "or less, only when income is over $250,000.")),
        _screen("Business deduction limits (Form 8995-A)", [
            _ask("business_deduction.specified_service", "Is the business a specified service?",
                 "Health, law, accounting, actuarial science, performing arts, consulting, athletics, financial or brokerage services, "
                 "or one that rests on the owner's reputation. Engineering and architecture are not."),
            _money("business_deduction.w2_wages", "W-2 wages the business paid", "For its employees, the smaller of the box 1 total and the box 5 total, or 0.", optional=False),
            _money("business_deduction.property_basis", "Original cost of the business's equipment and buildings",
                   "Before depreciation. Count what the business still owned on December 31, 2025, first used in the last 10 years or still "
                   "being depreciated. Leave out land, or enter 0.", optional=False),
            *(_fact("business_deduction.facts." + name, label) for name, label in _LIMIT_FACTS)],
            gate=_ask("gate.business_deduction", "Is there a business, with taxable income over $197,300?",
                      "Over $394,600 on a joint return. Taxable income here is before the business deduction.")),
        _screen("Traditional IRA deduction", [*_ira("taxpayer", "Taxpayer"), *_ira("spouse", "Spouse", JOINT),
            _fact("ira_deduction.facts.traditional_ira_paid_by_april_15_2026", "Paid to a traditional IRA by April 15, 2026"),
            _fact("ira_deduction.facts.no_roth_ira_contribution", "No Roth IRA contribution for 2025")],
            gate=_ask("gate.ira", "Deduct a traditional IRA contribution?")),
        _screen("Stock, fund and digital asset sales", [
            _money(g + "capital_gain_distributions", "Capital gain distributions (1099-DIV box 2a)", "Enter 0 for none.", optional=False),
            _money(g + "carryover.short_term", "Short-term loss carried over from 2024", "Enter 0 for none.", optional=False),
            _money(g + "carryover.long_term", "Long-term loss carried over from 2024", "Enter 0 for none.", optional=False),
            _money(g + "schedule_k1.short_term", "Short-term gain on Schedules K-1", "Box 8 (partnership), 7 (S corporation) or 3 (estate or trust). Leave blank without one."),
            _money(g + "schedule_k1.long_term", "Long-term gain on Schedules K-1", "Box 9a (partnership), 8a (S corporation) or 4a (estate or trust). Leave blank without one."),
            _fact(g + "facts.carryover_confirmed", "The carryover amounts are checked against the 2024 return"),
            _fact(g + "facts.no_opportunity_fund", "No qualified opportunity fund investment"),
            _fact(g + "facts.no_collectibles_small_business_stock_or_real_estate",
                  "No collectibles, small business stock or real estate, except land listed under installment sales or a land exchange"),
            _fact(g + "facts.no_other_schedule_d_items", "No gains from another form except installment sales and a land exchange, and only ordinary short-term and long-term gains from a Schedule K-1")],
            gate=_ask("gate.sales", "Were there sales, capital gain distributions, Schedule K-1 gains or a loss carryover?"),
            tables=[_table(g + "sales", "Sale", "Add a sale", 200, [
                _f("box", "Form 8949 box", "choice", choices=_BOXES), _f("description", "What was sold", help="Such as 100 sh. XYZ Co."),
                _f("acquired", "Date acquired", help="MM/DD/YYYY, VARIOUS or INHERITED."), _f("sold", "Date sold", help="MM/DD/YYYY."),
                _money("proceeds", "Proceeds", optional=False), _money("cost", "Cost or other basis", optional=False),
                _f("adjustment", "Adjustment", "signed", help="Enter 0 for none."),
                _f("code", "Adjustment code", optional=True),
                _fact("reviewed", "Checked against the broker's form")], optional=True)]),
        _screen("Installment sales (Form 6252)", [
            *(_fact(f"installment_sales.facts.{name}", label) for name, label in zip(individual_installment.FACTS, individual_installment.FACT_LABELS))],
            gate=_ask("gate.installment", "Was land or another investment sold for payments over more than one year?",
                      "Yes for every year until the last payment, even a year without one."),
            tables=[_table("installment_sales.sales", "Property sold", "Add a sale", individual_installment.SALES, [
                _f("description", "What was sold"), _ask("personal_use", "Was it for personal use, not an investment?"),
                _f("acquired", "Date acquired", help="MM/DD/YYYY or INHERITED."), _f("sold", "Date sold", help="MM/DD/YYYY."),
                _money("selling_price", "Selling price", "With any debt the buyer took over. Leave out interest.", optional=False),
                _money("debts_assumed", "Debts the buyer took over", "Not a new loan the buyer got. Enter 0 for none.", optional=False),
                _money("basis", "Cost or other basis", optional=False), _money("selling_expenses", "Costs of selling", "Enter 0 for none.", optional=False),
                _money("payments_this_year", "Payments received in 2025", "Leave out interest. Enter 0 for none.", optional=False),
                _money("payments_earlier", "Payments received before 2025", "Leave out interest. Enter 0 for none.", optional=False)])]),
        _screen("Land swapped for other land (Form 8824)", [
            *(_f(f"land_exchange.{key}", label, help="Kind of land, address or county, and state." if key in individual_exchange.TEXT else "MM/DD/YYYY. If the new land came within 45 days, use the date it was received."
                 if key == "identified" else "MM/DD/YYYY.") for key, label in individual_exchange.FIELDS if key not in individual_exchange.AMOUNTS),
            *(_money(f"land_exchange.{key}", label, "Enter 0 for none." if key in individual_exchange.AMOUNTS[2:] else "", optional=False)
              for key, label in individual_exchange.FIELDS if key in individual_exchange.AMOUNTS),
            *(_fact(f"land_exchange.facts.{name}", label) for name, label in zip(individual_exchange.FACTS, individual_exchange.FACT_LABELS))],
            gate=_ask("gate.land_exchange", "Was investment land swapped for other land (a like-kind exchange)?")),
        _screen("Itemized deductions (Schedule A)", [
            _money(a + "medical", "Medical and dental expenses"),
            _money(a + "state_income_tax", "State and local income tax", "Give this or sales tax, not both."),
            _money(a + "sales_tax", "State and local sales tax"), _money(a + "real_estate_tax", "Real estate tax"),
            _money(a + "personal_property_tax", "Personal property tax"),
            _money(a + "mortgage_interest_1098", "Mortgage interest (Form 1098)", "The full amount paid. Taxora figures any limit."),
            _money(a + "seller_interest", "Mortgage interest paid to the person who sold you the home", "Only interest no Form 1098 reports."),
            _f(a + "seller_name", "Seller's name", optional=True, help="Needed with interest paid to the seller."),
            _f(a + "seller_id", "Seller's SSN or EIN", optional=True, help="Needed with interest paid to the seller."),
            _f(a + "seller_address", "Seller's street, city, state and ZIP code", optional=True, help="Needed with interest paid to the seller."),
            _money(a + "mortgage_average_balance", "Average balance of all home mortgages in 2025",
                   "Needed with mortgage interest. IRS Publication 936 shows how to figure it."),
            _money(a + "mortgage_before_december_16_2017", "Part of that balance from loans taken out before December 16, 2017",
                   "Needed when the balance is over $750,000 ($375,000 on a separate return). Enter 0 if every loan is newer."),
            _money(a + "cash_gifts", "Cash gifts to charity"),
            _money(a + "gambling_losses", "Gambling losses", "No more than the gambling winnings entered as other income."),
            _fact(a + "facts.net_of_reimbursements", "The amounts leave out anything reimbursed"),
            _fact(a + "facts.mortgage_used_only_for_home", "Every mortgage was used only to buy, build or improve the home"),
            _fact(a + "facts.gifts_to_public_charities_with_records", "Gifts went to public charities and there are records"),
            _fact(a + "facts.no_gift_carryover", "No gifts carried over from earlier years")],
            gate=_ask("confirm.itemizes", "Itemize deductions?", "Only when they are more than the standard deduction.")),
        _screen("Donated goods (Schedule A and Form 8283)", [
            _money("donated_goods.total", "Value of all goods given to charity in 2025", "What they would sell for used.", optional=False),
            *(_fact("donated_goods.facts." + name, label) for name, label in _GOODS_FACTS)],
            gate=_ask("gate.goods", "Were clothes, furniture or other goods given to charity?"),
            when=(("confirm.itemizes", "yes"),), note="Goods worth more than $500 in all need each gift listed, for Form 8283.",
            tables=[_table("donated_goods.items", "Gift", "Add a gift", 4, [
                _f("charity", "Charity's name"), _f("charity_address", "Charity's street, city, state and ZIP code"),
                _f("description", "What was given and its condition", help="Such as: Clothing, good used condition."),
                _f("given", "Date given", help="MM/DD/YYYY."), _money("value", "Value when given", optional=False),
                _f("method", "How the value was found", help="Such as: Thrift shop prices."),
                _f("acquired", "Month the goods were bought or received", optional=True, help="MM/YYYY or VARIOUS. Needed for a gift over $500."),
                _f("how_acquired", "How they were acquired", optional=True, help="Such as: Purchase. Needed over $500."),
                _money("cost", "What they cost", "Needed for a gift over $500.")], optional=True)]),
        _screen("Earned income credit", [
            _ask("confirm.claims_earned_income_credit", "Claim the credit?", "Taxora tells you when the answer doesn't match the figures."),
            _f(e + "birth_dates.taxpayer", "Taxpayer birth date", "date"),
            _f(e + "birth_dates.spouse", "Spouse birth date", "date", when=JOINT),
            _ask(e + "could_be_qualifying_child_of_another", "Could a filer be another person's qualifying child?"),
            _fact(e + "facts.wages_are_all_earned_income", "All the wages are earned income"),
            _fact(e + "facts.no_combat_pay", "No nontaxable combat pay"),
            _fact(e + "facts.no_foreign_earned_income_exclusion", "No foreign earned income exclusion"),
            _fact(e + "facts.all_children_who_qualify_are_listed", "Every child who qualifies is listed on this return"),
            _fact(e + "facts.no_one_else_can_claim_the_children", "No one else can claim the children for this credit")],
            gate=_ask("gate.eic", "Work out the earned income credit?",
                      "Needed when income is low enough for it, even if none turns out to be due.")),
        _screen("Direct deposit of a refund", [
            _f("direct_deposit.routing_number", "Routing number", help="Nine digits."),
            _f("direct_deposit.account_number", "Account number"),
            _f("direct_deposit.account_type", "Account type", "choice", choices=(("checking", "Checking"), ("savings", "Savings")))],
            gate=_ask("gate.deposit", "Send a refund to a bank account?", "Without this, the IRS holds the refund and sends a notice.")),
        _screen("Last questions", [_ask(f"confirm.{name}", label) for name, label in _CONFIRM],
                note="A Yes means the return needs something Taxora can't print here."),
    ]


# The part of the return each yes or no question stands for, when it isn't a stored answer itself.
GATES = {"gate.payroll_withheld": ("payroll_taxes_withheld",), "gate.released": ("released_children",), "gate.home_person": ("home_person",), "gate.schedule_b": ("interest_payers", "dividend_payers", "foreign_trust"), "gate.retirement": ("retirement",), "gate.early": ("early_withdrawals",),
         "gate.business": ("business",), "gate.second_business": ("second_business",), "gate.sales": ("capital_gains",), "gate.goods": ("donated_goods",), "gate.eic": ("earned_income_credit",),
         "gate.deposit": ("direct_deposit",),
         "gate.depreciation": ("depreciation",),
         "gate.adjustments": ("adjustments",), "gate.ira": ("ira_deduction",), "gate.ira_basis": ("ira_basis",), "gate.rollovers": ("rollovers",), "gate.ira_gifts": ("charitable_ira_gifts",), "gate.officer": ("public_safety_premiums",),
         "gate.rentals": ("rentals",), "gate.k1": ("k1_income",), "gate.farm": ("farm",), "gate.farm_rental": ("farm_rental",), "gate.installment": ("installment_sales",), "gate.land_exchange": ("land_exchange",), "gate.child_income": ("child_income",), "gate.adoption": ("adoption",), "gate.uncollected": ("uncollected_tax_wages",), "gate.unreported_tips": ("unreported_tips",), "gate.child_care": ("child_care",), "gate.education": ("education",),
         "gate.tips": ("tips",), "gate.tips_by_employer": ("tips_by_employer",), "gate.overtime": ("overtime",), "gate.car_loans": ("car_loans",),
         "gate.savers": ("savers_credit",), "gate.hsa": ("hsa",), "gate.second_hsa": ("second_hsa",), "gate.home_energy": ("home_energy",), "gate.foreign_tax": ("foreign_tax",), "gate.high": ("high_income",), "gate.business_deduction": ("business_deduction",),
         "gate.other_income": ("other_income",), "gate.excess_social_security": ("excess_social_security",)}


def _no(message, fix="Answer it, then make the draft again."):
    return refuse("Form 1040", "filing copy form", message, fix)


def _put(q, path, value):
    *parents, last = path.split(".")
    for key in parents:
        q = q.setdefault(key, {})
    q[last] = value


def _stored(field, text):
    if field["kind"] in ("yesno", "fact"):
        return text == "yes"
    if field["kind"] == "whole":
        if not text.isascii() or not text.isdigit():
            raise _no(f"{field['label']} must be a whole number.")
        return int(text)
    return text.replace(",", "").replace("$", "") if field["kind"] in ("money", "signed") else text


def _shown(when, answers):
    return not when or any(answers.get(path, "") == value for path, value in when)


def _read(fields, given, answers, where, missing):
    """[(path, stored value)] for the fields shown; blanks that need an answer go to `missing`."""
    out = []
    for field in fields:
        if not _shown(field["when"], answers):
            continue
        text = str(given.get(field["path"], "")).strip()
        if text or field["kind"] == "fact":
            out.append((field["path"], _stored(field, text)))
        elif field["optional"]:
            if field["kind"] == "text" and (field["path"].startswith(("business.", "second_business.")) or field["path"] == "code"):
                out.append((field["path"], ""))  # stored blank
        else:
            missing.append(f"{where}: {field['label']}")
    return out


def unanswered(values):
    """[(screen number, place)] of each question shown and still blank, in screen order, for a screen to point at.

    The place is (path,) for a question, (table path,) for a table that needs a row, and (table path, row, path) inside one.
    """
    answers, tables, out = values["fields"], values.get("tables", {}), []
    blank = lambda field, given: _shown(field["when"], answers) and not str(given.get(field["path"], "")).strip() \
        and not field["optional"]
    for number, screen in enumerate(screens()):
        gate = screen["gate"]
        if not _shown(screen["when"], answers):
            continue
        if gate and answers.get(gate["path"]) != "yes":
            if answers.get(gate["path"]) != "no":
                out.append((number, (gate["path"],)))
            continue
        out += [(number, (field["path"],)) for field in screen["fields"] if blank(field, answers)]
        for table in screen["tables"]:
            rows = tables.get(table["path"], [])
            if not rows and not table["optional"]:
                out.append((number, (table["path"],)))
            out += [(number, (table["path"], n, field["path"])) for n, row in enumerate(rows) for field in table["fields"]
                    if blank(field, row)]
    return out


def to_return(values):
    """The `individual_filing` return for typed {"fields": {path: text}, "tables": {path: [row, ...]}}."""
    answers, tables = values["fields"], values.get("tables", {})
    q, missing = {"confirm": {}, "income": {}, "payments": {}}, []
    for screen in screens():
        gate = screen["gate"]
        if not _shown(screen["when"], answers):
            continue
        if gate:
            answer = answers.get(gate["path"], "")
            if answer not in ("yes", "no"):
                missing.append(gate["label"])
            if gate["path"].startswith("confirm."):
                _put(q, gate["path"], answer == "yes")
            if answer != "yes":
                continue
        for path, value in _read(screen["fields"], answers, answers, screen["title"], missing):
            _put(q, path, value)
        for table in screen["tables"]:
            rows = [dict(_read(table["fields"], row, answers, f"{table['title']} {n}", missing))
                    for n, row in enumerate(tables.get(table["path"], []), 1)]
            if not rows and not table["optional"]:
                missing.append(f"{screen['title']}: {table['add'].lower()}")
            if rows or "." in table["path"]:
                _put(q, table["path"], rows)
    if missing:
        raise _no("Still to answer: " + "; ".join(missing) + ".")
    return _join(q, answers)


def _join(q, answers):
    """Move the answers that are asked once, or asked another way, to where the return keeps them."""
    shared = q.pop("shared", None)
    months = [row.pop(MONTHS) for row in q.get("dependents", []) if MONTHS in row]
    if "earned_income_credit" in q:
        eic = q["earned_income_credit"]
        eic.update(months_lived_with_you=months, form_8867=shared["form_8867"], filer_ssns_valid_for_work=shared["ssns"])
        eic["facts"]["no_disallowed_credit_before"] = shared["no_8862"]
    else:
        q["confirm"]["claims_earned_income_credit"] = False
    if q.get("dependents") or q["filing_status"] == "hoh":
        q.setdefault("claims", {}).update({name: shared[path.split(".")[1]] for path, name in SHARED.items()})
    q["confirm"]["tips_overtime_or_car_loan_deduction"] = any(name in q for name in ENTRIES)
    if "marketplace" in q and q["marketplace"]["same_every_month"] and q["marketplace"].pop("months"):
        raise _no("Months of Marketplace coverage are listed, but the answer says every month was the same.",
                  "Remove the months, or answer No.")
    if "home_energy" in q and not q["home_energy"]["products"]:
        del q["home_energy"]["products"]
    if "retirement" in q:
        q["retirement"].setdefault("facts", {})["no_early_distribution_tax"] = "early_withdrawals" not in q
        q["retirement"]["facts"]["no_rollover_qcd_or_pso"] = not SPECIAL & set(q)
    for entry in ("hsa", "second_hsa"):
        if entry in q:
            q[entry].pop("has_excess")
    if "claimed_by_another" in q:
        q["claimed_by_another"].pop("has_parent")
    if "hsa" in q:
        q["hsa"]["facts"]["only_one_filer_has_an_hsa"] = "second_hsa" not in q
    if "child_care" in q:
        q["child_care"]["facts"]["no_dependent_care_benefits_from_an_employer"] = not q["child_care"].pop("has_benefits")
    if "depreciation" in q:
        q["depreciation"].pop("depreciates_vehicle")
    business = q.get("business")
    if business:
        if business.pop("same_address"):
            business["address"] = SAME_ADDRESS
        plans = [business.pop(path.split(".")[1]) for path in (SEP, HEALTH)]
        business["facts"]["no_health_insurance_or_retirement_plan_deduction"] = not any(plans)
        business["facts"]["no_depreciation_or_form_4562"] = "depreciation" not in q
        business["facts"]["no_home_office"] = business.pop("home_office_method") == "none"
        if "home_expenses" in business:
            for column in ("indirect", "direct"):
                business["home_expenses"].setdefault(column, {})
    second = q.get("second_business")
    if second:
        if second.pop("same_address"):
            second["address"] = SAME_ADDRESS
        second["facts"].update(dict.fromkeys(NOT_IN_A_SECOND, True))
    for entry in (business, second):
        if entry:
            entry["facts"]["no_inventory_or_cost_of_goods"] = not entry.pop("has_inventory")
        if entry and entry.pop("has_vehicle") != ("9" in entry.setdefault("expenses", {})):
            raise _no("Line 9 and the question about car and truck expenses don't agree.",
                      "Enter the line 9 amount and answer Yes, or leave line 9 blank and answer No.")
    return q


def _typed(value):
    if value is True or value is False:
        return "yes" if value else "no"
    if isinstance(value, (str, int)):
        return str(value)
    raise _no("The return file has an entry this form can't show.", "Use the return file as it is.")


def _leaves(value, path=""):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from _leaves(inner, f"{path}.{key}" if path else str(key))
    else:
        yield path, value


def from_return(q):
    """Typed text for a saved return. Refuses a file with entries the form can't show, so nothing is dropped."""
    if type(q) is not dict or not isinstance(q.get("confirm"), dict):
        raise _no("This file is not a Form 1040 return for a filing copy.", "Choose a file saved from this screen.")
    if individual_simple.wants(q):
        raise _no("This return file is for tax year 2026 or was saved from the simple Form 1040 screen, so this screen can't show it.",
                  "Choose it as the return file instead. It can still be drafted and approved as it is.")
    found = screens()
    tables = {table["path"]: table for screen in found for table in screen["tables"]}
    known = {f["path"]: f for screen in found for f in [*screen["fields"], *([screen["gate"]] if screen["gate"] else [])]}
    fields = {gate: "yes" if any(part in q for part in parts) else "no" for gate, parts in GATES.items()}
    rows, strange = {}, []
    months = (q.get("earned_income_credit") or {}).get("months_lived_with_you", []) \
        if isinstance(q.get("earned_income_credit", {}), dict) else []
    renamed = {**{f"claims.{name}": path for path, name in SHARED.items()},
               "earned_income_credit.form_8867": "shared.form_8867",
               "earned_income_credit.filer_ssns_valid_for_work": "shared.ssns",
               "earned_income_credit.facts.no_disallowed_credit_before": "shared.no_8862"}
    for path, value in _leaves(q):
        if path in tables and isinstance(value, list):
            inside = {f["path"] for f in tables[path]["fields"]}
            rows[path] = []
            for n, row in enumerate(value):
                if not isinstance(row, dict) or set(row) - inside:
                    strange.append(path)
                    continue
                rows[path].append({key: _typed(v) for key, v in row.items()})
                if path == "dependents" and n < len(months):
                    rows[path][-1][MONTHS] = _typed(months[n])
        elif path == "earned_income_credit.months_lived_with_you":
            continue
        elif path in ("confirm.tips_overtime_or_car_loan_deduction", "retirement.facts.no_rollover_qcd_or_pso", "business.address", "second_business.address", "business.facts.no_inventory_or_cost_of_goods", "second_business.facts.no_inventory_or_cost_of_goods", *(f"second_business.facts.{name}" for name in NOT_IN_A_SECOND), "retirement.facts.no_early_distribution_tax", "child_care.facts.no_dependent_care_benefits_from_an_employer", "hsa.facts.only_one_filer_has_an_hsa", "business.facts.no_home_office", "business.facts.no_depreciation_or_form_4562",
                      "business.facts.no_health_insurance_or_retirement_plan_deduction"):
            continue
        elif renamed.get(path, path) in known:
            fields[renamed.get(path, path)] = _typed(value)
        else:
            strange.append(path)
    if strange:
        raise _no("This form has no place for: " + ", ".join(sorted(set(strange))) + ".",
                  "Use the return file as it is, or remove those entries.")
    if "depreciation" in q:
        vehicle = q["depreciation"].get("vehicle")
        fields[DRIVES] = "no" if vehicle is None else "2025" if "acquired" in vehicle else "before"
    for entry in ("hsa", "second_hsa"):
        if entry in q:
            fields[entry + ".has_excess"] = "yes" if "excess_left_in_the_account" in q[entry] else "no"
    if "claimed_by_another" in q:
        fields[KIDDIE] = "yes" if "parent" in q["claimed_by_another"] else "no"
    if "child_care" in q:
        fields[BENEFITS] = "yes" if "benefits" in q["child_care"] else "no"
    if "business" in q:
        fields[SAME] = "yes" if q["business"].get("address") == SAME_ADDRESS else "no"
        fields[SEP] = "yes" if "sep" in q["business"] else "no"
        fields[HEALTH] = "yes" if "health_insurance" in q["business"] else "no"
        fields[HOME_METHOD] = "simplified" if "home_office" in q["business"] else "actual" if "home_expenses" in q["business"] else "none"
        fields["business.has_vehicle"] = "yes" if "vehicle" in q["business"] else "no"
    for name in ("business", "second_business"):
        if name in q:
            fields[name + ".has_inventory"] = "yes" if "inventory" in q[name] else "no"
    if "second_business" in q:
        fields["second_business.same_address"] = "yes" if q["second_business"].get("address") == SAME_ADDRESS else "no"
        fields["second_business.has_vehicle"] = "yes" if "vehicle" in q["second_business"] else "no"
    return {"fields": fields, "tables": rows}
