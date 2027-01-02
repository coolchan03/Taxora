"""2025 Form 1040 with dependents: child tax credit, other dependent credit, head of household.

Hand figures (2025 Tax Table midpoints; credit $2,200 a child under 17, $500 another dependent):
HOH, wages 70,000: 70,000 - 23,625 = 46,375; 1,700 + 12% x (46,375 - 17,000) = 5,225. Two children:
4,400 off, so 825 tax; 3,000 withheld gives 2,175 back.
Joint, wages 100,000, two children and a parent: 7,746 - 4,900 = 2,846; 7,000 withheld gives 4,154 back.
Joint, wages 70,000, three children: tax 4,146, all covered by the credit; the other 2,454 is refundable.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import TEMPLATES, approve, joint, needs_templates, pages, single


def child(n, born="2016-05-01", **kw):
    return dict({"first": f"Kid{n}", "last": "Sample", "ssn": f"000-00-01{n:02d}", "relationship": "Daughter",
                 "birth_date": born, "lived_with_you_over_half_year": True, "lived_in_us": True,
                 "full_time_student": False, "disabled": False, "meets_dependent_tests": True,
                 "us_citizen_or_resident": True}, **kw)


def with_dependents(q, *dependents, withheld=None, wages=None):
    q["dependents"] = list(dependents)
    q["confirm"]["has_dependents"] = True
    if wages:
        q["income"].update(wages=wages, medicare_wages=wages)
    if withheld:
        q["payments"]["w2_withholding"] = withheld
    return q


def hoh():
    q = with_dependents(single(), child(1), child(2, "2012-01-31"), wages="70000", withheld="3000")
    q.update(filing_status="hoh", paid_over_half_cost_of_home=True)
    return q


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_head_of_household_with_two_children():
    assert amounts(hoh(), "16", "19", "28", "34") == [5225, 4400, 0, 2175]


def test_a_parent_counts_for_the_other_dependent_credit():
    parent = child(3, "1950-02-02", relationship="Parent", lived_with_you_over_half_year=False)
    q = with_dependents(joint(), child(1), child(2), parent)
    assert amounts(q, "19", "28", "34") == [4900, 0, 4154]


def test_the_unused_child_credit_is_refunded():
    q = with_dependents(joint(), child(1), child(2), child(3), wages="70000", withheld="2000")
    q["income"]["ss_medicare_withheld"] = "5355"
    assert amounts(q, "16", "19", "28", "34") == [4146, 4146, 2454, 4454]


def test_a_17_year_old_gets_the_smaller_credit():
    q = with_dependents(joint(), child(1, "2008-12-31"))
    assert amounts(q, "19") == [500]


@pytest.mark.parametrize("change, word", [
    (lambda q: q.pop("paid_over_half_cost_of_home"), "half"),
    (lambda q: q["dependents"].clear(), "dependent"),
    (lambda q: q["dependents"][0].update(meets_dependent_tests=False), "tests"),
    (lambda q: q["dependents"][0].update(birth_date="2026-01-01"), "birth_date"),
    (lambda q: q["dependents"][0].update(ssn="123"), "ssn"),
    (lambda q: q["dependents"][0].update(relationship="Friend"), "relationship"),
    (lambda q: q["dependents"][1].update(ssn="000-00-0001"), "ssn"),
    (lambda q: q["income"].update(wages="40000", medicare_wages="40000"), "earned income credit"),
    (lambda q: q["dependents"].extend([child(n) for n in range(3, 7)]), "four"),
])
def test_anything_unsupported_is_refused(change, word):
    q = hoh()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


@needs_templates
def test_the_filing_copy_carries_the_dependents_and_schedule_8812():
    q = hoh()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 4 and all("NOT FOR FILING" not in t for t in text)
    assert "Kid1" in text[0]
    assert "Schedule 8812" in text[2] and "4400" in text[2].replace(",", "")
    assert "3400.00" not in text[3]         # line 16a is zero, so Part II stays blank
