"""Pennsylvania 2025 PA-40 schedules A, B, C, C-1, D, E, G-L, J, NRH, O, OC, SP, T and UE: line arithmetic for one filer's schedule.

Sources (pinned in data/pa-2025-sources-sha256.json): the 2025 schedule PDFs a, b, d, e, j, t, ue, 2025_pa-40o,
2025_pa-40sp and 2025_pa-40_pa-41oc, and the official current pa.gov files c.pdf (PA-40 C (EX) 03-26 (FI)), nrh.pdf
(PA-40 NRH (EX) 03-24 (FI)) and g-l.pdf (PA-40/PA-41/PA-20S/PA-65 G-L (EX) MOD 03-24 (FI)). Only Schedule OC has a
separate 2025-folder URL; the department posts the other three only as its current forms for the 2025 return.

  C 1c = 1a - 1b; 3 = 1c - 2; 5 = 3 + 4; 37 = up to ten other expense amounts (37a-37j); 38 = lines 6-36 plus 37;
    39 = 5 - 38 (PA-40 line 4). Schedule C-1: 2c = 2a - 2b; 6 = 1 + 2c + 3 + 4 + 5; 8 = 6 - 7 (Schedule C line 2).
  G-L one other state per schedule. Section I Column C = the lesser of Columns A and B, or zero when either is a loss
    (net compensation uses the same lesser rule); line 3 = the Column C lines 2c-2j; 4c = the lesser of 4a and 4b.
    Section III line 3 = line 3 / Column B total to six decimals; when below 1.000000, line 4 = 1 - line 3 to six
    decimals, line 5 = line 4 x 4c and goes to Section I line 4d; 4e = 4c - 4d; 5 = line 3 x 3.07%; 6 = the lesser of
    4e and 5 (PA-40 line 22; PA-41 line 15). The PA-40 line 10 other deduction is prorated across the positive classes
    by the worksheet (each class / positive total to six decimals, times the deduction, subtracted from the class).
  NRH Part A fraction = PA days / working days (line 1 less lines 2a-2c), six decimals; Part B fraction = PA volume /
    total volume, six decimals. Part C line 12 = W-2 compensation x the chosen fraction; Part D line 16 = Schedule UE
    expenses x the fraction; Part E line 20 = 17 + 18 + 19, line 19 = reimbursements not in the W-2 x the fraction,
    line 22 = 20 - 21 (PA-40 line 1c). Section II: each factor ratio (six decimals), line 4 = their sum, line 5 =
    line 4 / the number of factors with a total-everywhere amount, line 7 = net profits x line 5 (PA-40 line 4).
  OC 2025 form: up to ten restricted credits with a credit type abbreviation from its list (JCTC, RDTC, FPTC, KIZC,
    REAP, NAPC, EITC, OSTC, KSDZ, HPTC, OBMD, CRER, MDTC, EEEP, VGPC, WDTC, MITC, RMTC, BFTC, ALDP, HOTC, ECTC, SAAB)
    and award source CY, PT, PA or CO; line 11 = the total claim amounts (PA-40 line 23; PA-41 line 16).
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
Refused for the added schedules: more than ten credit entries or other expense lines, an unknown credit type, award
source or awardee ID type, both a Schedule C-1 result and an entered line 2, both NRH apportionment bases, a G-L
schedule without positive other-state income in Column B, a Section III ratio above 1.000000, or line 10 deductions
more than the positive PA class amounts.
Not built: Schedules D-1, D-71, 19, DC and F, and the Schedule C-2 depreciation table (lines 13a and 13b are entered).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora.money import money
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


SIX_PLACES = Decimal("0.000001")
PA_RATE = Decimal("0.0307")
CREDIT_TYPES = frozenset("JCTC RDTC FPTC KIZC REAP NAPC EITC OSTC KSDZ HPTC OBMD CRER MDTC EEEP VGPC WDTC MITC RMTC "
                        "BFTC ALDP HOTC ECTC SAAB".split())
AWARD_SOURCES = frozenset(("CY", "PT", "PA", "CO"))
AWARDEE_ID_TYPES = frozenset(("SSN", "FEIN"))


def _amount(prefix, label, value, negative=False):
    """A whole-dollar amount; negative values are refused unless `negative` is true."""
    if value in (None, ""):
        value = "0"
    elif isinstance(value, (Decimal, int)) and not isinstance(value, bool):
        value = str(value)
    amount = whole(money(value))
    if amount < 0 and not negative:
        message = f"{prefix} {label} cannot be negative."
        raise refuse('State PA Schedules', 'see message', message, message)
    return amount


def _six_digits(top, bottom):
    """top / bottom rounded half up to six decimal places (the forms ask for at least six places)."""
    return (Decimal(top) / Decimal(bottom)).quantize(SIX_PLACES, rounding=ROUND_HALF_UP)


def compute_schedule_c1(*, line_1_inventory_beginning="0", line_2a_purchases="0", line_2b_withdrawals="0", line_3_cost_of_labor="0",
                        line_4_materials_and_supplies="0", line_5_other_costs="0", line_7_inventory_end="0", reviewed=False):
    """PA Schedule C-1 (Cost of Goods Sold): lines 1-8; line 8 goes on PA Schedule C line 2."""
    require_state_package("PA")
    l = entered("PA Schedule C-1", locals())
    l["2c"] = l["2a"] - l["2b"]
    l["6"] = total(l, "1", "2c", "3", "4", "5")
    l["8"] = l["6"] - l["7"]
    return l


def compute_schedule_c(*, line_1a_gross_receipts="0", line_1b_returns_and_allowances="0", line_2_cost_of_goods_sold="0",
                       line_4_other_income="0", line_6_advertising="0", line_7_amortization="0", line_8_bad_debts="0",
                       line_9_bank_charges="0", line_10_car_and_truck="0", line_11_commissions="0", line_12_depletion="0",
                       line_13a_regular_depreciation="0", line_13b_section_179_expense="0", line_14_dues_and_publications="0",
                       line_15_employee_benefit_programs="0", line_16_freight="0", line_17_insurance="0",
                       line_18_interest_on_business_debt="0", line_19_laundry_and_cleaning="0", line_20_legal_and_professional="0",
                       line_21_management_fees="0", line_22_office_supplies="0", line_23_pension_and_profit_sharing="0",
                       line_24_postage="0", line_25_rent_on_business_property="0", line_26_repairs="0",
                       line_27_subcontractor_fees="0", line_28_supplies="0", line_29_taxes="0", line_30_telephone="0",
                       line_31_travel_and_entertainment="0", line_32_utilities="0", line_33_wages="0",
                       line_34_idc_current_expensing="0", line_35_idc_amortization="0", line_36_start_up_costs="0",
                       other_expenses=None, schedule_c1=None, reviewed=False):
    """PA Schedule C (sole proprietorship): lines 1a-39; line 39 goes on PA-40 line 4 (a loss is negative).

    `other_expenses` is one amount, a list of up to ten amounts (form lines 37a-37j), or a mapping of labels to amounts.
    `schedule_c1` is a Schedule C-1 result (its line 8 becomes line 2); do not also enter line 2.
    """
    require_state_package("PA")
    l = entered("PA Schedule C", locals())
    if schedule_c1 is not None:
        if l["2"]:
            message = "PA Schedule C line 2 takes the Schedule C-1 line 8 amount or an entered amount, not both."
            raise refuse('State PA Schedules', '2', message, message)
        if not isinstance(schedule_c1, dict) or "8" not in schedule_c1:
            message = "PA Schedule C needs a Schedule C-1 result with its line 8."
            raise refuse('State PA Schedules', '2', message, message)
        l["2"] = _amount("PA Schedule C", "line 2 from Schedule C-1 line 8", schedule_c1["8"], negative=True)
    if other_expenses is None:
        items = []
    elif isinstance(other_expenses, dict):
        items = list(other_expenses.values())
    elif isinstance(other_expenses, (list, tuple)):
        items = list(other_expenses)
    else:
        items = [other_expenses]
    if len(items) > 10:
        message = "PA Schedule C has ten lines for other expenses (37a through 37j); combine lines or attach a statement."
        raise refuse('State PA Schedules', '37', message, message)
    l["37"] = sum((_amount("PA Schedule C", f"line 37{chr(97 + i)} other expenses", item) for i, item in enumerate(items)), ZERO)
    l["1c"] = l["1a"] - l["1b"]
    l["3"] = l["1c"] - l["2"]
    l["5"] = l["3"] + l["4"]
    expense_lines = ("6", "7", "8", "9", "10", "11", "12", "13a", "13b", "14", "15", "16", "17", "18", "19", "20",
                     "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36")
    l["38"] = sum((l[line] for line in expense_lines), ZERO) + l["37"]
    l["39"] = l["5"] - l["38"]
    l["to_pa40_line_4"] = l["39"]
    return l


GL_SIGNED_CLASSES = ("2f", "2g", "2h", "2i", "2j")
GL_CLASSES = ("2d", "2e", "2f", "2g", "2h", "2i", "2j")


def compute_schedule_gl(*, line_2a_compensation_pa="0", line_2a_compensation_other="0", line_2b_unreimbursed_expenses_pa="0",
                        line_2d_interest_pa="0", line_2d_interest_other="0", line_2e_dividends_pa="0", line_2e_dividends_other="0",
                        line_2f_business_pa="0", line_2f_business_other="0", line_2g_capital_gain_pa="0", line_2g_capital_gain_other="0",
                        line_2h_rents_pa="0", line_2h_rents_other="0", line_2i_estate_trust_pa="0", line_2i_estate_trust_other="0",
                        line_2j_gambling_pa="0", line_2j_gambling_other="0", line_4a_tax_due_other_state="0",
                        line_4b_tax_paid_other_state="0", pa40_line_10_other_deductions="0", reviewed=False):
    """PA Schedule G-L (resident credit for taxes paid to one other state), Sections I and III.

    `pa40_line_10_other_deductions` is the filer's PA-40 line 10 amount. The per-class PA inputs are the amounts from
    PA-40 lines 1c through 8 (or PA-41 lines 1-6) before that deduction; the worksheet reduces each positive class by
    its share of the deduction. Section II (source columns A-E) is a worksheet of typed sources, not calculated here.
    When more than one other state taxed the same class, the instructions require a separate secondary reduction of
    the other-state income; callers must apply it before using this function for each state.
    """
    require_state_package("PA")
    if not reviewed:
        message = "PA Schedule G-L input must be reviewed."
        raise refuse('State PA Schedules', 'n/a', message, message)

    def amt(label, value, negative=False):
        return _amount("PA Schedule G-L", label, value, negative)

    comp_pa = amt("line 2a compensation (Column A)", line_2a_compensation_pa)
    comp_other = amt("line 2a compensation (Column B)", line_2a_compensation_other)
    expenses_pa = amt("line 2b unreimbursed business expenses (Column A)", line_2b_unreimbursed_expenses_pa)
    pa = {
        "2d": amt("line 2d interest (Column A)", line_2d_interest_pa),
        "2e": amt("line 2e dividends (Column A)", line_2e_dividends_pa),
        "2f": amt("line 2f business income (Column A)", line_2f_business_pa, True),
        "2g": amt("line 2g capital gain (Column A)", line_2g_capital_gain_pa, True),
        "2h": amt("line 2h rents and royalties (Column A)", line_2h_rents_pa, True),
        "2i": amt("line 2i estate or trust income (Column A)", line_2i_estate_trust_pa, True),
        "2j": amt("line 2j gambling winnings (Column A)", line_2j_gambling_pa, True),
    }
    other = {
        "2d": amt("line 2d interest (Column B)", line_2d_interest_other),
        "2e": amt("line 2e dividends (Column B)", line_2e_dividends_other),
        "2f": amt("line 2f business income (Column B)", line_2f_business_other, True),
        "2g": amt("line 2g capital gain (Column B)", line_2g_capital_gain_other, True),
        "2h": amt("line 2h rents and royalties (Column B)", line_2h_rents_other, True),
        "2i": amt("line 2i estate or trust income (Column B)", line_2i_estate_trust_other, True),
        "2j": amt("line 2j gambling winnings (Column B)", line_2j_gambling_other, True),
    }
    other_deductions = amt("PA-40 line 10 other deductions", pa40_line_10_other_deductions)
    if expenses_pa > comp_pa:
        message = "PA Schedule G-L line 2b unreimbursed business expenses cannot be more than line 2a compensation."
        raise refuse('State PA Schedules', '2b', message, message)
    classes_pa = dict(pa, **{"2c": comp_pa - expenses_pa})
    if other_deductions > 0:
        positive_total = sum((max(ZERO, value) for value in classes_pa.values()), ZERO)
        if positive_total <= 0:
            message = "PA Schedule G-L PA-40 line 10 other deductions need a positive PA income amount on lines 1c through 8."
            raise refuse('State PA Schedules', '10', message, message)
        if other_deductions > positive_total:
            message = "PA Schedule G-L PA-40 line 10 other deductions cannot be more than the positive PA income on lines 1c through 8."
            raise refuse('State PA Schedules', '10', message, message)
        limited = {}
        for line, value in classes_pa.items():
            if value > 0:
                share = _six_digits(value, positive_total)
                limited[line] = value - whole(Decimal(other_deductions) * share)
            else:
                limited[line] = value
        classes_pa = limited
    l = {"2a_A": comp_pa, "2a_B": comp_other, "2b_A": expenses_pa, "2c_A": classes_pa["2c"], "2c_B": comp_other}
    l["2c_C"] = min(l["2c_A"], l["2c_B"])
    for line in GL_CLASSES:
        a, b = classes_pa[line], other[line]
        l[f"{line}_A"] = a
        l[f"{line}_B"] = b
        l[f"{line}_C"] = ZERO if a < 0 or b < 0 else min(a, b)
    l["3"] = sum((l[f"{line}_C"] for line in ("2c",) + GL_CLASSES), ZERO)
    l["4a"] = amt("line 4a tax due or assessed in the other state", line_4a_tax_due_other_state)
    l["4b"] = amt("line 4b tax paid in the other state", line_4b_tax_paid_other_state)
    l["4c"] = min(l["4a"], l["4b"])
    other_total = sum((other[line] for line in GL_CLASSES), ZERO) + comp_other
    if other_total <= 0:
        message = "PA Schedule G-L needs positive income subject to tax in the other state on lines 2c through 2j, Column B."
        raise refuse('State PA Schedules', 's3_2', message, message)
    next_ratio = Decimal(l["3"]) / Decimal(other_total)
    if next_ratio > 1:
        message = "PA Schedule G-L Section III line 3 cannot be more than 1.000000; check a loss in Column B."
        raise refuse('State PA Schedules', 's3_3', message, message)
    l["s3_1"] = l["3"]
    l["s3_2"] = other_total
    l["s3_3"] = next_ratio.quantize(SIX_PLACES, rounding=ROUND_HALF_UP)
    if l["s3_3"] == Decimal("1.000000"):
        l["s3_4"] = ZERO
        l["s3_5"] = ZERO
    else:
        l["s3_4"] = Decimal("1.000000") - l["s3_3"]
        l["s3_5"] = whole(l["s3_4"] * Decimal(l["4c"]))
    l["4d"] = l["s3_5"]
    l["4e"] = l["4c"] - l["4d"]
    l["5"] = whole(Decimal(l["3"]) * PA_RATE)
    l["6"] = min(l["4e"], l["5"])
    return l


def compute_schedule_nrh(*, line_1_total_days="0", line_2a_nonworking_weekends="0", line_2b_nonworking_sick="0",
                         line_2c_nonworking_vacation="0", line_4_days_worked_in_pa="0", line_6_total_business_volume="0",
                         line_7_pa_business_volume="0", line_9_gross_compensation="0", line_13_total_employee_expenses="0",
                         line_17_correct_pa_compensation="0", reimbursements="0", property_everywhere="0",
                         property_within_pa="0", wages_everywhere="0", wages_within_pa="0", sales_everywhere="0",
                         sales_within_pa="0", net_profits="0", reviewed=False):
    """PA Schedule NRH (nonresident apportionment): Section I Parts A-E (lines 1-22) and Section II (lines 1-7).

    Section I uses exactly one basis: the working-day basis (lines 1-4, Part A) or the business-volume basis
    (lines 6-7, Part B). `reimbursements` is the total reimbursement not included in the W-2; line 19 is that amount
    times the chosen fraction. Line 22 goes on PA-40 line 1c. Section II is optional; its line 7 goes on PA-40 line 4
    and may be a loss. Section II keys are s2_* (columns A, B, C for lines 1-3, then lines 4-7).
    """
    require_state_package("PA")
    l = entered("PA Schedule NRH", locals())
    working_day = any(l[key] for key in ("1", "2a", "2b", "2c", "4"))
    business_volume = bool(l["6"] or l["7"])
    if working_day and business_volume:
        message = "PA Schedule NRH cannot use both the working-day basis and the business-volume basis."
        raise refuse('State PA Schedules', 'n/a', message, message)
    if not working_day and not business_volume:
        message = "PA Schedule NRH needs either the working-day basis (Part A) or the business-volume basis (Part B)."
        raise refuse('State PA Schedules', 'n/a', message, message)
    if working_day:
        if l["1"] <= 0:
            message = "PA Schedule NRH line 1 total days in the tax year must be more than zero."
            raise refuse('State PA Schedules', '1', message, message)
        l["2"] = total(l, "2a", "2b", "2c")
        if l["2"] >= l["1"]:
            message = "PA Schedule NRH line 2 nonworking days must be less than line 1 total days in the tax year."
            raise refuse('State PA Schedules', '2', message, message)
        l["3"] = l["1"] - l["2"]
        if l["4"] > l["3"]:
            message = "PA Schedule NRH line 4 days worked in Pennsylvania cannot be more than line 3 total days worked."
            raise refuse('State PA Schedules', '4', message, message)
        l["5"] = ratio(l["4"], l["3"], 6)
        l["8"] = ZERO
    else:
        if l["6"] <= 0:
            message = "PA Schedule NRH line 6 total volume of business must be more than zero."
            raise refuse('State PA Schedules', '6', message, message)
        if l["7"] > l["6"]:
            message = "PA Schedule NRH line 7 business transacted in Pennsylvania cannot be more than line 6 total volume."
            raise refuse('State PA Schedules', '7', message, message)
        l["8"] = ratio(l["7"], l["6"], 6)
        for key in ("1", "2a", "2b", "2c", "2", "3", "4", "5"):
            l[key] = ZERO
    fraction = l["5"] if working_day else l["8"]
    l["10"] = l["5"]
    l["11"] = l["8"]
    l["12"] = whole(Decimal(l["9"]) * fraction)
    l["14"] = l["5"]
    l["15"] = l["8"]
    l["16"] = whole(Decimal(l["13"]) * fraction)
    reimb = _amount("PA Schedule NRH", "reimbursements not included in the W-2", reimbursements)
    l["18"] = l["12"]
    l["19"] = whole(Decimal(reimb) * fraction)
    l["20"] = l["17"] + l["18"] + l["19"]
    l["21"] = l["16"]
    l["22"] = l["20"] - l["21"]
    if l["22"] < 0:
        message = "PA Schedule NRH line 21 apportioned employee business expenses cannot be more than line 20 total PA gross-taxable compensation."
        raise refuse('State PA Schedules', '22', message, message)
    l["to_pa40_line_1c"] = l["22"]
    factors = (
        ("1", "real estate and tangible property", _amount("PA Schedule NRH", "Section II line 1 property everywhere", property_everywhere),
         _amount("PA Schedule NRH", "Section II line 1 property within Pennsylvania", property_within_pa)),
        ("2", "wages and compensation", _amount("PA Schedule NRH", "Section II line 2 wages everywhere", wages_everywhere),
         _amount("PA Schedule NRH", "Section II line 2 wages within Pennsylvania", wages_within_pa)),
        ("3", "sales", _amount("PA Schedule NRH", "Section II line 3 sales everywhere", sales_everywhere),
         _amount("PA Schedule NRH", "Section II line 3 sales within Pennsylvania", sales_within_pa)),
    )
    applied = 0
    for number, label, everywhere, within in factors:
        if within > everywhere:
            message = f"PA Schedule NRH Section II {label} within Pennsylvania cannot be more than everywhere."
            raise refuse('State PA Schedules', f's2_{number}', message, message)
        l[f"s2_{number}_A"], l[f"s2_{number}_B"] = everywhere, within
        l[f"s2_{number}_C"] = ratio(within, everywhere, 6) if everywhere > 0 else ZERO
        if everywhere > 0:
            applied += 1
    l["s2_4"] = l["s2_1_C"] + l["s2_2_C"] + l["s2_3_C"]
    profits = _amount("PA Schedule NRH", "Section II line 6 net profits", net_profits, negative=True)
    if not applied:
        if profits:
            message = "PA Schedule NRH Section II line 6 net profits needs at least one factor with a total everywhere amount on lines 1 through 3."
            raise refuse('State PA Schedules', 's2_6', message, message)
        l["s2_5"] = ZERO
    else:
        l["s2_5"] = _six_digits(l["s2_4"], Decimal(applied))
    l["s2_6"] = profits
    l["s2_7"] = whole(Decimal(profits) * l["s2_5"])
    l["to_pa40_line_4"] = l["s2_7"]
    return l


def compute_schedule_oc(*, line_claims=None, reviewed=False):
    """PA-40/PA-41 Schedule OC (2025 Other Credits): up to ten restricted credits and the line 11 total.

    `line_claims` is one claim amount, a list of up to ten entries, or a mapping of line numbers to entries. An entry
    is either a claim amount or a mapping with `claim_amount` and optional `credit_type` (a 2025 Schedule OC
    abbreviation), `award_source` (CY, PT, PA or CO), `awardee_id_type` (SSN or FEIN), `awardee_tax_id`, `award_number`
    and `award_date`. The line 11 total goes on PA-40 line 23 or PA-41 line 16.
    """
    require_state_package("PA")
    if not reviewed:
        message = "PA Schedule OC input must be reviewed."
        raise refuse('State PA Schedules', 'n/a', message, message)
    if line_claims is None:
        message = "PA Schedule OC needs at least one credit entry on lines 1 through 10."
        raise refuse('State PA Schedules', 'n/a', message, message)
    if isinstance(line_claims, dict):
        entries = list(line_claims.values())
    elif isinstance(line_claims, (list, tuple)):
        entries = list(line_claims)
    else:
        entries = [line_claims]
    if not 1 <= len(entries) <= 10:
        message = "PA Schedule OC has lines 1 through 10 for other credits; enter 1 to 10 credit entries."
        raise refuse('State PA Schedules', 'n/a', message, message)
    allowed = {"credit_type", "claim_amount", "award_source", "awardee_id_type", "awardee_tax_id", "award_number", "award_date"}
    l, total_claim = {}, ZERO
    for number, entry in enumerate(entries, 1):
        if isinstance(entry, dict):
            unknown = sorted(set(entry) - allowed)
            if unknown:
                message = f"PA Schedule OC line {number} has an unknown credit field: {', '.join(unknown)}."
                raise refuse('State PA Schedules', str(number), message, message)
            if "claim_amount" not in entry:
                message = f"PA Schedule OC line {number} needs a claim_amount."
                raise refuse('State PA Schedules', str(number), message, message)
            amount = _amount("PA Schedule OC", f"line {number} claim amount", entry["claim_amount"])
            kind = str(entry.get("credit_type", "") or "").strip().upper()
            if kind and kind not in CREDIT_TYPES:
                message = f"PA Schedule OC line {number} credit type must be an abbreviation printed on the 2025 schedule."
                raise refuse('State PA Schedules', str(number), message, message)
            source = str(entry.get("award_source", "") or "").strip().upper()
            if source and source not in AWARD_SOURCES:
                message = f"PA Schedule OC line {number} award source must be CY, PT, PA or CO."
                raise refuse('State PA Schedules', str(number), message, message)
            id_type = str(entry.get("awardee_id_type", "") or "").strip().upper()
            if id_type and id_type not in AWARDEE_ID_TYPES:
                message = f"PA Schedule OC line {number} awardee ID type must be SSN or FEIN."
                raise refuse('State PA Schedules', str(number), message, message)
        else:
            amount = _amount("PA Schedule OC", f"line {number} claim amount", entry)
        l[str(number)] = amount
        total_claim += amount
    for number in range(len(entries) + 1, 11):
        l[str(number)] = ZERO
    l["11"] = total_claim
    return l
