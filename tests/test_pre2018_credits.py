"""Tests for the 2010-2017 individual credits engine (EIC, child tax credit, education credits).

Official source values come from the pinned i1040gi, f1040s8/f8812, f8863 and i8863 PDFs
in data/irs-2010-2017-pdf-sha256.json. Amounts are synthetic hand-checked cases.
"""
from decimal import Decimal as D

import pytest

from taxora.prior_years.pre2018 import credits as c
from taxora.prior_years.pre2018.eic_tables import FOOTNOTES, SOURCES, TABLES, validate_tables

ATTEST = {key: True for key in c.EIC_ATTESTATIONS}


def eic(year, **kw):
    args = {"tax_year": year, "filing_status": "single", "qualifying_children": 1,
            "earned_income": "10000", "agi": "10000", "investment_income": "0",
            "attestations": ATTEST, "age_25_to_64": True}
    args.update(kw)
    return c.earned_income_credit(**args)


def test_tables_validate_and_sources_pinned():
    assert validate_tables() is True
    assert c.verify_sources() is True
    assert all(len(TABLES[y]) > 900 for y in c.YEARS)


@pytest.mark.parametrize("year", c.YEARS)
def test_eic_table_printed_example_and_boundaries(year):
    # Every year's EIC Table introduction gives $2,455 single, one qualifying child -> $842.
    assert c.table_credit(year, "2455", 1, "single") == 842
    assert c.table_credit(year, "2455", 1, "mfj") == 842
    assert c.table_credit(year, "0", 1, "single") == 0
    assert c.table_credit(year, str(TABLES[year][-1][1]), 3, "mfj") == 0
    # Every starred cell resolves from the printed footnote; check both sides of its cutoff.
    for row_start, col, cutoff, credit in FOOTNOTES[year]:
        status = "mfj" if col >= 4 else "single"
        children = col % 4
        assert c.table_credit(year, str(row_start), children, status) == credit
        assert c.table_credit(year, str(cutoff - 1), children, status) == credit
        assert c.table_credit(year, str(cutoff), children, status) == 0


def test_eic_known_official_table_points():
    assert c.table_credit(2010, "18450", 0, "mfj") == 1
    assert c.table_credit(2010, "18469", 0, "mfj") == 1
    assert c.table_credit(2010, "18470", 0, "mfj") == 0
    assert c.table_credit(2017, "39616", 1, "single") == 1
    assert c.table_credit(2017, "39617", 1, "single") == 0
    assert c.table_credit(2017, "48339", 3, "single") == 4
    assert c.table_credit(2017, "48340", 3, "single") == 0
    assert c.table_credit(2017, "50596", 2, "mfj") == 5
    assert c.table_credit(2017, "50597", 2, "mfj") == 0
    assert c.table_credit(2017, "10000", 1, "single") == 3400
    assert c.table_credit(2017, "30000", 1, "single") == 1533
    assert c.table_credit(2010, "5000", 1, "single") == 1709
    assert c.table_credit(2012, "5000", 3, "single") == 2261
    assert c.table_credit(2014, "5000", 2, "mfj") == 2010


def test_eic_worksheet_a_and_line_candidates_by_year():
    r = eic(2017)
    assert r["credit"] == D("3400.00")
    assert r["line_candidates"] == {"66a": D("3400.00")}
    assert r["lines"]["1"] == "10000.00" and r["lines"]["2"] == "3400.00"
    assert r["lines"]["6"] == "3400.00" and "5" not in r["lines"]
    assert not r["no_credit_reason"]
    # AGI below the Worksheet A line 5 threshold ($18,350 single in 2017 with a child).
    r = eic(2017, agi="18000")
    assert r["credit"] == D("3400.00") and "5" not in r["lines"]
    # AGI above the threshold: line 5 looks up AGI and line 6 is the smaller credit.
    r = eic(2017, agi="20000")
    assert r["lines"]["5"] == "3131.00" and r["lines"]["6"] == "3131.00"
    assert r["credit"] == D("3131.00")
    r = eic(2017, agi="30000")
    assert r["lines"]["5"] == "1533.00" and r["lines"]["6"] == "1533.00"
    assert r["credit"] == D("1533.00")
    # 2010-2013 Form 1040 line 64a; 2014-2017 line 66a.
    r2010 = eic(2010, earned_income="5000", agi="5000")
    assert r2010["credit"] == D("1709.00") and r2010["line_candidates"] == {"64a": D("1709.00")}
    r2014 = eic(2014, filing_status="mfj", qualifying_children=2, earned_income="5000", agi="5000")
    assert r2014["credit"] == D("2010.00") and r2014["line_candidates"] == {"66a": D("2010.00")}
    r2016 = eic(2016, filing_status="mfj", qualifying_children=1, earned_income="5000", agi="5000")
    assert r2016["credit"] == D("1709.00")
    r2012 = eic(2012, qualifying_children=3, earned_income="5000", agi="5000")
    assert r2012["credit"] == D("2261.00")


