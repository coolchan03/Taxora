"""PA-40 schedules, 2025. Amounts are synthetic and worked by hand from each schedule's printed lines."""
import inspect

import pytest

from taxora import state_pa_schedules as pa


def test_schedule_a_and_b_lines():
    r = pa.compute_schedule_a(line_1_federal_interest="1000.49", line_2_tax_exempt_interest="200", line_7_us_obligations="300", line_15_pa_k1="50",
                              reviewed=True)
    assert (r["4"], r["9"], r["10"], r["16"]) == (1200, 300, 900, 950)
    r = pa.compute_schedule_b(line_1_federal_dividends="500", line_3_pa_exempt_interest_dividends="100", line_7_exempt_interest_dividends="120",
                              line_9a_section_965_total="90", line_9b_received_before="30", line_9c_received_this_year="40",
                              line_10_capital_gain_distributions="60", reviewed=True)
    assert (r["5"], r["6"], r["12"]) == (100, 400, 620)
    with pytest.raises(ValueError, match="line 16 cannot be negative"):
        pa.compute_schedule_a(line_7_us_obligations="1", reviewed=True)
    with pytest.raises(ValueError, match="line 12 cannot be negative"):
        pa.compute_schedule_b(line_2_federal_k1="1", reviewed=True)
    with pytest.raises(ValueError, match="more than line 9a"):
        pa.compute_schedule_b(line_9c_received_this_year="1", reviewed=True)


def test_schedule_d_loss_and_distribution_floor():
    r = pa.compute_schedule_d(sales_price="5000", cost_or_basis="7500", corporation_distribution="100", basis_in_stock="400", line_7_pa_k1="-200",
                              line_11_insurance_exchange="1000", reviewed=True)
    assert (r["3"], r["5"], r["12"]) == (-2500, 0, -1700)


def test_schedule_e_short_term_is_kept_off_line_25():
    r = pa.compute_schedule_e(line_1_rent="12000", line_7_insurance="1000", line_14_taxes="3000", line_24_pa_k1="-500", reviewed=True)
    assert (r["19"], r["20"], r["21"], r["23"], r["25"]) == (4000, 8000, 0, 8000, 7500)
    r = pa.compute_schedule_e(rented_under_30_days=True, line_1_rent="1000", line_12_repairs="1500", reviewed=True)
    assert (r["21"], r["22"], r["23"], r["25"]) == (500, -500, 0, 0)
    with pytest.raises(ValueError, match="not both"):
        pa.compute_schedule_e(line_1_rent="1", line_2_royalties="1", reviewed=True)


def test_schedule_o_limits_each_person_to_own_income():
    r = pa.compute_schedule_o(tuition_529_taxpayer=["19000", "5000"], line_6d_health_savings_spouse="4000", line_7c_student_loan_interest_taxpayer="2500",
                              line_9c_income_taxpayer="60000", line_9d_income_spouse="1500", reviewed=True)
    assert (r["8c"], r["8d"], r["10c"], r["10d"], r["11"]) == (26500, 4000, 26500, 1500, 28000)
    with pytest.raises(ValueError, match=r"\$19,000 per beneficiary"):
        pa.compute_schedule_o(tuition_529_spouse="19001", reviewed=True)
    with pytest.raises(ValueError, match="all ABLE accounts"):
        pa.compute_schedule_o(able_taxpayer=["10000", "10000"], reviewed=True)
    with pytest.raises(ValueError, match=r"\$2,500"):
        pa.compute_schedule_o(line_7c_student_loan_interest_taxpayer="1500", line_7d_student_loan_interest_spouse="1001", reviewed=True)


def test_schedule_j_and_t():
    assert pa.compute_schedule_j(line_1_estates_and_trusts="10", line_2_partnership_and_s_corporation="5", reviewed=True)["3"] == 15
    r = pa.compute_schedule_t(line_1a_w2g_winnings_taxpayer="3000", line_4a_wagers_taxpayer="4000", line_2b_other_winnings_spouse="700",
                              line_4b_wagers_spouse="200", reviewed=True)
    assert (r["5a"], r["5b"], r["6"]) == (0, 500, 500)


def test_schedule_ue_actual_vehicle_and_reimbursement():
    r = pa.compute_schedule_ue(line_1_union_dues="600", line_7a_total_miles="15000", line_7b_business_miles="5000", line_8a_vehicle_costs="2400",
                               line_8b_vehicle_depreciation="600", work_area_questions_all_yes=True, work_area_costs="8000", work_area_percent="12.5",
                               office_supplies="100", reimbursements="3000", reviewed=True)
    # ratio .333333 x 3,000 = 1,000 (999.999); work area 1,000 + 100; H = 600 + 1,000 + 1,100
    assert (r["7c"], r["10"], r["17"], r["h"], r["j"], r["to_pa40_line_1a"], r["to_pa40_line_1b"]) == (
        pa.Decimal("0.333333"), 1000, 1100, 2700, -300, 300, 0)


@pytest.mark.parametrize("entries, message", [
    ({"line_6_standard_mileage": "1", "line_8a_vehicle_costs": "1"}, "not both"),
    ({"line_7b_business_miles": "1"}, "more than total miles"),
    ({"line_8a_vehicle_costs": "1"}, "need the miles"),
    ({"work_area_costs": "1"}, "yes to all three"),
    ({"work_area_percent": "101"}, "0 to 100"),
    ({"line_18_moving_transport": "1", "miles_moved_test": "34"}, "35 miles"),
    ({"line_21_tuition": "1"}, "education costs"),
])
def test_schedule_ue_refusals(entries, message):
    with pytest.raises(ValueError, match=message):
        pa.compute_schedule_ue(**entries, reviewed=True)


def test_schedule_sp_columns():
    r = pa.compute_schedule_sp(line_1_pa_taxable_income="6700", line_12_tax_pa40_line_12="206", reviewed=True)
    assert (r["11"], r["15"], r["16"]) == (6700, pa.Decimal("0.9"), 185)
    r = pa.compute_schedule_sp(married_filing_separately=True, line_1_pa_taxable_income="8000", spouse_eligibility={"1": "5000", "3": "100"},
                               line_12_tax_pa40_line_12="246", reviewed=True)
    # 13,100 is 100 over 13,000: one step, 90%
    assert (r["1b"], r["1c"], r["11s"], r["15s"], r["16s"]) == (8000, 5000, 13100, pa.Decimal("0.9"), 221)
    with pytest.raises(ValueError, match="column C"):
        pa.compute_schedule_sp(spouse_eligibility={"1": "1"}, reviewed=True)
    with pytest.raises(ValueError, match="no eligibility income line 11"):
        pa.compute_schedule_sp(married_filing_separately=True, spouse_eligibility={"11": "1"}, reviewed=True)


FUNCTIONS = [f for n, f in inspect.getmembers(pa, inspect.isfunction) if n.startswith("compute_")]


@pytest.mark.parametrize("function", FUNCTIONS, ids=lambda f: f.__name__)
def test_unreviewed_negative_and_switched_off_are_refused(function, monkeypatch):
    with pytest.raises(ValueError, match="must be reviewed"):
        function()
    box = next(n for n in inspect.signature(function).parameters if n.startswith("line_") and not n.startswith("line_6_prop"))
    with pytest.raises(ValueError, match="cannot be negative"):
        function(**{box: "-5"}, reviewed=True)
    monkeypatch.setenv("TAXORA_STATES", "")
    with pytest.raises(ValueError, match="not active"):
        function(reviewed=True)
