"""2025 Form 1040: age 65 or blind, retirement income, and Schedule B.

Hand figures (2025): age 70, single, pension 40,000 and Social Security 20,000: Pub. 915 worksheet gives
17,000 taxable; AGI 57,000 less 17,750 standard deduction and the 6,000 senior deduction is 33,250;
Tax Table 3,755. Pension 85,000 at 65: senior deduction 6,000 - 6% of 10,000 = 5,400; tax on 61,850 is 8,527.
Wages 60,000 and interest 2,000: 46,250 taxable, tax 5,315.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single


def retiree(**income):
    q = single()
    q["taxpayer"]["born_before_1961"] = True
    q["confirm"]["age_65_or_blind"] = True
    q["income"] = income or {"pensions": "40000", "pensions_taxable": "40000", "social_security": "20000"}
    q["payments"] = {"form1099_withholding": "5000"}
    return q


def with_interest():
    q = single()
    q["income"]["interest"] = "2000"
    q["interest_payers"] = [["Bank A", "1200"], ["Bank B", "800"]]
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_a_retiree_with_a_pension_and_social_security():
    assert amounts(retiree(), "6a", "6b", "11a", "12e", "13b", "16", "34") == [20000, 17000, 57000, 17750, 6000, 3755, 1245]


def test_the_senior_deduction_phases_out():
    assert amounts(retiree(pensions="85000", pensions_taxable="85000"), "13b", "16") == [5400, 8527]


def test_blind_and_65_adds_twice():
    q = retiree()
    q["taxpayer"]["blind"] = True
    assert amounts(q, "12e") == [19750]


def test_interest_over_the_limit_uses_schedule_b():
    assert amounts(with_interest(), "2b", "16") == [2000, 5315]


@pytest.mark.parametrize("make, change, word", [
    (retiree, lambda q: q["confirm"].update(age_65_or_blind=False), "age_65_or_blind"),
    (with_interest, lambda q: q.pop("interest_payers"), "interest_payers"),
    (with_interest, lambda q: q["interest_payers"].pop(), "add up"),
    (with_interest, lambda q: q.update(interest_payers=[[f"B{n}", "133.33"] for n in range(15)]), "14"),
    (retiree, lambda q: q["income"].update(pensions_taxable="50000"), "more than"),
])
def test_what_does_not_fit_is_refused(make, change, word):
    q = make()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


@needs_templates
def test_the_filing_copies_carry_schedules_1a_and_b():
    q = retiree()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 4 and "Schedule 1-A" in text[2] and "6000" in text[3]
    q = with_interest()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 3 and "Bank A" in text[2] and "Bank B" in text[2]


@pytest.mark.parametrize("value", [-1, 5, None, "x", [1]])
def test_income_that_is_not_a_table_is_refused_not_crashed(value):
    q = retiree()
    q["income"] = value
    with pytest.raises(DiagnosticError, match="income"):
        f.compute(q)
