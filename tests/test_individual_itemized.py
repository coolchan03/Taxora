"""2025 Form 1040 with Schedule A.

Hand figures: single, wages 100,000; state income tax 6,000 + real estate 5,000 + mortgage interest 12,000
+ cash gifts 2,000 = 25,000 itemized; taxable 75,000; tax table 75,000-75,050 gives 11,420.
"""
from decimal import Decimal

import pytest

from taxora import individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single

ITEMS = {"state_income_taxes": "6000", "real_estate_taxes": "5000", "mortgage_interest": "12000",
         "mortgage_average_balance": "300000", "cash_gifts": "2000"}


def itemizer(wages="100000", **items):
    q = single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"w2_withholding": "12000"}
    q["itemized"] = dict(ITEMS, **items)
    q["confirm"]["itemizes"] = True
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_itemized_deductions_replace_the_standard_deduction():
    assert amounts(itemizer(), "12e", "15", "16", "34") == [25000, 75000, 11420, 580]


def test_medical_counts_only_above_7_5_percent_of_income():
    assert amounts(itemizer(medical="9000"), "12e") == [26500]


def test_state_and_local_taxes_are_capped():
    assert amounts(itemizer(state_income_taxes="30000", real_estate_taxes="30000"), "12e") == [54000]


@pytest.mark.parametrize("items, word", [
    ({"mortgage_average_balance": "800000"}, "750,000"),
    ({"mortgage_average_balance": "0"}, "mortgage_average_balance"),
    ({"cash_gifts": "70000"}, "60%"),
    ({"state_income_taxes": "0", "real_estate_taxes": "0", "mortgage_interest": "0", "cash_gifts": "100"},
     "standard deduction"),
    ({"car_loan": "5"}, "itemized takes only"),
])
def test_what_does_not_fit_is_refused(items, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(itemizer(**items))


def test_itemized_that_is_not_a_table_is_refused():
    q = itemizer()
    q["itemized"] = [1]
    with pytest.raises(DiagnosticError, match="itemized takes only"):
        f.compute(q)


@needs_templates
def test_the_filing_copy_carries_schedule_a():
    q = itemizer()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Itemized Deductions" in t and "25000.00" in t for t in text)
