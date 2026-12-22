"""Hand-checked 2026 calculations from the pinned 2026 form faces."""
from decimal import Decimal as D

import pytest

from taxora.form4137_unreported_tips import unreported_tips
from taxora.form4684_section_a import event, summary
from taxora.form4684_section_b import casualty, part2
from taxora.form4952 import investment_interest
from taxora.form4972 import figure
from taxora.form5695_residential_energy import carryforward_2026
from taxora.form6252 import form6252, route
from taxora.form6781_section1256 import form6781
from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
from taxora.form8606_part3_roth import conversion_only, roth_distributions, traditional_ira
from taxora.form8824_part3 import part3
from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
from taxora.form8880_savers_credit import applicable_decimal, savers_credit
from taxora.form8919_uncollected import uncollected_tax
from taxora.form8959 import form8959


def test_8606_parts_i_ii_and_iii():
    r = traditional_ira(nondeductible_contributions="7000", prior_basis="3000", year_end_value="30000",
                        distributions="5000", converted="5000", reviewed=True)
    # 10,000 / 40,000 = 0.25
    assert (r["line10"], r["line11"], r["line12"], r["line14"]) == (D("0.25000"), D("1250.00"), D("1250.00"), D("7500.00"))
    assert r["form_1040_line_4b"] == D("7500.00")
    assert traditional_ira(nondeductible_contributions="100", reviewed=True)["line14"] == D("100.00")
    assert conversion_only(converted="900", basis_in_converted="100", reviewed=True)["line18"] == D("800.00")
    r = roth_distributions(line19="12000", homebuyer_expenses="0", prior_homebuyer_distributions="0",
                           roth_contribution_basis="5000", conversion_basis="2000", reviewed=True, tax_year=2026)
    assert r["line25c"] == D("5000.00")
    with pytest.raises(ValueError):
        traditional_ira(reviewed=True, tax_year=2025)


def test_5695_2026_carryforward():
    r = carryforward_2026(carryforward_from_2025="2500", limit_line2="1800", reviewed=True)
    assert (r["line3"], r["line4"]) == (D("1800.00"), D("700.00"))


def test_8880_2026_table():
    assert applicable_decimal(D("24250"), "single", 2026) == D("0.5")
    assert applicable_decimal(D("24250"), "single", 2025) == D("0.2")
    assert applicable_decimal(D("80500.01"), "mfj", 2026) == D("0.0")
    r = savers_credit(filing_status="single", persons={"a": {"iras": "3000", "deferrals": "0", "eligible": True}},
                      line4={"a": "0"}, line8_agi="26000", form1040_line18="900", schedule3_credits="0",
                      reviewed=True, tax_year=2026)
    assert r["credit"] == D("400.00")  # 2,000 x 0.2
    with pytest.raises(ValueError):
        savers_credit(filing_status="single", persons={}, line4={}, line8_agi="0", form1040_line18="0",
                      schedule3_credits="0", reviewed=True, tax_year=2027)


def test_6252_2026_routes_have_no_form_4797_numbers():
    r = form6252(kind="business_long", year_of_sale=True, line5="100000", line8="40000", line21="20000",
                 tax_year=2026)
    assert r["lines"]["24"] == "12000.00"
    assert r["route"] == {"form4797_installment_long_term": "12000.00", "form4797_installment_recapture": "0.00"}
    assert route([r])["form4797_installment_long_term"] == "12000.00"


def test_4684_2026():
    e = event(properties=[{"basis": "20000", "reimbursement": "0", "fmv_before": "30000", "fmv_after": "10000"}],
              federally_declared=True)
    r = summary([e], agi="50000", reviewed=True, tax_year=2026)
    assert r["line18"] == D("14900.00")
    gain = event(properties=[{"basis": "0", "reimbursement": "500", "fmv_before": "0", "fmv_after": "0"}],
                 federally_declared=False)
    loss = event(properties=[{"basis": "900", "reimbursement": "0", "fmv_before": "900", "fmv_after": "0"}],
                 federally_declared=False)
    with pytest.raises(ValueError):
        summary([gain, loss], agi="1", reviewed=True, tax_year=2026)
    c = casualty([{"reviewed": True, "held": "short", "kind": "business", "basis": "1000", "reimbursement": "0",
                   "fmv_before": "1000", "fmv_after": "0"}])
    p = part2([c], tax_year=2026)
    assert p["to_form_4797_line_15"] == D("-1000.00")
    assert "to_schedule_a_line_17d" in p


def test_8824_2026_is_labeled_unverified():
    r = part3(basis_like_kind_given="100", fmv_like_kind_received="300", cash_received="50",
              line22_character="1231", reviewed=True, tax_year=2026)
    assert "UNVERIFIED" in r["unverified"]
    assert r["to_form_4797_line_17"] == "0.00" and r["to_form_4797_section_1231"] == "50.00"


def test_4137_and_8919_2026_wage_base():
    r = unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000", reviewed=True,
                        tax_year=2026)
    assert r["line10"] == D("4500.00") and r["schedule_2_line_16a"] == D("424.00")
    r = uncollected_tax([{"reason_code": "G", "wages": "10000"}], other_ss_wages="184500", reviewed=True,
                        tax_year=2026)
    assert r["schedule_2_line_16b"] == D("145.00")


def test_8959_2026_renumbered():
    r = form8959("single", tax_year=2026, medicare_wages="150000", se_income="100000", rrta_compensation="210000")
    assert r["lines"]["11"] == "90.00" and r["lines"]["12"] == "90.00" and r["lines"]["18"] == "450.00"
    assert r["line_candidates"]["schedule2.17b"] == "90.00"


def test_other_2026_year_switches():
    assert investment_interest(entries={"1": "100", "4a": "60"}, reviewed=True, tax_year=2026)["8"] == D("60.00")
    r = figure(entire_balance=True, rolled_over=False, born_before_1936_qualifies=True, used_before=False,
               reviewed=True, use_10_year=False, capital_gain="1000", tax_year=2026)
    assert r["lines"]["30"] == D("200.00")
    assert form6781(contracts=[{"gain": "1000"}], reviewed=True, tax_year=2026)["line9"] == D("600.00")
    assert dc_homebuyer_credit(carryforward_from_2025="500", tax_before_credits="300", reviewed=True,
                               tax_year=2026)["line4"] == D("200.00")
    with pytest.raises(ValueError):
        dc_homebuyer_credit(carryforward_from_2024="500", tax_before_credits="300", reviewed=True, tax_year=2026)
    r = mortgage_interest_credit(interest_paid="10000", credit_rate_percent="10", credit_limit_line8="500",
                                 carry_2025="50", reviewed=True, tax_year=2026)
    assert (r["line7"], r["line9"]) == (D("1050.00"), D("500.00"))