def test_eic_without_children_needs_age_and_uses_correct_columns():
    r = eic(2010, qualifying_children=0, earned_income="10000", agi="10000", age_25_to_64=True)
    assert r["credit"] == D("263.00")
    with pytest.raises(c.CreditError, match="no qualifying children"):
        eic(2010, qualifying_children=0, age_25_to_64=None)
    with pytest.raises(c.CreditError, match="no qualifying children"):
        eic(2010, qualifying_children=0, age_25_to_64=False)
    # Age is not asked when there is a qualifying child.
    assert eic(2010, earned_income="5000", agi="5000", age_25_to_64=None)["credit"] == D("1709.00")


def test_eic_zero_credit_paths_and_refusals():
    assert eic(2017, investment_income="3450")["credit"] > 0
    r = eic(2017, investment_income="3451")
    assert r["credit"] == D("0.00") and "Investment income" in r["no_credit_reason"]
    r = eic(2017, agi="39617")
    assert r["credit"] == D("0.00") and "Adjusted gross income" in r["no_credit_reason"]
    r = eic(2017, earned_income="39617")
    assert r["credit"] == D("0.00") and "Earned income" in r["no_credit_reason"]
    r = eic(2017, earned_income="0", agi="0")
    assert r["credit"] == D("0.00")
    with pytest.raises(c.CreditError, match="Married filing separately"):
        eic(2017, filing_status="mfs")
    for key in c.EIC_ATTESTATIONS:
        bad = dict(ATTEST, **{key: False})
        with pytest.raises(c.CreditError, match="eligibility not met"):
            eic(2017, attestations=bad)
    with pytest.raises(c.CreditError, match="Every EIC"):
        eic(2017, attestations={"filer_valid_ssns": True})
    with pytest.raises(c.CreditError, match="whole number"):
        eic(2017, qualifying_children=-1)
    with pytest.raises(c.CreditError, match="not built"):
        eic(2009)
    with pytest.raises(c.CreditError, match="not an amount"):
        eic(2017, earned_income="abc")
    with pytest.raises(c.CreditError, match="cannot be negative"):
        eic(2017, investment_income="-1")


def test_eic_worksheet_b_total_and_b_worksheet_mode():
    l = c.earned_income_worksheet_b(schedule_se_line3="1000", other_line1b="500",
                                    schedule_se_4b_and_5a="200", schedule_se_line6_or_13="300",
                                    farm_profit_no_se="300", business_profit_no_se="200",
                                    statutory_employee_income="100", step5_earned_income="400")
    assert l["1d"] == D("1700.00") and l["1f"] == D("1400.00") and l["2c"] == D("500.00")
    assert l["4b"] == D("2400.00")
    r = eic(2017, worksheet="B", earned_income=str(l["4b"]), agi="2400")
    assert r["worksheet"] == "EIC Worksheet B"
    assert r["credit"] == D(str(c.table_credit(2017, "2400", 1, "single")) + ".00")


@pytest.mark.parametrize("year,line", [(2010, "51"), (2011, "51"), (2012, "51"), (2013, "51"),
                                       (2014, "52"), (2015, "52"), (2016, "52"), (2017, "52")])
