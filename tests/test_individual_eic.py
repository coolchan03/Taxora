"""2025 Form 1040: earned income credit (with Schedule EIC) and unemployment (Schedule 1).

Hand figures: single age 30, wages 15,000: no tax, EIC 312 from the table, 500 withheld, refund 812.
HOH with one child, wages 25,000: tax 139 removed by the child credit, 1,700 refundable child credit,
EIC 4,060, 1,000 withheld: refund 6,760. Wages 40,000 plus 5,000 unemployment: 29,250 taxable, tax 3,275.
"""
from decimal import Decimal

import pytest

from taxora import individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single
from test_individual_dependents import child, with_dependents


def claim(q, born="1995-03-04"):
    q["earned_income_credit"] = {"taxpayer_birth_date": born, "could_be_qualifying_child_of_another": False,
                                 "no_prior_disallowance": True}
    q["confirm"]["claims_earned_income_credit"] = True
    return q


def low_single():
    q = claim(single())
    q["income"] = {"wages": "15000", "medicare_wages": "15000"}
    q["payments"] = {"w2_withholding": "500"}
    return q


def low_parent():
    q = with_dependents(single(), child(1, months_in_home=12), wages="25000", withheld="1000")
    q.update(filing_status="hoh", paid_over_half_cost_of_home=True)
    return claim(q)


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_the_credit_without_a_child():
    assert amounts(low_single(), "16", "27a", "34") == [0, 312, 812]


def test_the_credit_with_a_child():
    assert amounts(low_parent(), "19", "27a", "28", "34") == [139, 4060, 1700, 6760]


def test_someone_too_young_gets_no_credit():
    q = low_single()
    q["earned_income_credit"]["taxpayer_birth_date"] = "2003-03-04"
    assert amounts(q, "27a") == [0]


def test_unemployment_goes_through_schedule_1():
    q = single()
    q["income"] = {"wages": "40000", "medicare_wages": "40000", "unemployment": "5000"}
    assert amounts(q, "8", "11a", "16") == [5000, 45000, 3275]


@pytest.mark.parametrize("make, change, word", [
    (low_single, lambda q: (q.pop("earned_income_credit"), q["confirm"].update(claims_earned_income_credit=False)),
     "earned income credit"),
    (low_single, lambda q: q["confirm"].update(claims_earned_income_credit=False), "claims_earned_income_credit"),
    (low_single, lambda q: q["earned_income_credit"].update(no_prior_disallowance=False), "8862"),
    (low_single, lambda q: q["earned_income_credit"].update(taxpayer_birth_date="soon"), "birth_date"),
    (low_single, lambda q: q.update(earned_income_credit=[1]), "earned_income_credit"),
    (low_parent, lambda q: q["dependents"][0].pop("months_in_home"), "months_in_home"),
    (low_parent, lambda q: q["dependents"][0].update(months_in_home=13), "months_in_home"),
])
def test_what_does_not_fit_is_refused(make, change, word):
    q = make()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


@needs_templates
def test_the_filing_copy_carries_schedule_eic_and_schedule_1():
    q = low_parent()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Schedule EIC" in t and "Kid1 Sample" in t for t in text)
    q = single()
    q["income"]["unemployment"] = "5000"
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("SCHEDULE 1" in t.upper() and "5000.00" in t for t in text[2:])
