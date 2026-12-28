"""Pennsylvania 2025 PA-40 schedules A, B, D, E, J, O, SP, T and UE: line arithmetic for one filer's schedule.

Sources (pinned in data/pa-2025-sources-sha256.json): the 2025 schedule PDFs a, b, d, e, j, t, ue, 2025_pa-40o and
2025_pa-40sp, each with its own printed instructions.
  A 4 = 1+2+3; 9 = 5+6+7+8; 10 = 4-9; 16 = 10 through 15 (to PA-40 line 2).
  B 5 = 2+3+4; 6 = 1-5; 12 = 6+7+8+9c+10+11 (line 3).
  D 5 = distribution less basis, never below zero; 12 = 3 through 11 (line 5).
  E one property per call: 19 = 3 through 18; 20 or 21 = rent or royalty less 19; 22 when rented under 30 days, else 23; 25 = 23+24 (line 6).
  J 3 = 1+2 (line 7).
  O 529 and ABLE gifts at most $19,000 per beneficiary and giver; student loan interest at most $2,500; 10 = the smaller of 8
  and that person's own line 9 income, taxpayer and spouse separately; 11 = the two together (line 10).
  T 5 = winnings less wagers, not below zero, each spouse alone; 6 = both (line 8); 7 goes into line 13.
  UE 5, 9, 10, 15, 17, 20, 24, 25 and A through J as printed; the business share of a vehicle is entered as miles.
  SP column A for the unmarried, separated and joint filers, columns B and C for married filing separately.
Refused: unreviewed input, negative boxes outside the loss lines, over-limit gifts, both mileage and actual vehicle costs, work
area or education questions not answered as the form requires, a move under 35 miles.
Not built: Schedules C (PA-C), D-1, D-71, 19, G-L, NRH, OC and DC (NRH and G-L: no file found, see docs/plans/BLOCKERS.md).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import entered, ratio, total
from taxora.entry_state_tables import record
from taxora.release_scope import require_state_package
from taxora.state_pa_pa40 import schedule_sp
from .diagnostics import refuse

GIFT_LIMIT = Decimal(19000)

ENTRY_TABLES = {"spouse_eligibility": record(*((str(n), f"Column C (spouse), line {n}") for n in range(1, 11)))}


def compute_schedule_a(*, line_1_federal_interest="0", line_2_tax_exempt_interest="0", line_3_other_additions="0", line_5_federal_k1="0",
                       line_6_pennsylvania_obligations="0", line_7_us_obligations="0", line_8_other_reductions="0", line_11_life_insurance_annuity="0",
                       line_12_charitable_gift_annuity="0", line_13_529_not_education="0", line_14_health_medical_savings="0",
                       line_15_pa_k1="0", reviewed=False):
    require_state_package("PA")
    l = entered("PA Schedule A", locals())
    l["4"] = total(l, "1", "2", "3")
    l["9"] = total(l, "5", "6", "7", "8")
    l["10"] = l["4"] - l["9"]
    l["16"] = total(l, "10", "11", "12", "13", "14", "15")
    if l["16"] < 0:
        raise refuse('State PA Schedules', '16', "PA Schedule A line 16 cannot be negative. Check the reductions on lines 5 through 8.", "PA Schedule A line 16 cannot be negative. Check the reductions on lines 5 through 8.")
    return l


def compute_schedule_b(*, line_1_federal_dividends="0", line_2_federal_k1="0", line_3_pa_exempt_interest_dividends="0", line_4_other_reductions="0",
                       line_7_exempt_interest_dividends="0", line_8_other_additions="0", line_9a_section_965_total="0",
                       line_9b_received_before="0", line_9c_received_this_year="0", line_10_capital_gain_distributions="0",
                       line_11_pa_k1="0", reviewed=False):
    require_state_package("PA")
    l = entered("PA Schedule B", locals())
    if l["9b"] + l["9c"] > l["9a"]:
        raise refuse('State PA Schedules', '9b', "PA Schedule B lines 9b and 9c together cannot be more than line 9a.", "PA Schedule B lines 9b and 9c together cannot be more than line 9a.")
    l["5"] = total(l, "2", "3", "4")
    l["6"] = l["1"] - l["5"]
    l["12"] = total(l, "6", "7", "8", "9c", "10", "11")
    if l["12"] < 0:
        raise refuse('State PA Schedules', '12', "PA Schedule B line 12 cannot be negative. Check the reductions on lines 2 through 4.", "PA Schedule B line 12 cannot be negative. Check the reductions on lines 2 through 4.")
    return l


def compute_schedule_d(*, sales_price="0", cost_or_basis="0", line_4_installment_sales="0", corporation_distribution="0", basis_in_stock="0",
                       line_6_property_before_june_1971="0", line_7_pa_k1="0", line_8_residence="0", line_9_partnership_distributions="0",
                       line_10_s_corporation_distributions="0", line_11_insurance_exchange="0", reviewed=False):
    """One total of the line 1 sales for one filer (or one joint schedule)."""
    require_state_package("PA")
    l = entered("PA Schedule D", locals(), signed=("6", "7"))
    sheet = entered("PA Schedule D", {"line_1_x": sales_price, "line_2_x": cost_or_basis, "line_3_x": corporation_distribution,
                                      "line_4_x": basis_in_stock, "reviewed": True})
    l["1d"], l["1e"] = sheet["1"], sheet["2"]
    l["3"] = l["1d"] - l["1e"]
    l["5"] = max(ZERO, sheet["3"] - sheet["4"])
    l["12"] = total(l, "3", "4", "5", "6", "7", "8", "9", "10", "11")
    return l


def compute_schedule_e(*, rented_under_30_days=False, line_1_rent="0", line_2_royalties="0", line_3_advertising="0", line_4_auto_and_travel="0",
                       line_5_cleaning="0", line_6_commissions="0", line_7_insurance="0", line_8_legal="0", line_9_management="0",
                       line_10_mortgage_interest="0", line_11_other_interest="0", line_12_repairs="0", line_13_supplies="0", line_14_taxes="0",
                       line_15_utilities="0", line_16_depreciation="0", line_17_depletion="0", line_18_other="0", line_24_pa_k1="0",
                       reviewed=False):
    """Property A of one schedule. Add the schedules together for PA-40 line 6."""
    require_state_package("PA")
    l = entered("PA Schedule E", locals(), signed=("24",))
    if l["1"] and l["2"]:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule E: enter rent or royalties for one property, not both.", "PA Schedule E: enter rent or royalties for one property, not both.")
    l["19"] = total(l, *[str(n) for n in range(3, 19)])
    net = l["1"] + l["2"] - l["19"]
    l["20"], l["21"] = max(ZERO, net), max(ZERO, -net)
    l["22"], l["23"] = (net, ZERO) if rented_under_30_days else (ZERO, net)
    l["25"] = l["23"] + l["24"]
    return l


def compute_schedule_j(*, line_1_estates_and_trusts="0", line_2_partnership_and_s_corporation="0", reviewed=False):
    require_state_package("PA")
    l = entered("PA Schedule J", locals())
    l["3"] = l["1"] + l["2"]
    return l


def _gifts(label, value):
    """A list of amounts, or one amount, each for one beneficiary."""
    out = []
    for item in value if isinstance(value, (list, tuple)) else [value]:
        amount = entered("PA Schedule O", {"line_1_x": item, "reviewed": True})["1"]
        if amount > GIFT_LIMIT:
            raise refuse('State PA Schedules', 'n/a', f"PA Schedule O {label} is limited to $19,000 per beneficiary for each giver.", f"PA Schedule O {label} is limited to $19,000 per beneficiary for each giver.")
        out.append(amount)
    return sum(out, ZERO)


def compute_schedule_o(*, tuition_529_taxpayer="0", tuition_529_spouse="0", able_taxpayer="0", able_spouse="0", line_5c_medical_savings_taxpayer="0",
                       line_5d_medical_savings_spouse="0", line_6c_health_savings_taxpayer="0", line_6d_health_savings_spouse="0",
                       line_7c_student_loan_interest_taxpayer="0", line_7d_student_loan_interest_spouse="0", line_9c_income_taxpayer="0",
                       line_9d_income_spouse="0", reviewed=False):
    """529 and ABLE boxes take one amount, or a list with one amount for each beneficiary."""
    require_state_package("PA")
    l = entered("PA Schedule O", locals())
    if l["7c"] + l["7d"] > 2500:
        raise refuse('State PA Schedules', '7', "PA Schedule O line 7 student loan interest cannot be more than $2,500 for the year.", "PA Schedule O line 7 student loan interest cannot be more than $2,500 for the year.")
    l["2c"], l["2d"] = _gifts("Section I", tuition_529_taxpayer), _gifts("Section I", tuition_529_spouse)
    l["4c"], l["4d"] = _gifts("Section II", able_taxpayer), _gifts("Section II", able_spouse)
    if max(l["4c"], l["4d"]) > GIFT_LIMIT:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule O Section II gifts to all ABLE accounts are limited to $19,000 for each giver.", "PA Schedule O Section II gifts to all ABLE accounts are limited to $19,000 for each giver.")
    for c in "cd":
        l["8" + c] = total(l, *[n + c for n in "24567"])
        l["10" + c] = min(l["8" + c], l["9" + c])
    l["11"] = l["10c"] + l["10d"]
    return l


def compute_schedule_t(*, line_1a_w2g_winnings_taxpayer="0", line_1b_w2g_winnings_spouse="0", line_2a_other_winnings_taxpayer="0",
                       line_2b_other_winnings_spouse="0", line_4a_wagers_taxpayer="0", line_4b_wagers_spouse="0", line_7_pa_tax_withheld="0",
                       reviewed=False):
    require_state_package("PA")
    l = entered("PA Schedule T", locals())
    for c in "ab":
        l["3" + c] = l["1" + c] + l["2" + c]
        l["5" + c] = max(ZERO, l["3" + c] - l["4" + c])
    l["6"] = l["5a"] + l["5b"]
    return l


def compute_schedule_ue(*, line_1_union_dues="0", line_2_work_clothes="0", line_3_tools="0", line_4_licenses="0", line_6_standard_mileage="0",
                        line_7a_total_miles="0", line_7b_business_miles="0", line_8a_vehicle_costs="0", line_8b_vehicle_depreciation="0",
                        line_11_parking="0", line_12_travel="0", line_13_meals="0", line_14_entertainment="0", line_16_miscellaneous="0",
                        work_area_questions_all_yes=False, work_area_costs="0", work_area_percent="0", office_supplies="0", miles_moved_test="0",
                        line_18_moving_transport="0", line_19_moving_travel="0", education_required_by_employer=False,
                        education_for_entry_or_new_job=False, line_21_tuition="0", line_22_course_materials="0", line_23_education_travel="0",
                        line_25_depreciation="0", reimbursements="0", reviewed=False):
    """`line_6_standard_mileage` is the dollar amount (miles times the federal rate). `work_area_percent` is 0 to 100."""
    require_state_package("PA")
    l = entered("PA Schedule UE", locals())
    more = entered("PA Schedule UE", {"line_1_x": work_area_costs, "line_2_x": office_supplies, "line_3_x": miles_moved_test, "line_4_x": reimbursements,
                                      "reviewed": True})
    percent = Decimal(str(work_area_percent or 0))
    if not 0 <= percent <= 100:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE the work area percent must be from 0 to 100.", "PA Schedule UE the work area percent must be from 0 to 100.")
    if l["6"] and (l["8a"] or l["8b"]):
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE takes the standard mileage rate or the actual vehicle costs, not both.", "PA Schedule UE takes the standard mileage rate or the actual vehicle costs, not both.")
    if l["7b"] > l["7a"]:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE business miles cannot be more than total miles.", "PA Schedule UE business miles cannot be more than total miles.")
    if (more["1"] or more["2"]) and not work_area_questions_all_yes:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE work area costs need a yes to all three questions.", "PA Schedule UE work area costs need a yes to all three questions.")
    if (l["18"] or l["19"]) and more["3"] < 35:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE moving costs need a move of at least 35 miles on line E3.", "PA Schedule UE moving costs need a move of at least 35 miles on line E3.")
    if (l["21"] or l["22"] or l["23"]) and (not education_required_by_employer or education_for_entry_or_new_job):
        raise refuse('State PA Schedules', 'n/a', "PA Schedule UE education costs are allowed only when the employer or law requires them for the present job "
                         "and they do not meet entry requirements or lead to a new business.", "PA Schedule UE education costs are allowed only when the employer or law requires them for the present job "
                         "and they do not meet entry requirements or lead to a new business.")
    l["5"] = total(l, "1", "2", "3", "4")
    share = ratio(l["7b"], l["7a"], 6)
    l["9"] = l["8a"] + l["8b"]
    if l["9"] and not l["7a"]:
        raise refuse('State PA Schedules', '7a', "PA Schedule UE actual vehicle costs need the miles on lines 7a and 7b.", "PA Schedule UE actual vehicle costs need the miles on lines 7a and 7b.")
    l["7c"], l["10"] = share, whole(l["9"] * share)
    l["15"] = total(l, "6", "10", "11", "12", "13", "14")
    l["wi"], l["wj"], l["wk"], l["wl"] = more["1"], percent, whole(more["1"] * percent / 100), more["2"]
    l["17"] = l["wk"] + l["wl"]
    l["20"] = l["18"] + l["19"]
    l["24"] = total(l, "21", "22", "23")
    for letter, line in zip("abcdefg", ("5", "15", "16", "17", "20", "24", "25")):
        l[letter] = l[line]
    l["h"], l["i"] = total(l, *"abcdefg"), more["4"]
    l["j"] = l["h"] - l["i"]
    l["to_pa40_line_1b"], l["to_pa40_line_1a"] = max(ZERO, l["j"]), max(ZERO, -l["j"])
    return l


def compute_schedule_sp(*, married_filing_separately=False, married=False, dependent_children=0, claimed_as_dependent=False,
                        line_1_pa_taxable_income="0", line_2_nontaxable_interest_gains="0", line_3_alimony="0", line_4_insurance_inheritance="0",
                        line_5_gifts_awards="0", line_6_non_pa_income="0", line_7_military="0", line_8_residence_gain="0",
                        line_9_educational_assistance="0", line_10_foster_care_cash="0", line_12_tax_pa40_line_12="0",
                        line_13_resident_credit="0", spouse_eligibility=None, reviewed=False):
    """`spouse_eligibility` maps lines 1-10 to the spouse's amounts (column C) when married filing separately."""
    require_state_package("PA")
    own = entered("PA Schedule SP", locals())
    if spouse_eligibility and not married_filing_separately:
        raise refuse('State PA Schedules', 'n/a', "PA Schedule SP column C is only for married persons filing separately; a joint return uses column A.", "PA Schedule SP column C is only for married persons filing separately; a joint return uses column A.")
    boxes = {str(n): own[str(n)] for n in range(1, 11)}
    column_c = {}
    for line, value in (spouse_eligibility or {}).items():
        line = str(line)
        if line not in boxes:
            raise refuse('State PA Schedules', 'see message', f"PA Schedule SP has no eligibility income line {line}.", f"PA Schedule SP has no eligibility income line {line}.")
        column_c[line] = entered("PA Schedule SP", {f"line_{line}_x": value, "reviewed": True})[line]
    combined = {k: str(v + column_c.get(k, ZERO)) for k, v in boxes.items()}
    found = schedule_sp(eligibility_income=combined, tax_line_12=str(own["12"]), resident_credit_line_22=str(own["13"]),
                        married=married or married_filing_separately, dependent_children=dependent_children, claimed_as_dependent=claimed_as_dependent,
                        reviewed=True)
    if not married_filing_separately:
        return found
    # Columns B and C have their own boxes on the form.
    out = {k + "b": v for k, v in boxes.items()} | {k + "c": column_c.get(k, ZERO) for k in boxes}
    return out | {n + "s": found[n] for n in ("11", "12", "13", "14", "15", "16")}
