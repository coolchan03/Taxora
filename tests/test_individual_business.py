"""2025 Form 1040 with one cash-method business: Schedules C, SE, Form 8995, Schedules 1 and 2.

Hand figures: single, receipts 60,000, expenses 10,000: profit 50,000. SE tax 50,000 x .9235 x .153 = 7,064.78,
half 3,532.39. AGI 46,467.61. QBI deduction 20% of (46,467.61 - 15,750) = 6,143.52. Taxable 24,574.09,
tax table 2,711. Total tax 9,775.78.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single

BUSINESS = {"who": "taxpayer", "description": "Lawn care", "code": "561730", "gross_receipts": "60000",
            "expenses": {"8": "1000", "22": "9000"}, "materially_participated": True,
            "made_1099_payments": False}


def owner(**business):
    q = single()
    q["income"] = {}
    q["payments"] = {"estimated_payments": "9000"}
    q["business"] = dict(BUSINESS, **business)
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_a_business_profit_flows_through_to_the_1040():
    got = amounts(owner(), "8", "10", "11a", "13a", "15", "16", "23", "24")
    assert got == [50000, Decimal("3532.39"), Decimal("46467.61"), Decimal("6143.52"), Decimal("24574.09"),
                   2711, Decimal("7064.78"), Decimal("9775.78")]


def test_a_low_profit_business_can_claim_the_earned_income_credit():
    q = owner(gross_receipts="12000", expenses={"8": "1000"})
    q["payments"] = {}
    q["earned_income_credit"] = {"taxpayer_birth_date": "1995-03-04", "could_be_qualifying_child_of_another": False,
                                 "no_prior_disallowance": True}
    q["confirm"]["claims_earned_income_credit"] = True
    # profit 11,000, half SE tax 777.14, earned income 10,222.86: table credit for no children
    assert amounts(q, "27a")[0] > 0


def test_w2_wages_above_the_social_security_base_are_refused():
    q = owner()
    q["income"] = {"wages": "130000", "medicare_wages": "130000"}
    with pytest.raises(DiagnosticError, match="176,100"):
        f.compute(q)


@pytest.mark.parametrize("change, word", [
    ({"gross_receipts": "5000"}, "loss"),
    ({"code": "12"}, "code"),
    ({"description": " "}, "description"),
    ({"who": "spouse"}, "who"),
    ({"expenses": {"9": "100"}}, "line 9"),
    ({"expenses": [1]}, "expenses"),
    ({"materially_participated": False}, "materially_participated"),
    ({"made_1099_payments": True}, "made_1099_payments"),
    ({"inventory": "5"}, "business takes only"),
])
def test_what_does_not_fit_is_refused(change, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(owner(**change))


@needs_templates
def test_the_filing_copy_carries_the_business_forms():
    q = owner()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    for title, amount in (("Profit or Loss From Business", "50000.00"), ("Self-Employment Tax", "7064.78"),
                          ("Qualified Business Income", "6143.52")):
        assert any(title in t and amount in t for t in text), title
    assert sum("000-00-0001" in t or "000000001" in t for t in text) >= 5


def test_schedule_se_prints_the_net_profit_on_line_2():
    from taxora import individual_simple_business as b
    c, se = b.figure(owner(), Decimal(0), f._money)
    assert b.printed(owner(), c, se, None, "Sam Sample")["1040sse"][(1, "2")] == "50000.00"
