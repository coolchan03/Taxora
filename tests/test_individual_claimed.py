"""A single filer someone else can claim as a dependent, on 2025 and 2026 Form 1040 filing copies.

The standard deduction is earned income plus 450, at least 1,350 and no more than the usual one.
"""
from decimal import Decimal

import pytest

from taxora import individual_filing, individual_simple
from taxora.diagnostics import DiagnosticError
from test_individual_2026 import wage
from test_individual_filing import approve, joint, single

ENGINE = {2025: individual_filing, 2026: individual_simple}
YEARS = pytest.mark.parametrize("year", [2025, 2026])


def student(year, wages="8000", interest="1000", kiddie=False):
    q = wage(wages, withheld="500") if year == 2026 else single()
    q["income"] = {"wages": wages, "medicare_wages": wages, "interest": interest}
    q["payments"] = {"w2_withholding": "500"}
    q["confirm"]["claimed_as_dependent"] = True
    q["claimed_by_another"] = {"form_8615_not_needed": kiddie}
    return q


def amounts(year, q, *lines):
    got = ENGINE[year].compute(q)
    return [Decimal(got[n]) for n in lines]


@YEARS
@pytest.mark.parametrize("wages, interest, deduction, taxable", [
    ("8000", "1000", 8450, 550), ("0", "1400", 1350, 50), ("500", "1400", 1350, 550), ("60000", "0", None, None)])
def test_the_deduction_follows_earned_income(year, wages, interest, deduction, taxable):
    usual = 15750 if year == 2025 else 16100
    assert amounts(year, student(year, wages, interest), "12e", "15") == [deduction or usual, 60000 - usual if taxable is None else taxable]


@YEARS
def test_low_wages_bring_no_question_about_the_earned_income_credit(year):
    assert amounts(year, student(year), "27a") == [0]


@YEARS
def test_more_than_2700_of_other_income_asks_about_form_8615(year):
    assert amounts(year, student(year, interest="1500"), "15")          # no question
    q = student(year, interest="2701")
    q["interest_payers"] = [["Bank", "2701"]] if year == 2026 else [{"name": "Bank", "amount": "2701"}]
    if year == 2025:
        q["foreign_trust"] = False
    with pytest.raises(DiagnosticError, match="8615"):
        ENGINE[year].compute(q)
    q["claimed_by_another"] = {"form_8615_not_needed": True}
    assert amounts(year, q, "15") == [8000 + 2701 - 8450]


@YEARS
def test_what_a_claimed_filer_cannot_take(year):
    q = student(year)
    q["adjustments"] = {"student_loan_interest": "100"}
    with pytest.raises(DiagnosticError, match="student_loan_interest"):
        ENGINE[year].compute(q)
    for entry in ("education", "savers_credit", "hsa", "dependents"):
        with pytest.raises(DiagnosticError, match=entry):
            ENGINE[year].compute({**student(year), entry: {}})
    q = student(year)
    q["confirm"]["claimed_as_dependent"] = False
    with pytest.raises(DiagnosticError, match="claimed_as_dependent"):
        ENGINE[year].compute(q)
    both = {**student(year), **{k: joint()[k] for k in ("filing_status", "spouse")}}
    if year == 2026:
        both["citizen_or_work_authorized"]["spouse"] = True
    with pytest.raises(DiagnosticError, match="single"):
        ENGINE[year].compute(both)


@YEARS
def test_the_copy_checks_the_box(year):
    q, engine = student(year), ENGINE[year]
    folder = engine.default_template_dir() if year == 2025 else engine.template_dir(2026)
    if folder is None:
        pytest.skip("official PDFs not downloaded")
    grant = approve(q) if year == 2026 else engine.approve(q, reviewer="Alex Owner", date="2027-01-02", digest=engine.digest(q))
    assert engine.build_pdf(q, folder, approval=grant)
    if year == 2025:
        assert engine.figure(q)["1040"][2, "cb1"] == "X"
    else:
        from taxora import individual_2026
        assert individual_2026.header(q, [])[2, "cb1"] == "X"


def test_the_2026_entry_form_takes_a_claimed_filer():
    from taxora import individual_entry as e
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", "claimed.yes": "1"}
    assert set(typed) | {"claimed.form_8615_not_needed"} <= {name for _title, fields in e.SECTIONS for name, *_ in fields}
    q = e.build(typed)
    assert q["claimed_by_another"] == {"form_8615_not_needed": False} and q["confirm"]["claimed_as_dependent"] is True
    assert e.build({**typed, "claimed.form_8615_not_needed": "1"})["claimed_by_another"] == {"form_8615_not_needed": True}
    assert e.build({"tax_year": "2026", "none_apply": "1"})["confirm"]["claimed_as_dependent"] is False
