"""2010-2017 pre-TCJA Form 1040 core engine tests (sourced from each year's pinned IRS PDFs)."""
from decimal import Decimal as D

import pytest

from taxora.prior_years.pre2018 import engine as e


def test_only_2010_to_2017_are_built():
    assert e.YEARS == (2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017)
    with pytest.raises(e.PriorYearError, match="not built"):
        e.data_for(2009)
    with pytest.raises(e.PriorYearError, match="not built"):
        e.data_for(2018)


@pytest.mark.parametrize("year,expected", [
    (2010, "2961.00"), (2011, "2949.00"), (2012, "2929.00"), (2013, "2906.00"),
    (2014, "2891.00"), (2015, "2876.00"), (2016, "2871.00"), (2017, "2866.00"),
])
def test_tax_table_printed_example_mfj_25300(year, expected):
    # i1040gi--YEAR Tax Table example: $25,300-$25,350 married filing jointly.
    assert e.tax(year, "mfj", "25300") == D(expected)


@pytest.mark.parametrize("year,single_200k,mfj_500k", [
    (2010, "51116.75", "145308.00"), (2011, "50897.00", "144871.50"),
    (2012, "50528.00", "144139.50"), (2013, "50130.75", "145646.00"),
    (2014, "49858.25", "144752.90"), (2015, "49606.25", "143915.90"),
    (2016, "49529.25", "143666.30"), (2017, "49399.25", "143230.80"),
])
def test_tax_computation_worksheet_examples(year, single_200k, mfj_500k):
    # Hand-calculated from that year's Tax Computation Worksheet rows.
    assert e.tax(year, "single", "200000") == D(single_200k)
    assert e.tax(year, "mfj", "500000") == D(mfj_500k)
    assert e.tax(year, "qss", "500000") == D(mfj_500k)
    assert e.tax(year, "single", "99999") > 0  # tax table path just below $100,000


@pytest.mark.parametrize("year,single,mfj,hoh,single_add,mfj_add", [
    (2010, "5700", "11400", "8400", "1400", "1100"),
    (2011, "5800", "11600", "8500", "1450", "1150"),
    (2012, "5950", "11900", "8700", "1450", "1150"),
    (2013, "6100", "12200", "8950", "1500", "1200"),
    (2014, "6200", "12400", "9100", "1550", "1200"),
    (2015, "6300", "12600", "9250", "1550", "1250"),
    (2016, "6300", "12600", "9300", "1550", "1250"),
    (2017, "6350", "12700", "9350", "1550", "1250"),
])
def test_standard_deduction_and_age_blind_additions(year, single, mfj, hoh, single_add, mfj_add):
    assert e.standard_deduction(year, "single") == D(single)
    assert e.standard_deduction(year, "mfj") == D(mfj)
    assert e.standard_deduction(year, "hoh") == D(hoh)
    assert e.standard_deduction(year, "single", boxes=1) == D(single) + D(single_add)
    assert e.standard_deduction(year, "mfj", boxes=2) == D(mfj) + 2 * D(mfj_add)
    assert e.standard_deduction(year, "single", spouse_itemizes_or_dual_status=True) == D("0.00")
    with pytest.raises(e.PriorYearError, match="boxes"):
        e.standard_deduction(year, "single", boxes=3)


def test_dependent_standard_deduction_rules():
    # Standard Deduction Worksheet for Dependents in each year's instructions.
    assert e.standard_deduction(2010, "single", dependent=True, earned_income="500") == D("950.00")
    assert e.standard_deduction(2010, "single", dependent=True, earned_income="5000") == D("5300.00")
    assert e.standard_deduction(2012, "mfj", dependent=True, earned_income="5000") == D("5300.00")
    assert e.standard_deduction(2013, "single", dependent=True, earned_income="5000") == D("5350.00")
    assert e.standard_deduction(2017, "single", dependent=True, earned_income="5000") == D("5350.00")
    assert e.standard_deduction(2017, "single", dependent=True, earned_income="5000", boxes=1) == D("6900.00")