def test_child_tax_credit_full_credit_all_years(year, line):
    r = c.child_tax_credit(tax_year=year, filing_status="single", agi="50000",
                           qualifying_children=1, tax_before_credits="5000")
    assert r["credit"] == D("1000.00")
    assert r["line_candidates"] == {line: D("1000.00")}
    assert r["tentative_max"] == D("1000.00") and r["unused_credit"] == D("0.00")
    assert r["lines"]["1"] == "1000.00" and r["lines"]["10"] == "1000.00"


def test_child_tax_credit_phaseout_rounding_and_tax_limit():
    # 2017 MFJ: $120,000 - $110,000 = $10,000; 5% = $500; two children $2,000 -> $1,500.
    r = c.child_tax_credit(tax_year=2017, filing_status="mfj", agi="120000",
                           qualifying_children=2, tax_before_credits="10000")
    assert (r["lines"]["4"], r["lines"]["5"], r["lines"]["6"], r["credit"]) == (
        "10000.00", "500.00", "1500.00", D("1500.00"))
    # $425 excess rounds up to the next $1,000; 5% = $50; one child $1,000 -> $950.
    r = c.child_tax_credit(tax_year=2017, filing_status="single", agi="75425",
                           qualifying_children=1, tax_before_credits="5000")
    assert r["lines"]["4"] == "1000.00" and r["lines"]["5"] == "50.00"
    assert r["credit"] == D("950.00")
    # Line 7 $900 less line 8 $200 = $700 tax to reduce; credit limited to $700; unused $1,300.
    r = c.child_tax_credit(tax_year=2017, filing_status="single", agi="70000",
                           qualifying_children=2, tax_before_credits="900", line8_credits="200")
    assert r["credit"] == D("700.00") and r["unused_credit"] == D("1300.00")
    assert r["line_candidates"] == {"52": D("700.00")}
    # No qualifying children gives no credit and no error.
    r = c.child_tax_credit(tax_year=2010, filing_status="single", agi="50000",
                           qualifying_children=0, tax_before_credits="5000")
    assert r["credit"] == D("0.00") and r["line_candidates"] == {"51": D("0.00")}
    # MFS threshold is $55,000 (2010 worksheet line 3).
    r = c.child_tax_credit(tax_year=2010, filing_status="mfs", agi="56000",
                           qualifying_children=1, tax_before_credits="5000")
    assert r["lines"]["3"] == "55000.00" and r["lines"]["5"] == "50.00"
    assert r["credit"] == D("950.00")


def test_child_tax_credit_refusals():
    with pytest.raises(c.CreditError, match="Tax year"):
        c.child_tax_credit(tax_year=2009, filing_status="single", agi="1", qualifying_children=1,
                           tax_before_credits="1")
    with pytest.raises(c.CreditError, match="Filing status"):
        c.child_tax_credit(tax_year=2017, filing_status="other", agi="1", qualifying_children=1,
                           tax_before_credits="1")
    with pytest.raises(c.CreditError, match="whole number"):
        c.child_tax_credit(tax_year=2017, filing_status="single", agi="1", qualifying_children=-1,
                           tax_before_credits="1")
    with pytest.raises(c.CreditError, match="required"):
        c.child_tax_credit(tax_year=2017, filing_status="single", agi="1", qualifying_children=1,
                           tax_before_credits=None)
    with pytest.raises(c.CreditError, match="cannot be negative"):
        c.child_tax_credit(tax_year=2017, filing_status="single", agi="1", qualifying_children=1,
                           tax_before_credits="-1")


