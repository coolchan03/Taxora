"""2010-2017 Schedule D, Form 8615 and credits/EIC wiring tests.

Official sources: f1040sd/i1040sd and f8615/i8615 for 2010-2017, pinned in
data/irs-2010-2017-pdf-sha256.json; credits sources in tests/test_pre2018_credits.py.
Synthetic hand-checked amounts.
"""
import json
from decimal import Decimal as D

import pytest

from taxora.prior_years.pre2018 import credits as c
from taxora.prior_years.pre2018 import engine as e
from taxora.prior_years.pre2018 import form8615 as f8615
from taxora.prior_years.pre2018 import schedule_d

ATTEST = {key: True for key in c.EIC_ATTESTATIONS}


def _pins():
    with open("data/irs-2010-2017-pdf-sha256.json", encoding="utf-8") as fh:
        return {row["file"]: row["sha256"] for row in json.load(fh)["files"]}


def test_schedule_d_and_form8615_sources_are_pinned():
    pins = _pins()
    for module in (schedule_d, f8615):
        for year, files in module.SOURCE_FILES.items():
            assert set(files) == {f"{'f1040sd' if module is schedule_d else 'f8615'}--{year}.pdf",
                                  f"{'i1040sd' if module is schedule_d else 'i8615'}--{year}.pdf"}
            for name, sha in files.items():
                assert pins[name] == sha


def test_schedule_d_2010_short_and_long_summary():
    r = schedule_d.schedule_d(
        tax_year=2010, filing_status="single",
        short_term_rows=[{"proceeds": "5000", "basis": "4000"}],
        long_term_rows=[{"proceeds": "10000", "basis": "6000", "adjustment": "0"}],
        short_term_line4="500", short_term_line5="-200", short_term_carryover="300",
        long_term_line11="1000", long_term_line12="-500", long_term_capital_gain_distributions="600",
        long_term_carryover="100")
    # line 7 = 1,000 + 500 - 200 - 300 = 1,000; line 15 = 4,000 + 1,000 - 500 + 600 - 100 = 5,000.
    assert r["lines"]["7"] == D("1000.00")
    assert r["lines"]["15"] == D("5000.00")
    assert r["lines"]["16"] == D("6000.00")
    assert r["lines"]["17"] is True and r["lines"]["20"] is True
    assert r["lines"]["18"] == r["lines"]["19"] == r["lines"]["21"] == D("0.00")
    assert r["form1040_line13"] == D("6000.00")
    # QDCGT line 3 uses the smaller of lines 15 and 16 when both are gains.
    assert r["qdcgt_capital_gain"] == D("5000.00")
    assert r["source"].startswith("2010-2017 Schedule D")


@pytest.mark.parametrize("year", range(2010, 2018))
def test_schedule_d_capital_loss_limit_all_years(year):
    single = schedule_d.schedule_d(
        tax_year=year, filing_status="single",
        short_term_rows=[{"proceeds": "1000", "basis": "6000"}])
    assert single["lines"]["16"] == D("-5000.00")
    assert single["lines"]["21"] == D("-3000.00")
    assert single["form1040_line13"] == D("-3000.00")
    assert single["qdcgt_capital_gain"] == D("0.00")
    mfs = schedule_d.schedule_d(
        tax_year=year, filing_status="mfs",
        short_term_rows=[{"proceeds": "1000", "basis": "6000"}])
    assert mfs["lines"]["21"] == D("-1500.00")
    assert mfs["form1040_line13"] == D("-1500.00")


def test_schedule_d_short_gain_above_long_gain_uses_smaller_for_qdcgt():
    r = schedule_d.schedule_d(
        tax_year=2017, filing_status="single",
        short_term_rows=[{"proceeds": "6000", "basis": "4000"}],
        long_term_rows=[{"proceeds": "8000", "basis": "4000"}])
    assert r["lines"]["7"] == D("2000.00")
    assert r["lines"]["15"] == D("4000.00")
    assert r["lines"]["16"] == D("6000.00")
    assert r["qdcgt_capital_gain"] == D("4000.00")