@pytest.mark.parametrize("year,amount", [
    (2010, "3650"), (2011, "3700"), (2012, "3800"), (2013, "3900"),
    (2014, "3950"), (2015, "4000"), (2016, "4050"), (2017, "4050"),
])
def test_exemption_amount_and_2010_2012_no_phaseout(year, amount):
    assert e.exemption_deduction(year, "single", "50000", 1) == D(amount)
    assert e.exemption_deduction(year, "mfj", "50000", 2) == 2 * D(amount)
    if year <= 2012:
        assert e.exemption_deduction(year, "single", "500000", 1) == D(amount)


def test_exemption_phaseout_2013_to_2017():
    # 2013: MFJ threshold 300,000; 100,000 excess / 2,500 = 40 steps = 80% reduction.
    assert e.exemption_deduction(2013, "mfj", "400000", 2) == D("1560.00")
    # 2017: MFJ threshold 313,800; 86,200 excess / 2,500 = 35 steps (rounded up) = 70%.
    assert e.exemption_deduction(2017, "mfj", "400000", 2) == D("2430.00")
    # 2017 single threshold 261,500; 38,500 / 2,500 = 16 steps = 32%.
    assert e.exemption_deduction(2017, "single", "300000", 1) == D("2754.00")
    # At the threshold there is no reduction.
    assert e.exemption_deduction(2017, "single", "261500", 1) == D("4050.00")
    # 2017 MFS threshold 156,900 and full phaseout range 61,250.
    assert e.exemption_deduction(2017, "mfs", "218150.01", 1) == D("0.00")
    assert e.exemption_deduction(2017, "mfs", "156900", 1) == D("4050.00")


def test_qualified_dividends_and_capital_gain_worksheet():
    # 2010-2012 have no 20% rate: all preferential income above the 0% limit is 15%.
    assert e.qualified_dividends_tax(2010, "single", "30000", "5000", "0") == e.tax(2010, "single", "25000")
    assert (e.qualified_dividends_tax(2010, "single", "60000", "0", "10000")
            == e.tax(2010, "single", "50000") + D("1500.00"))
    # 2017 single: taxable 500,000; 100,000 qualified; 18,400 at 15%, 81,600 at 20%.
    expected = (D("2760.00") + D("16320.00") + e.tax(2017, "single", "400000"))
    assert e.qualified_dividends_tax(2017, "single", "500000", "100000", "0") == expected


def test_schedule_b():
    result = e.schedule_b(2017, [("Bank", "1000")], [("Fund", "2000")], excludable_savings_bond="200",
                          foreign_account=False, foreign_trust=False)
    assert (result["2"], result["3"], result["4"], result["6"]) == (D("1000"), D("200"), D("800"), D("2000"))
    assert result["required"] is True and result["part3_required"] is True
    assert result["tax_year"] == 2017
    with pytest.raises(e.PriorYearError, match="Part III"):
        e.schedule_b(2017, [("Bank", "2000")], [])
    with pytest.raises(e.PriorYearError, match="Schedule B"):
        e.schedule_b(2017, [("", "10")], [])


@pytest.mark.parametrize("year,other_key", [(2010, "27"), (2011, "27a"), (2017, "27a")])
def test_schedule_c_lines_and_other_expenses(year, other_key):
    result = e.schedule_c(year, {"1": "20000", "8": "1000", "30": "500", "36": "500"},
                          other_expenses=[("Supplies", "300")])
    assert result["48"] == D("300") and result[other_key] == D("300")
    assert result["40"] == D("500") and result["42"] == D("500")
    assert result["7"] == D("19500")  # 20,000 less cost of goods sold 500
    assert result["28"] == D("1300")  # 1,000 + 300 other expenses
    assert result["31"] == D("17700")  # 19,500 - 1,300 - 500 business use of home
    with pytest.raises(e.PriorYearError, match="not enterable"):
        e.schedule_c(year, {"1": "100", other_key: "50"})
    with pytest.raises(e.PriorYearError, match="line 30"):
        e.schedule_c(year, {"1": "100", "30": "101"})
    with pytest.raises(e.PriorYearError, match="Form 8582"):
        e.schedule_c(year, {"1": "100", "8": "300"}, materially_participated=False)
    assert e.schedule_c(year, {"1": "100", "8": "300"}, all_at_risk=True)["31"] == D("-200.00")


