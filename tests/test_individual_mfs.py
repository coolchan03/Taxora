"""Married filing separately on the Form 1040 filing copy, tax years 2025 and 2026.

Sources: Form 1040 standard deduction column (15,750 for 2025, 16,100 for 2026); 26 USC 86(c) (lived apart
all year uses the single base), 1211(b) (1,500 capital loss), 221(e)(2) (no student loan deduction on a
separate return), 151 senior deduction and 32 earned income credit (joint return needed).
"""
from decimal import Decimal

import pytest

from taxora import individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_filing import pages, single


def separate(year=2025, wages="60000", **mfs):
    q = single()
    q.update(filing_status="mfs", income={"wages": wages, "medicare_wages": wages},
             mfs={"spouse_name": "Pat Sample", "spouse_ssn": "000-00-0002", "spouse_itemizes": False,
                  "lived_apart_all_year": True, **mfs})
    if year == 2026:
        q.update(tax_year=2026, citizen_or_work_authorized={"taxpayer": True})
    return q


def get(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_separate_uses_the_single_tax_and_deduction():
    assert get(separate(), "12e", "16") == [15750, get(single(), "16")[0]]
    assert get(separate(2026, "50000"), "12e", "16") == [16100, 3823]


def test_separate_age_65_adds_the_married_amount_and_no_senior_deduction():
    q = separate()
    q["taxpayer"]["born_before_1961"] = True
    q["confirm"]["age_65_or_blind"] = True
    assert get(q, "12e", "13b") == [17350, 0]


def test_separate_capital_loss_stops_at_1500():
    q = separate()
    q["income"].update(short_term_proceeds="0", short_term_cost="5000")
    assert get(q, "7a") == [-1500]


def test_separate_social_security_needs_living_apart():
    q = separate(wages="30000", lived_apart_all_year=False)
    q["income"]["social_security"] = "12000"
    with pytest.raises(DiagnosticError, match="lived apart"):
        f.compute(q)
    q["mfs"]["lived_apart_all_year"] = True
    assert get(q, "6b") == [6200]      # single base: 4,500 + 85% of the 2,000 over the 9,000 band


@pytest.mark.parametrize("change, word", [
    (lambda q: q["mfs"].update(spouse_itemizes=True), "itemize"),
    (lambda q: q.pop("mfs"), "mfs"),
    (lambda q: q["mfs"].pop("spouse_ssn"), "spouse_ssn"),
    (lambda q: q.update(adjustments={"student_loan_interest": "100"}), "student loan"),
    (lambda q: q.update(earned_income_credit={}), "earned income"),
    (lambda q: q["income"].update(wages="130000", medicare_wages="130000"), "125,000"),
    (lambda q: q.update(spouse={"first": "Pat", "last": "Sample", "ssn": "000-00-0002", "occupation": "x"}), "spouse"),
])
def test_separate_refusals(change, word):
    q = separate()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


@pytest.mark.parametrize("year", [2025, 2026])
def test_the_separate_copy_names_the_spouse(year):
    folder = f.template_dir(year)
    if not (folder / f"f1040--{year}.pdf").is_file():
        pytest.skip("official PDFs not downloaded")
    first = pages(f.build_pdf(separate(year), folder))[0]
    assert "Pat Sample" in first and "000000002" in first.replace("-", "").replace(" ", "")


def test_the_fill_in_form_writes_a_separate_return():
    from taxora import individual_entry

    typed = {"filing_status": "mfs", "taxpayer.first": "Sam", "taxpayer.last": "Sample", "taxpayer.ssn": "000-00-0001",
             "taxpayer.occupation": "Teacher", "mfs.spouse_name": "Pat Sample", "mfs.spouse_ssn": "000-00-0002",
             "mfs.lived_apart_all_year": "1", "address.street": "1 Main St", "address.city": "Austin",
             "address.state": "TX", "address.zip": "78701", "income.wages": "60000", "income.medicare_wages": "60000",
             "payments.w2_withholding": "6000", "digital_assets": "no", "none_apply": "1"}
    assert get(individual_entry.build(typed), "12e") == [15750]
