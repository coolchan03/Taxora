"""Educator expenses and student loan interest (Schedule 1 lines 11 and 21), 2025 i1040gi limits."""
from decimal import Decimal

import pytest

from taxora import individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, needs_templates, pages, single


def teacher(wages="50000", **adjustments):
    q = single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["adjustments"] = adjustments or {"educator_expenses": "400", "student_loan_interest": "3000"}
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_both_deductions_are_capped():
    assert amounts(teacher(), "10", "11a") == [2800, 47200]


def test_student_loan_interest_phases_out():
    assert amounts(teacher("92500", student_loan_interest="2500"), "10", "11a") == [1250, 91250]
    assert amounts(teacher("100000", student_loan_interest="2500"), "11a") == [100000]


def test_a_spouse_deduction_needs_a_joint_return():
    with pytest.raises(DiagnosticError, match="joint"):
        f.compute(teacher(spouse_educator_expenses="100"))


def test_unknown_adjustments_are_refused():
    with pytest.raises(DiagnosticError, match="adjustments takes only"):
        f.compute(teacher(ira="100"))


@needs_templates
def test_the_filing_copy_carries_schedule_1():
    q = teacher()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Adjustments to Income" in t and "300.00" in t and "2500.00" in t for t in text)