@pytest.mark.parametrize("year,wage_base,ss_rate,line13", [
    (2010, "106800", "0.124", "7064.78"),
    (2011, "106800", "0.104", "7063.30"),
    (2012, "110100", "0.104", "7063.30"),
    (2013, "113700", "0.124", "7064.78"),
    (2014, "117000", "0.124", "7064.78"),
    (2015, "118500", "0.124", "7064.78"),
    (2016, "118500", "0.124", "7064.78"),
    (2017, "127200", "0.124", "7064.78"),
])
def test_schedule_se_rates_and_deduction(year, wage_base, ss_rate, line13):
    result = e.schedule_se(year, line_2="100000")
    assert result["7"] == D(wage_base)
    assert result["4c"] == D("92350.00")
    assert result["10"] == D("92350") * D(ss_rate)
    assert result["11"] == D("2678.15")
    assert result["12"] == result["10"] + result["11"]
    assert result["13"] == D(line13)
    # Wages above the wage base stop the social security part but not Medicare.
    high = e.schedule_se(year, line_2="200000", line_8a="150000")
    assert high["9"] == D("0.00") and high["10"] == D("0.00") and high["11"] > 0


def test_schedule_se_optional_method_limits():
    farm = e.schedule_se(2017, optional_method="farm", gross_farm_income="9000")
    assert farm["15"] == D("5200.00")  # smaller of 2/3 of 9,000 or 5,200
    assert farm["4b"] == D("5200.00")
    both = e.schedule_se(2017, optional_method="both", gross_farm_income="6000", gross_nonfarm_income="6000",
                         line_2="1000", nonfarm_prior_years_400=True, nonfarm_years_used_before=1)
    assert both["15"] == D("4000.00") and both["17"] == D("1200.00")
    with pytest.raises(e.PriorYearError, match="farm optional"):
        e.schedule_se(2014, optional_method="farm", gross_farm_income="9000", line_1a="6000")
    with pytest.raises(e.PriorYearError, match="nonfarm optional"):
        e.schedule_se(2017, optional_method="nonfarm", gross_nonfarm_income="1000", line_2="100",
                      nonfarm_prior_years_400=False)


def test_form1040_core_lines_with_schedules_2017():
    b = e.schedule_b(2017, [("Bank", "1000")], [("Fund", "2000")], foreign_account=False, foreign_trust=False)
    c = e.schedule_c(2017, {"1": "20000", "8": "5000"})
    assert c["31"] == D("15000.00")
    se = e.schedule_se(2017, line_2=c["31"])
    result = e.form1040(2017, "single", schedule_b_result=b, schedule_c_results=[c],
                        schedule_se_results=[se], exemptions=1)
    lines = result["lines"]
    assert lines["8a"] == D("1000.00") and lines["9a"] == D("2000.00") and lines["12"] == D("15000.00")
    assert lines["22"] == D("18000.00")
    assert lines["27"] == se["13"]
    assert lines["36"] == se["13"]
    assert lines["37"] == D("18000.00") - se["13"]
    assert lines["40"] == D("6350.00")
    assert lines["42"] == D("4050.00")
    assert lines["43"] == D("18000.00") - se["13"] - D("6350.00") - D("4050.00")
    assert lines["44"] == e.tax(2017, "single", lines["43"])
    assert lines["57"] == se["12"]
    assert lines["63"] == lines["44"] + se["12"]
    assert lines["74"] == D("0.00") and lines["78"] == lines["63"]