def test_additional_child_tax_credit_hand_cases_and_lines():
    # 2010: $10,000 - $3,000 = $7,000 x 15% = $1,050, limited by $1,500 unused CTC.
    r = c.additional_child_tax_credit(tax_year=2010, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="1500", earned_income="10000")
    assert r["credit"] == D("1050.00") and r["line_candidates"] == {"65": D("1050.00")}
    assert r["lines"]["5"] == "7000.00" and r["lines"]["6"] == "1050.00"
    # 2017: $20,000 - $3,000 = $17,000 x 15% = $2,550; $2,000 unused CTC is smaller.
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="2000", earned_income="20000")
    assert r["credit"] == D("2000.00") and r["line_candidates"] == {"67": D("2000.00")}
    # Exactly $3,000 earned income produces no additional credit.
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="1500", earned_income="3000")
    assert r["credit"] == D("0.00") and r["lines"]["6"] == "0.00"
    # Three or more children: line 11 ($8,000 - $2,000 = $6,000) exceeds line 6 ($2,550).
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=3,
                                      unused_child_tax_credit="5000", earned_income="20000",
                                      social_security_medicare_withheld="7000",
                                      se_tax_and_other_line8="1000",
                                      eic_and_excess_ss_line10="2000")
    assert (r["lines"]["6"], r["lines"]["9"], r["lines"]["11"], r["lines"]["12"], r["lines"]["13"]) == (
        "2550.00", "8000.00", "6000.00", "6000.00", "5000.00")
    assert r["credit"] == D("5000.00")
    # If line 6 already equals or exceeds line 3, Part III is skipped.
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=3,
                                      unused_child_tax_credit="4000", earned_income="30000")
    assert r["credit"] == D("4000.00") and "11" not in r["lines"]


@pytest.mark.parametrize("year,line", [(2010, "65"), (2011, "65"), (2012, "65"), (2013, "65"),
                                       (2014, "67"), (2015, "67"), (2016, "67"), (2017, "67")])
def test_additional_child_tax_credit_all_years(year, line):
    r = c.additional_child_tax_credit(tax_year=year, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="5000", earned_income="13000")
    # $13,000 - $3,000 = $10,000 x 15% = $1,500.
    assert r["credit"] == D("1500.00") and r["line_candidates"] == {line: D("1500.00")}


def test_additional_child_tax_credit_refusals_and_zero_paths():
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="0", earned_income="20000")
    assert r["credit"] == D("0.00")
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=0,
                                      unused_child_tax_credit="1000", earned_income="20000")
    assert r["credit"] == D("0.00") and "No qualifying child" in r["no_credit_reason"]
    r = c.additional_child_tax_credit(tax_year=2017, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="1000", earned_income="20000",
                                      form_2555=True)
    assert r["credit"] == D("0.00") and "Form 2555" in r["no_credit_reason"]
    with pytest.raises(c.CreditError, match="Tax year"):
        c.additional_child_tax_credit(tax_year=2009, filing_status="single", qualifying_children=1,
                                      unused_child_tax_credit="1", earned_income="2000")