def test_schedule_d_refusals():
    with pytest.raises(e.PriorYearError, match="built for 2010-2017"):
        schedule_d.schedule_d(tax_year=2009, filing_status="single")
    with pytest.raises(e.PriorYearError, match="28% rate gain"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              long_term_rows=[{"proceeds": "100", "basis": "1"}],
                              line18_28_rate_gain="1")
    with pytest.raises(e.PriorYearError, match="28% rate gain"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              long_term_rows=[{"proceeds": "100", "basis": "1"}],
                              line19_unrecaptured_1250="1")
    with pytest.raises(e.PriorYearError, match="unknown field"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              short_term_rows=[{"proceeds": "1", "basis": "1", "cost": "1"}])
    with pytest.raises(e.PriorYearError, match="needs basis"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              short_term_rows=[{"proceeds": "1"}])
    with pytest.raises(e.PriorYearError, match="positive amount"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              long_term_capital_gain_distributions="-1")
    with pytest.raises(e.PriorYearError, match="positive amount"):
        schedule_d.schedule_d(tax_year=2017, filing_status="single",
                              short_term_carryover="-1")


@pytest.mark.parametrize("year,threshold,base", [
    (2010, D("1900"), D("950")), (2011, D("1900"), D("950")), (2012, D("1900"), D("950")),
    (2013, D("2000"), D("1000")), (2014, D("2000"), D("1000")),
    (2015, D("2100"), D("1050")), (2016, D("2100"), D("1050")), (2017, D("2100"), D("1050")),
])
def test_form8615_thresholds_and_itemized_line_2_all_years(year, threshold, base):
    below = f8615.form8615(
        tax_year=year, parent_status="mfj", child_status="single",
        unearned_income=str(threshold), child_taxable_income="5000",
        parent_taxable_income="100000", parent_tax="15000")
    assert below["stopped"] == "line 3 is zero or less"
    assert below["tax"] is None
    assert below["lines"]["2"] == threshold
    # Itemized: larger of threshold or base + directly connected Schedule A expenses.
    item = f8615.form8615(
        tax_year=year, parent_status="mfj", child_status="single",
        unearned_income="5000", child_taxable_income="5000",
        parent_taxable_income="100000", parent_tax="15000",
        child_itemized=True, itemized_investment_expenses="2000")
    assert item["lines"]["2"] == max(threshold, base + D("2000"))


def test_form8615_2017_hand_case_and_other_children():
    # 2017: line 2 = 2,100; line 3 = 2,900; line 5 = 2,900; line 8 = 102,900.
    # MFJ tax on 102,900 = 17,202.50; line 11 = 2,202.50; line 7 = 0 so line 13 = 2,202.50;
    # line 14 = 2,100, single tax = 211; line 16 = 2,413.50; line 17 = 503; line 18 = 2,413.50.
    r = f8615.form8615(
        tax_year=2017, parent_status="mfj", child_status="single",
        unearned_income="5000", child_taxable_income="5000",
        parent_taxable_income="100000", parent_tax="15000")
    assert r["stopped"] is None
    assert r["lines"]["2"] == D("2100")
    assert r["lines"]["5"] == D("2900.00")
    assert r["lines"]["8"] == D("102900.00")
    assert r["lines"]["9"] == D("17202.50")
    assert r["lines"]["11"] == D("2202.50")
    assert r["lines"]["13"] == D("2202.50")
    assert "12a" not in r["lines"] and "12b" not in r["lines"]
    assert r["lines"]["15"] == D("211.00")
    assert r["lines"]["16"] == D("2413.50")
    assert r["lines"]["17"] == D("503.00")
    assert r["tax"] == r["lines"]["18"] == D("2413.50")

    # Line 7 other children's line 5: 2,900 / (2,900 + 1,000) = 0.743590;
    # line 11 = tax on 103,900 (17,452.50) - 15,000 = 2,452.50; line 13 = 1,823.65.
    other = f8615.form8615(
        tax_year=2017, parent_status="mfj", child_status="single",
        unearned_income="5000", child_taxable_income="5000",
        parent_taxable_income="100000", parent_tax="15000", other_children_line5="1000")
    assert other["lines"]["8"] == D("103900.00")
    assert other["lines"]["9"] == D("17452.50")
    assert other["lines"]["11"] == D("2452.50")
    assert other["lines"]["12a"] == D("3900.00")
    assert other["lines"]["12b"] == D("0.743590")
    assert other["lines"]["13"] == D("1823.65")
    assert other["lines"]["18"] == D("2034.65")


