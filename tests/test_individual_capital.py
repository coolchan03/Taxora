"""2025 Form 1040 with Schedule D for 1099-B sales with basis reported and no adjustments.

Hand figures: single, wages 50,000, long-term 12,000 sold for 10,000 cost plus 500 of distributions:
line 7a 2,500, taxable 36,750, the 2,500 at 0%, tax table on 34,250 gives 3,875.
"""
from decimal import Decimal

import pytest

from taxora import individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single


def investor(**income):
    q = single()
    q["income"] = {"wages": "50000", "medicare_wages": "50000",
                   **(income or {"long_term_proceeds": "12000", "long_term_cost": "10000",
                                 "capital_gain_distributions": "500"})}
    q["payments"] = {"w2_withholding": "5000"}
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_long_term_gains_are_taxed_at_capital_gain_rates():
    assert amounts(investor(), "7a", "11a", "16") == [2500, 52500, 3875]


def test_a_loss_reduces_income_by_at_most_3000():
    got = amounts(investor(short_term_proceeds="1000", short_term_cost="6000"), "7a", "11a")
    assert got == [-3000, 47000]


@pytest.mark.parametrize("income, word", [
    ({"short_term_proceeds": "100"}, "short_term_cost"),
    ({"long_term_cost": "100"}, "long_term_proceeds"),
    ({"long_term_proceeds": "-1", "long_term_cost": "0"}, "long_term_proceeds"),
])
def test_half_entered_sales_are_refused(income, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(investor(**income))


@needs_templates
def test_the_filing_copy_carries_schedule_d():
    q = investor()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Capital Gains and Losses" in t and "12000.00" in t and "2500.00" in t for t in text)