def test_education_2010_layout_and_credit_limit():
    r = c.education_credits(tax_year=2010, filing_status="single", magi="50000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            tax_before_credits="5000")
    assert (r["aotc_tentative"], r["aotc_phased"], r["refundable_aotc"], r["nonrefundable_aotc"]) == (
        D("2500.00"), D("2500.00"), D("1000.00"), D("1500.00"))
    assert r["lines"]["2"] == "2500.00" and r["lines"]["15"] == "1500.00"
    assert r["lines"]["23"] == "1500.00" and r["line_candidates"] == {
        "66": D("1000.00"), "49": D("1500.00")}
    # 2011 LLC top threshold $61,000 single, range $10,000; MAGI $55,000 gives ratio 0.6.
    r = c.education_credits(tax_year=2011, filing_status="single", magi="55000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            lifetime_learning_expenses="5000", lifetime_learning_eligible=True,
                            tax_before_credits="2000")
    assert r["llc_tentative"] == D("1000.00") and r["llc_phased"] == D("600.00")
    assert r["lines"]["22"] == "600.00" and r["lines"]["23"] == "2000.00"
    assert r["line_candidates"] == {"66": D("1000.00"), "49": D("2000.00")}


def test_education_2012_to_2017_layout_and_phaseout():
    r = c.education_credits(tax_year=2012, filing_status="single", magi="50000",
                            students=[{"qualified_expenses": "1000", "eligible": True}],
                            lifetime_learning_expenses="5000", lifetime_learning_eligible=True,
                            tax_before_credits="5000")
    assert r["lines"] == {"1": "1000.00", "7": "1000.00", "8": "400.00", "9": "600.00",
                          "12": "1000.00", "18": "1000.00", "19": "1600.00"}
    assert r["line_candidates"] == {"66": D("400.00"), "49": D("1600.00")}
    # 2017 MFJ MAGI $175,000: AOTC top $180,000, range $20,000 -> ratio .25.
    r = c.education_credits(tax_year=2017, filing_status="mfj", magi="175000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            tax_before_credits="10000")
    assert r["aotc_ratio"] == D("0.250000")
    assert r["aotc_phased"] == D("625.00")
    assert r["refundable_aotc"] == D("250.00") and r["nonrefundable_aotc"] == D("375.00")
    assert r["llc_phased"] == D("0.00")
    assert r["line_candidates"] == {"68": D("250.00"), "50": D("375.00")}
    # 2017 single MAGI $85,000: top $90,000, range $10,000 -> ratio .5.
    r = c.education_credits(tax_year=2017, filing_status="single", magi="85000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            tax_before_credits="5000")
    assert r["refundable_aotc"] == D("500.00") and r["nonrefundable_aotc"] == D("750.00")
    # 2012+ Credit Limit Worksheet caps the sum of nonrefundable education credits at tax.
    r = c.education_credits(tax_year=2012, filing_status="single", magi="50000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            lifetime_learning_expenses="5000", lifetime_learning_eligible=True,
                            tax_before_credits="1200", other_credits="100")
    assert r["nonrefundable_education"] == D("1100.00")
    assert r["line_candidates"]["49"] == D("1100.00")


def test_education_refundable_flag_and_refusals():
    r = c.education_credits(tax_year=2010, filing_status="single", magi="50000",
                            students=[{"qualified_expenses": "4000", "eligible": True}],
                            tax_before_credits="5000", refundable_aotc=False)
    assert r["refundable_aotc"] == D("0.00") and r["nonrefundable_aotc"] == D("2500.00")
    assert r["line_candidates"] == {"66": D("0.00"), "49": D("2500.00")}
    # No students and no LLC expenses gives zero credit without error.
    r = c.education_credits(tax_year=2017, filing_status="single", magi="50000",
                            tax_before_credits="5000")
    assert r["line_candidates"] == {"68": D("0.00"), "50": D("0.00")}
    with pytest.raises(c.CreditError, match="Married filing separately"):
        c.education_credits(tax_year=2017, filing_status="mfs", magi="1",
                            students=[{"qualified_expenses": "1", "eligible": True}],
                            tax_before_credits="1")
    with pytest.raises(c.CreditError, match="dependent"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            students=[{"qualified_expenses": "1", "eligible": True}],
                            tax_before_credits="1", claimed_as_dependent=True)
    with pytest.raises(c.CreditError, match="nonresident"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            students=[{"qualified_expenses": "1", "eligible": True}],
                            tax_before_credits="1", nonresident_alien=True)
    with pytest.raises(c.CreditError, match="needs qualified_expenses and eligible"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            students=["1000"], tax_before_credits="1")
    with pytest.raises(c.CreditError, match="needs eligible=True"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            students=[{"qualified_expenses": "1000"}], tax_before_credits="1")
    with pytest.raises(c.CreditError, match="lifetime_learning_eligible"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            lifetime_learning_expenses="1000", tax_before_credits="1")
    with pytest.raises(c.CreditError, match="not built"):
        c.education_credits(tax_year=2009, filing_status="single", magi="1",
                            students=[{"qualified_expenses": "1", "eligible": True}],
                            tax_before_credits="1")
    with pytest.raises(c.CreditError, match="required"):
        c.education_credits(tax_year=2017, filing_status="single", magi="1",
                            students=[{"qualified_expenses": "1", "eligible": True}],
                            tax_before_credits=None)


def test_source_pin_constants_match_manifest():
    assert set(c.SOURCE_FILES) == set(c.YEARS)
    assert all(len(c.SOURCE_FILES[y]) == 4 for y in c.YEARS)
    assert SOURCES[2017]["pdf_sha256"] == c.SOURCE_FILES[2017]["i1040gi--2017.pdf"]