def test_form1040_wages_example_all_years_and_refund():
    for year in e.YEARS:
        payment_line = "61" if year == 2010 else ("62" if year <= 2013 else "64")
        result = e.form1040(year, "single", lines={"7": "50000", "8a": "100", payment_line: "10000"},
                            exemptions=1, boxes=1)
        lines = result["lines"]
        assert lines["22"] == D("50100.00")
        assert lines["37"] == D("50100.00")
        deduction = e.standard_deduction(year, "single", boxes=1)
        exemption = e.exemption_deduction(year, "single", "50100", 1)
        expected_taxable = D("50100.00") - deduction - exemption
        assert lines["43"] == expected_taxable
        assert lines["44"] == e.tax(year, "single", expected_taxable)
        total_tax = lines["44"]
        if year >= 2014:
            assert lines["63"] == total_tax and lines["74"] == D("10000.00")
            assert lines["75"] == max(D("0.00"), D("10000.00") - total_tax)
            assert lines["78"] == max(D("0.00"), total_tax - D("10000.00"))
        else:
            assert lines["60" if year == 2010 else "61"] == total_tax
            assert lines["72"] == D("10000.00")
            assert lines["73"] == max(D("0.00"), D("10000.00") - total_tax)
            assert lines["76"] == max(D("0.00"), total_tax - D("10000.00"))


def test_form1040_credits_other_taxes_and_computed_line_refusals():
    result = e.form1040(2014, "single", lines={
        "7": "80000", "45": "100", "46": "50", "48": "200", "57": "500", "64": "7000"}, exemptions=1)
    lines = result["lines"]
    taxable = D("80000") - D("6200") - D("3950")
    base_tax = e.tax(2014, "single", taxable)
    assert lines["47"] == base_tax + D("100") + D("50")
    assert lines["55"] == D("200.00")
    assert lines["56"] == lines["47"] - D("200.00")
    assert lines["63"] == lines["56"] + D("500.00")
    assert lines["74"] == D("7000.00")
    with pytest.raises(e.PriorYearError, match="figured by the engine"):
        e.form1040(2014, "single", lines={"7": "1", "44": "1"})
    with pytest.raises(e.PriorYearError, match="figured by the engine"):
        e.form1040(2014, "single", lines={"63": "1"})
    with pytest.raises(e.PriorYearError, match="not an entry line"):
        e.form1040(2014, "single", lines={"999": "1"})
    with pytest.raises(e.PriorYearError, match="Schedule C profit requires Schedule SE"):
        c = e.schedule_c(2017, {"1": "10000"})
        e.form1040(2017, "single", schedule_c_results=[c], exemptions=1)
    with pytest.raises(e.PriorYearError, match="do not also enter"):
        e.form1040(2017, "single", lines={"8a": "5"}, schedule_b_result=e.schedule_b(2017, [("B", "1")], []))


def test_form1040_itemized_deduction_negative_capital_and_dependent_gate():
    result = e.form1040(2010, "single", lines={"7": "40000", "13": "-3000"}, exemptions=1,
                        itemized_deductions="9000")
    assert result["lines"]["13"] == D("-3000.00")
    assert result["lines"]["22"] == D("37000.00")
    assert result["lines"]["40"] == D("9000.00")
    assert result["lines"]["43"] == D("37000") - D("9000") - D("3650")
    with pytest.raises(e.PriorYearError, match="8615"):
        e.form1040(2017, "single", lines={"7": "5000"}, dependent=True, exemptions=0, earned_income="5000")
    ok = e.form1040(2017, "single", lines={"7": "5000"}, dependent=True, exemptions=0, earned_income="5000",
                    form8615_not_required=True)
    assert ok["lines"]["40"] == D("5350.00") and ok["lines"]["42"] == D("0.00") and ok["lines"]["43"] == D("0.00")
    with pytest.raises(e.PriorYearError, match="Qualified dividends"):
        e.form1040(2010, "single", lines={"9a": "10", "9b": "20"}, exemptions=1)
    with pytest.raises(e.PriorYearError, match="another year"):
        e.form1040(2017, "single", schedule_b_result=e.schedule_b(2010, [("B", "1")], []), exemptions=1)


def test_exact_money_refusals():
    with pytest.raises(e.PriorYearError, match="exact amount"):
        e.money(1.5)
    with pytest.raises(e.PriorYearError, match="positive amount"):
        e.money("-1")
    with pytest.raises(e.PriorYearError, match="Filing status"):
        e.tax(2017, "other", "1000")
    with pytest.raises(e.PriorYearError, match="whole number"):
        e.exemption_deduction(2017, "single", "50000", -1)
