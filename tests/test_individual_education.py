"""Education credits (Form 8863 and Schedule 3) on the Form 1040 filing copy.

Sources: 26 USC 25A: American opportunity credit = 100% of the first 2,000 plus 25% of the next 2,000 of
expenses, 40% refundable; lifetime learning credit = 20% of up to 10,000; both phase out from 80,000 to
90,000 of modified AGI (single) and are barred on a separate return.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import pages, single

ANSWERS = {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
           "line25_completed_first_4_years": False, "line26_drug_felony": False}


def student(credit="llc", expenses="5000", ssn="000-00-0001", **extra):
    out = {"ssn": ssn, "credit": credit, "expenses": expenses,
           "institution": {"name": "State College", "address": "1 College Way, Austin, TX 78701",
                           "ein": "74-0000001", "received_1098t": True, "prior_1098t_box7": False}}
    if credit == "aoc":
        out["answers"] = dict(ANSWERS)
    out.update(extra)
    return out


def school(*students, year=2025, wages="50000", no_refundable=False):
    q = single()
    q.update(income={"wages": wages, "medicare_wages": wages},
             education={"students": list(students) or [student()], "no_refundable_aoc": no_refundable})
    if year == 2026:
        q.update(tax_year=2026, citizen_or_work_authorized={"taxpayer": True})
    return q


def get(q, *lines):
    got = f.compute(q)
    return [Decimal(got.get(n) or 0) for n in lines]


def plain(year=2025, wages="50000"):
    q = school(year=year, wages=wages)
    del q["education"]
    return q


def test_lifetime_learning_credit_lowers_the_tax():
    before = get(plain(), "24")[0]
    assert get(school(), "20", "29", "24") == [1000, 0, before - 1000]


def test_american_opportunity_splits_refundable_and_nonrefundable():
    assert get(school(student("aoc", "4000")), "20", "29") == [1500, 1000]


def test_the_credit_phases_out():
    assert get(school(student("aoc", "4000"), wages="85000"), "20", "29") == [750, 500]
    with pytest.raises(DiagnosticError, match="zero"):
        f.compute(school(wages="90000"))


def test_2026_gives_the_nonrefundable_credit_only():
    before = get(plain(2026), "24")[0]
    assert get(school(year=2026), "20", "24") == [1000, before - 1000]
    with pytest.raises(DiagnosticError, match="3-A"):
        f.compute(school(student("aoc", "4000"), year=2026))
    assert get(school(student("aoc", "4000"), year=2026, no_refundable=True), "20") == [2500]


@pytest.mark.parametrize("change, word", [
    (lambda q: q["education"].update(students=[]), "students"),
    (lambda q: q["education"].pop("no_refundable_aoc"), "no_refundable_aoc"),
    (lambda q: q["education"]["students"][0].update(ssn="000-00-0009"), "taxpayer, spouse or a listed dependent"),
    (lambda q: q["education"]["students"].append(student()), "once"),
    (lambda q: q["education"]["students"][0].update(credit="x"), "aoc"),
    (lambda q: q["education"]["students"][0]["institution"].pop("name"), "institution"),
    (lambda q: q["education"]["students"][0]["institution"].update(ein="12"), "ein"),
    (lambda q: q["education"]["students"][0]["institution"].update(received_1098t=False), "1098-T"),
    (lambda q: q["education"]["students"][0].pop("answers", None) or q["education"]["students"][0].update(credit="aoc"),
     "23"),
])
def test_education_refusals(change, word):
    q = school()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


def test_a_separate_return_has_no_education_credit():
    from test_individual_mfs import separate
    q = separate()
    q["education"] = school()["education"]
    with pytest.raises(DiagnosticError, match="separately"):
        f.compute(q)


@pytest.mark.parametrize("year", [2025, 2026])
def test_the_copy_carries_form_8863_and_schedule_3(year):
    folder = f.template_dir(year)
    if not (folder / f"f8863--{year}.pdf").is_file():
        pytest.skip("official PDFs not downloaded")
    q = school(student("llc", "5000"), student("llc", "1234", ssn="000-00-0003"), year=year, wages="60000")
    q["dependents"] = [{"first": "Kid", "last": "Sample", "ssn": "000-00-0003", "relationship": "Son",
                        "birth_date": "2005-03-01", "lived_with_you_over_half_year": True, "lived_in_us": True,
                        "full_time_student": True, "disabled": False, "us_citizen_or_resident": True,
                        "meets_dependent_tests": True}]
    q["confirm"]["has_dependents"] = True
    q["decline_earned_income_credit"] = True
    text = pages(f.build_pdf(q, folder))
    form = [p for p in text if "State College" in p]
    assert len(form) == 2 and any("Kid Sample" in p for p in form)     # one Part III page per student
    assert sum("Part I Refundable American Opportunity" in " ".join(p.split()) for p in text) == 1
    assert any("Additional Credits and Payments" in " ".join(p.split()) for p in text)


def test_the_fill_in_form_writes_an_education_credit():
    from taxora import individual_entry

    typed = {"filing_status": "single", "taxpayer.first": "Sam", "taxpayer.last": "Sample",
             "taxpayer.ssn": "000-00-0001", "taxpayer.occupation": "Teacher", "address.street": "1 Main St",
             "address.city": "Austin", "address.state": "TX", "address.zip": "78701", "income.wages": "50000",
             "income.medicare_wages": "50000", "payments.w2_withholding": "6000", "digital_assets": "no",
             "none_apply": "1", "students.0.ssn": "000-00-0001", "students.0.credit": "aoc",
             "students.0.expenses": "4000", "students.0.institution.name": "State College",
             "students.0.institution.address": "1 College Way, Austin, TX 78701",
             "students.0.institution.ein": "74-0000001", "students.0.institution.received_1098t": "1",
             "students.0.line24_half_time_degree_program": "1"}
    assert get(individual_entry.build(typed), "29") == [1000]


def test_answers_that_rule_out_the_american_opportunity_credit_are_refused():
    q = school(student("aoc", "4000"))
    q["education"]["students"][0]["answers"]["line26_drug_felony"] = True
    with pytest.raises(DiagnosticError, match="lifetime learning"):
        f.compute(q)


def test_a_saved_file_with_this_entry_keeps_this_engine():
    assert f.wants({"education": school()["education"]})