def test_form8615_line_4_equal_to_line_5_and_line_5_zero_stop():
    # line 4 equals line 5: line 14 = 0 and line 15 = 0; line 18 is larger of 16 and 17.
    r = f8615.form8615(
        tax_year=2017, parent_status="mfj", child_status="single",
        unearned_income="5000", child_taxable_income="2900",
        parent_taxable_income="100000", parent_tax="15000")
    assert r["lines"]["5"] == r["lines"]["4"] == D("2900.00")
    assert r["lines"]["14"] == D("0.00") and r["lines"]["15"] == D("0.00")
    zero = f8615.form8615(
        tax_year=2017, parent_status="mfj", child_status="single",
        unearned_income="5000", child_taxable_income="0",
        parent_taxable_income="100000", parent_tax="15000")
    assert zero["stopped"] == "line 5 is zero" and zero["tax"] is None


def test_form8615_refusals():
    base = dict(tax_year=2017, parent_status="mfj", child_status="single",
                unearned_income="5000", child_taxable_income="5000",
                parent_taxable_income="100000", parent_tax="15000")
    with pytest.raises(e.PriorYearError, match="built for 2010-2017"):
        f8615.form8615(**dict(base, tax_year=2009))
    with pytest.raises(e.PriorYearError, match="parent_status"):
        f8615.form8615(**dict(base, parent_status="other"))
    with pytest.raises(e.PriorYearError, match="itemized_investment_expenses"):
        f8615.form8615(**dict(base, itemized_investment_expenses="100"))
    for flag in ("checked_qdcgt", "checked_schedule_d", "checked_schedule_j"):
        with pytest.raises(e.PriorYearError, match="route is not built"):
            f8615.form8615(**dict(base, **{flag: True}))
    with pytest.raises(e.PriorYearError, match="Form 2555"):
        f8615.form8615(**dict(base, form_2555=True))
    with pytest.raises(e.PriorYearError, match="true or false"):
        f8615.form8615(**dict(base, child_itemized="yes"))
    with pytest.raises(e.PriorYearError, match="positive amount"):
        f8615.form8615(**dict(base, unearned_income="-1"))


def test_engine_schedule_d_and_qdcgt_wiring():
    r = schedule_d.schedule_d(
        tax_year=2017, filing_status="single",
        short_term_rows=[{"proceeds": "6000", "basis": "4000"}],
        long_term_rows=[{"proceeds": "8000", "basis": "4000"}])
    out = e.form1040(2017, "single", lines={"7": "30000", "9a": "2000", "9b": "2000"}, exemptions=1,
                     schedule_d_result=r)
    taxable = D("30000") + D("2000") + D("6000") - D("6350") - D("4050")
    assert out["lines"]["13"] == D("6000.00")
    assert out["lines"]["43"] == taxable
    # QDCGT line 3 is the smaller of lines 15 and 16 (4,000), not all 6,000 of line 13.
    assert out["lines"]["44"] == e.qualified_dividends_tax(2017, "single", taxable, D("2000"), D("4000"))
    with pytest.raises(e.PriorYearError, match="do not also enter"):
        e.form1040(2017, "single", lines={"7": "30000", "13": "6000"}, exemptions=1,
                   schedule_d_result=r)
    with pytest.raises(e.PriorYearError, match="another year"):
        e.form1040(2017, "single", lines={"7": "30000"}, exemptions=1,
                   schedule_d_result=schedule_d.schedule_d(
                       tax_year=2016, filing_status="single",
                       short_term_rows=[{"proceeds": "1", "basis": "0"}]))
    with pytest.raises(e.PriorYearError, match="another filing status"):
        e.form1040(2017, "single", lines={"7": "30000"}, exemptions=1,
                   schedule_d_result=schedule_d.schedule_d(
                       tax_year=2017, filing_status="mfs",
                       short_term_rows=[{"proceeds": "1", "basis": "0"}]))


