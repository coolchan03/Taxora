"""Tax year 2026 Form 1040 filing copy (first scope).

Hand figures (Publication 1040 (2026) tax table): single, wages 50,000: deduction 16,100, taxable 33,900,
tax 3,823, withheld 5,000, refund 1,177. Head of household, one child of 8, wages 60,000 and interest 2,000:
deduction 24,150, taxable 37,850, tax 4,191 less 2,200 child credit = 1,991.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_dependents import child, with_dependents
from test_individual_filing import approve, joint, pages, single  # noqa: F401


def wage(amount="50000", withheld="5000"):
    q = to_2026(single())
    q["income"] = {"wages": amount, "medicare_wages": amount}
    q["payments"] = {"w2_withholding": withheld}
    return q


def to_2026(q):
    q["tax_year"] = 2026
    q["citizen_or_work_authorized"] = {who: True for who in ("taxpayer", "spouse") if who in q}
    return q


def family():
    q = with_dependents(single(), child(1), wages="60000", withheld="5000")
    q.update(filing_status="hoh", paid_over_half_cost_of_home=True)
    q["dependents"][0]["birth_date"] = "2018-05-01"
    q["income"]["interest"] = "2000"
    q["interest_payers"] = [["Bank", "2000"]]
    return to_2026(q)


def templates():
    return f.template_dir(2026)


needs_2026 = pytest.mark.skipif(templates() is None, reason="official 2026 PDFs not downloaded")


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_a_2026_wage_return_uses_2026_figures():
    assert amounts(wage(), "12e", "15", "16", "34") == [16100, 33900, 3823, 1177]


def test_the_child_credit_is_2026():
    assert amounts(family(), "12e", "19", "24") == [24150, 2200, 1991]


@pytest.mark.parametrize("change, word", [
    (lambda q: q.update(itemized={}), "Schedule A"),
    (lambda q: q.pop("citizen_or_work_authorized"), "citizen_or_work_authorized"),
    (lambda q: q["income"].update(wages="15000", medicare_wages="15000"), "earned income credit"),
])
def test_what_2026_cannot_print_yet_is_refused(change, word):
    q = wage()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


def test_a_refundable_child_credit_needs_schedule_3a():
    q = family()
    q["income"] = {"wages": "25000", "medicare_wages": "25000"}
    q.pop("interest_payers")
    q["decline_earned_income_credit"] = True
    with pytest.raises(DiagnosticError, match="3-A"):
        f.compute(q)


def test_the_earned_income_credit_can_be_declined():
    q = wage("15000")
    q["decline_earned_income_credit"] = True
    assert amounts(q, "27a") == [0]


@needs_2026
def test_the_2026_filing_copy_carries_identity_and_schedules():
    q = family()
    draft = pages(f.build_pdf(q, templates()))
    assert all("NOT FOR FILING" in t for t in draft)
    text = pages(f.build_pdf(q, templates(), approval=f.approve(
        q, reviewer="R", date="2027-01-01", digest=f.digest(q))))
    assert not any("NOT FOR FILING" in t or "REVIEW COPY" in t.upper() for t in text)
    assert "Sam" in text[0] and "000000001" in text[0].replace("-", "").replace(" ", "")
    for title in ("Individual Income Tax Return", "Interest and Ordinary Dividends",
                  "Credits for Qualifying Children"):
        assert any(title in t and "2026" in t for t in text), title


@needs_2026
def test_2026_schedules_d_and_8812_are_complete():
    q = family()
    q["income"].update(long_term_proceeds="5000", long_term_cost="4000")
    text = pages(f.build_pdf(q, templates()))
    sales = next(t for t in text if "Capital Gains and Losses" in t)
    assert "5000.00" in sales and "4000.00" in sales
    credits = next(t for t in text if "Additional Child Tax Credit for All Filers" in t)
    assert "1700.00" not in credits          # line 16a is zero, so the form says stop there


def test_the_fill_in_form_writes_a_2026_return():
    from taxora import individual_entry

    typed = {"tax_year": "2026", "filing_status": "single", "taxpayer.first": "Sam", "taxpayer.last": "Sample",
             "taxpayer.ssn": "000-00-0001", "taxpayer.occupation": "Teacher", "taxpayer_citizen": "yes", "address.street": "1 Main St",
             "address.city": "Austin", "address.state": "TX", "address.zip": "78701", "income.wages": "50000",
             "income.medicare_wages": "50000", "payments.w2_withholding": "5000", "digital_assets": "no",
             "none_apply": "1"}
    q = individual_entry.build(typed)
    assert amounts(q, "16", "34") == [3823, 1177]


@needs_2026
def test_the_command_line_writes_a_2026_copy(tmp_path):
    import json

    from taxora import filing_approval

    source, target = tmp_path / "q.json", tmp_path / "draft.pdf"
    source.write_text(json.dumps(wage()), encoding="utf-8")
    assert filing_approval.main(["--form", "1040", str(source), str(target)]) == 0
    assert "2026" in pages(target.read_bytes())[0]


@pytest.mark.parametrize("year", [[], {}, "2026", 2027])
def test_a_bad_tax_year_is_a_refusal(year):
    q = wage()
    q["tax_year"] = year
    with pytest.raises(DiagnosticError, match="tax_year"):
        f.compute(q)


def senior(wages="50000"):
    q = wage(wages)
    q["taxpayer"]["born_before_1962"] = True
    q["confirm"]["age_65_or_blind"] = True
    return q


def test_the_2026_senior_deduction():
    # deduction 16,100 + 2,050; Schedule 1-A 6,000; taxable 25,850; tax 2,857
    assert amounts(senior(), "12e", "13b", "15", "16") == [18150, 6000, 25850, 2857]


def test_the_2026_senior_deduction_phases_out():
    assert amounts(senior("100000"), "13b") == [4500]      # 6,000 less 6% of 25,000


@needs_2026
def test_the_2026_copy_prints_schedule_1a():
    text = pages(f.build_pdf(senior(), templates()))
    assert "6000.00" in text[1]                            # Form 1040 line 13a is on page 2
    seniors = next(t for t in text if "Enhanced Deduction for Seniors" in t)
    assert "6000.00" in seniors and "75000.00" in seniors


def test_the_age_box_on_line_12d_is_ticked():
    from taxora import individual_2026

    assert individual_2026.header(senior(), [])[(2, "cb5")] == "X"


def test_2026_adjustments_use_2026_limits():
    # Rev. Proc. 2025-32 .12 ($350 educator) and .29 (phase-out 175,000-205,000 joint)
    q = wage()
    q["adjustments"] = {"educator_expenses": "400", "student_loan_interest": "1000"}
    assert amounts(q, "10", "11a") == [1350, 48650]
    q = to_2026(joint())
    q["income"] = {"wages": "190000", "medicare_wages": "190000"}
    q["adjustments"] = {"student_loan_interest": "2500"}
    assert amounts(q, "10") == [1250]


@needs_2026
def test_the_2026_copy_prints_adjustments_on_schedule_1():
    q = wage()
    q["adjustments"] = {"educator_expenses": "400"}
    page = next(t for t in pages(f.build_pdf(q, templates())) if "Deductible part of self-employment tax" in t)
    assert "350.00" in page


def owner(receipts="40000", wages=None):
    q = wage(wages or "0")
    if not wages:
        q["income"], q["payments"] = {}, {}
    q["business"] = {"who": "taxpayer", "description": "Consulting", "code": "541600", "gross_receipts": receipts,
                     "expenses": {"18": "1000"}, "materially_participated": True, "made_1099_payments": False}
    return q


def test_2026_self_employment():
    # profit 39,000; SE tax 5,510.53; half 2,755.27; QBI limited to 20% of 20,144.73; income tax 1,687
    got = amounts(owner(), "8", "10", "11a", "13a", "16", "23", "24")
    assert got == [39000, Decimal("2755.27"), Decimal("36244.73"), Decimal("4028.94"), 1687, Decimal("5510.53"),
                   Decimal("7197.53")]


def test_the_2026_minimum_business_deduction():
    # 26 USC 199A(i) and Form 8995 (2026) line 16: $400 when active business income is at least $1,000
    assert amounts(owner("2500", wages="30000"), "13a") == [400]


def test_2026_wage_base_covers_wages_plus_profit():
    assert amounts(owner("5000", wages="180000"), "23")          # under the 2026 base of 184,500
    with pytest.raises(DiagnosticError, match="184,500"):
        f.compute(owner("6000", wages="180000"))


@needs_2026
def test_the_2026_copy_prints_the_business_schedules():
    text = pages(f.build_pdf(owner(), templates()))
    for words, value in (("Profit or Loss From Business", "39000.00"), ("Self-Employment Tax", "5510.53"),
                         ("Simplified Computation", "4028.94"), ("Additional Taxes", "5510.53")):
        assert any(words in t and value in t and "2026" in t for t in text), words