def test_engine_form8615_wiring_and_refusals():
    with pytest.raises(e.PriorYearError, match="8615"):
        e.form1040(2017, "single", lines={"7": "5000"}, dependent=True, exemptions=0,
                   earned_income="5000")
    facts = {"parent_status": "mfj", "unearned_income": "5000",
             "parent_taxable_income": "100000", "parent_tax": "15000"}
    out = e.form1040(2017, "single", lines={"8a": "5000"}, dependent=True, exemptions=0,
                     earned_income="0", form8615=facts)
    # 2017 dependent standard deduction = 1,050; taxable = 3,950; line 4 is supplied as 3,950.
    expected = f8615.form8615(tax_year=2017, child_status="single",
                              child_taxable_income=out["lines"]["43"], **facts)
    assert out["lines"]["43"] == D("3950.00")
    assert out["lines"]["44"] == expected["tax"] == D("2308.50")
    assert out["form8615"]["lines"]["4"] == out["lines"]["43"]
    # Stopped Form 8615 uses the regular tax.
    stopped = e.form1040(2017, "single", lines={"8a": "1000"}, dependent=True, exemptions=0,
                         earned_income="0", form8615=dict(facts, unearned_income="1000"))
    assert stopped["form8615"]["stopped"] == "line 3 is zero or less"
    assert stopped["lines"]["44"] == e.tax(2017, "single", stopped["lines"]["43"])
    with pytest.raises(e.PriorYearError, match="same tax year"):
        e.form1040(2017, "single", lines={"8a": "5000"}, dependent=True, exemptions=0,
                   form8615=dict(facts, tax_year=2016))
    with pytest.raises(e.PriorYearError, match="must match"):
        e.form1040(2017, "single", lines={"8a": "5000"}, dependent=True, exemptions=0,
                   form8615=dict(facts, child_status="mfj"))
    with pytest.raises(e.PriorYearError, match="child_taxable_income"):
        e.form1040(2017, "single", lines={"8a": "5000"}, dependent=True, exemptions=0,
                   form8615=dict(facts, child_taxable_income="1"))
    with pytest.raises(e.PriorYearError, match="unknown field"):
        e.form1040(2017, "single", lines={"8a": "5000"}, dependent=True, exemptions=0,
                   form8615=dict(facts, other="1"))
    # QDCGT route with an active Form 8615 is refused (not figured with ordinary tax).
    with pytest.raises(e.PriorYearError, match="route is not built"):
        e.form1040(2017, "single", lines={"8a": "5000", "9a": "1000", "9b": "1000"},
                   dependent=True, exemptions=0, earned_income="0", form8615=facts)


def test_engine_credits_wiring_all_main_credits_2017():
    eic = c.earned_income_credit(
        tax_year=2017, filing_status="single", qualifying_children=1,
        earned_income="10000", agi="10000", attestations=ATTEST)
    out = e.form1040(2017, "single", lines={"7": "10000"}, exemptions=0, eic=eic)
    assert out["lines"]["66a"] == D("3400.00")
    eic_tax = e.tax(2017, "single", D("3650"))
    assert out["lines"]["63"] == eic_tax
    assert out["lines"]["74"] == D("3400.00")
    assert out["lines"]["75"] == D("3400.00") - eic_tax
    assert out["eic"] is eic

    # Child tax credit reduces tax before credits and feeds line 52.
    tx = e.tax(2017, "single", D("39600"))
    ctc = c.child_tax_credit(tax_year=2017, filing_status="single", agi="50000",
                             qualifying_children=2, tax_before_credits=tx)
    out2 = e.form1040(2017, "single", lines={"7": "50000"}, exemptions=1, child_tax_credit=ctc)
    assert out2["lines"]["44"] == tx and out2["lines"]["52"] == D("2000.00")
    assert out2["lines"]["55"] == D("2000.00") and out2["lines"]["56"] == tx - D("2000.00")

    # Low-income additional child tax credit feeds payment line 67.
    ctc_low = c.child_tax_credit(tax_year=2017, filing_status="single", agi="10000",
                                 qualifying_children=2, tax_before_credits="0")
    actc = c.additional_child_tax_credit(
        tax_year=2017, filing_status="single", qualifying_children=2,
        unused_child_tax_credit=ctc_low["unused_credit"], earned_income="10000")
    assert actc["credit"] == D("1050.00")
    out3 = e.form1040(2017, "single", lines={"7": "10000"}, exemptions=1,
                      additional_child_tax_credit=actc)
    assert out3["lines"]["67"] == D("1050.00") and out3["lines"]["75"] == D("1050.00")

    # Education credits feed line 50 (nonrefundable) and line 68 (refundable AOTC).
    ed = c.education_credits(
        tax_year=2017, filing_status="single", magi="50000",
        students=[{"qualified_expenses": "4000", "eligible": True}],
        tax_before_credits=tx, other_credits="0")
    out4 = e.form1040(2017, "single", lines={"7": "50000"}, exemptions=1, education_credits=ed)
    assert out4["lines"]["50"] == D("1500.00") and out4["lines"]["68"] == D("1000.00")
    assert out4["lines"]["55"] == D("1500.00")
    assert out4["lines"]["56"] == tx - D("1500.00")
    assert out4["lines"]["74"] == D("1000.00")


def test_engine_credits_line_numbers_2010_and_2014():
    eic2010 = c.earned_income_credit(
        tax_year=2010, filing_status="single", qualifying_children=1,
        earned_income="5000", agi="5000", attestations=ATTEST)
    out = e.form1040(2010, "single", lines={"7": "5000"}, exemptions=0, eic=eic2010)
    assert out["lines"]["64a"] == D("1709.00")
    ed2010 = c.education_credits(
        tax_year=2010, filing_status="single", magi="50000",
        students=[{"qualified_expenses": "4000", "eligible": True}],
        tax_before_credits=e.tax(2010, "single", D("39700")), other_credits="0")
    assert set(ed2010["line_candidates"]) == {"66", "49"}
    tx2014 = e.tax(2014, "single", D("50000") - D("6200") - D("3950"))
    ctc2014 = c.child_tax_credit(tax_year=2014, filing_status="single", agi="50000",
                                 qualifying_children=1, tax_before_credits=tx2014)
    out2 = e.form1040(2014, "single", lines={"7": "50000"}, exemptions=1, child_tax_credit=ctc2014)
    assert out2["lines"]["52"] == D("1000.00") and out2["lines"]["55"] == D("1000.00")
    ed2014 = c.education_credits(
        tax_year=2014, filing_status="single", magi="50000",
        students=[{"qualified_expenses": "4000", "eligible": True}],
        tax_before_credits=tx2014, other_credits="0")
    assert set(ed2014["line_candidates"]) == {"68", "50"}


def test_engine_credits_refuse_duplicates_wrong_year_and_bad_shapes():
    eic = c.earned_income_credit(
        tax_year=2017, filing_status="single", qualifying_children=1,
        earned_income="10000", agi="10000", attestations=ATTEST)
    with pytest.raises(e.PriorYearError, match="do not also enter"):
        e.form1040(2017, "single", lines={"7": "10000", "66a": "1"}, exemptions=0, eic=eic)
    with pytest.raises(e.PriorYearError, match="another year"):
        e.form1040(2017, "single", lines={"7": "10000"}, exemptions=0,
                   eic=dict(eic, tax_year=2016))
    with pytest.raises(e.PriorYearError, match="another filing status"):
        e.form1040(2017, "single", lines={"7": "10000"}, exemptions=0,
                   eic=dict(eic, filing_status="mfj"))
    with pytest.raises(e.PriorYearError, match="matching credits.py"):
        e.form1040(2017, "single", lines={"7": "10000"}, exemptions=0, eic={"credit": "1"})
    bad = c.child_tax_credit(tax_year=2017, filing_status="single", agi="50000",
                             qualifying_children=1, tax_before_credits="5000")
    bad_wrong = dict(bad, line_candidates={"60": D("1000.00")})
    with pytest.raises(e.PriorYearError, match="not a credit or payment line"):
        e.form1040(2017, "single", lines={"7": "50000"}, exemptions=1, child_tax_credit=bad_wrong)
