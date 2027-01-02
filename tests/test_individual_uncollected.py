"""Form 8919 on 2025 and 2026 Form 1040 filing copies. Hand check: 7.65% of 10,000 is 620 and 145, 765 in all."""
import copy
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing
from taxora.diagnostics import DiagnosticError
from taxora.individual_uncollected import FACTS
from test_individual_2026 import wage
from test_individual_farm import ENGINE, FARM, YEARS, copied
from test_individual_filing import joint, single

FIRM = {"who": "taxpayer", "firm": "Brightline Design", "ein": "12-3456789", "reason": "G", "form_1099": True, "wages": "10000"}
PAY = {"firms": [FIRM], "social_security_wages": {"taxpayer": "40000"}, "facts": dict.fromkeys(FACTS, True)}


def misclassified(year, wages="40000", **change):
    q = wage(wages, withheld="0") if year == 2026 else single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"w2_withholding": "6000"}
    q["uncollected_tax_wages"] = {**copy.deepcopy(PAY), **change}
    return q


@YEARS
def test_the_pay_is_wages_and_owes_the_tax(year):
    lines = ENGINE[year].compute(misclassified(year))
    assert [Decimal(lines[n]) for n in ("1a", "1g", "1z", "11a", "23")] == [40000, 10000, 50000, 50000, 765]


@YEARS
def test_a_filer_with_no_w2_can_have_it(year):
    q = misclassified(year, wages="0", firms=[{**FIRM, "wages": "40000"}], social_security_wages={"taxpayer": "0"})
    assert Decimal(ENGINE[year].compute(q)["23"]) == 3060


@YEARS
@pytest.mark.parametrize("change, words", [
    ({"firms": []}, "firms"), ({"firms": [{**FIRM, "reason": "B"}]}, "reason must be"), ({"firms": [{**FIRM, "reason": "A"}]}, "letter_date"),
    ({"firms": [{**FIRM, "letter_date": "2025-05-01"}]}, "letter_date"), ({"firms": [{**FIRM, "reason": "A", "letter_date": "May"}]}, "YYYY-MM-DD"),
    ({"firms": [{**FIRM, "reason": "H", "form_1099": False}]}, "reason H"), ({"firms": [{**FIRM, "ein": "5"}]}, "nine digits"),
    ({"firms": [{**FIRM, "wages": "0"}]}, "more than zero"), ({"firms": [{**FIRM, "who": "spouse"}]}, "who must be"),
    ({"social_security_wages": {"taxpayer": "40001"}}, "medicare_wages"), ({"social_security_wages": {}}, "each person"),
    ({"facts": {**dict.fromkeys(FACTS, True), FACTS[0]: False}}, FACTS[0])])
def test_what_is_refused(year, change, words):
    with pytest.raises(DiagnosticError, match=words):
        ENGINE[year].compute(misclassified(year, **change))


@YEARS
def test_other_work_and_high_pay_are_refused(year):
    with pytest.raises(DiagnosticError, match="not figured together with: farm"):
        ENGINE[year].compute({**misclassified(year), "farm": FARM})
    with pytest.raises(DiagnosticError, match="Form 8959"):
        ENGINE[year].compute(misclassified(year, wages="195000"))


@YEARS
def test_the_copy_holds_form_8919_and_schedule_2(year):
    from pypdf import PdfReader
    q = misclassified(year, firms=[FIRM, {**FIRM, "firm": "Oak Studio", "reason": "A", "letter_date": "2025-05-01", "form_1099": False, "wages": "500"}])
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, q))).pages]
    form = next(p for p in pages if "Brightline Design" in p)
    for text in ("12-3456789", "05/01/2025", "10500.00", "651.00", "152.25", "803.25"):
        assert text in form
    assert sum("803.25" in p for p in pages) >= 3                # with Schedule 2 and Form 1040 page 2


def test_each_spouse_has_a_form():
    q = {**misclassified(2025), **{k: joint()[k] for k in ("filing_status", "spouse")}}
    q["uncollected_tax_wages"].update(firms=[FIRM, {**FIRM, "who": "spouse", "wages": "1000"}], social_security_wages={"taxpayer": "40000", "spouse": "0"})
    assert [s[1, "13"] for s in individual_filing.figure(q)["8919"]] == ["765.00", "76.50"]


def test_both_entry_forms_take_it():
    from taxora import individual_entry as e, individual_filing_form as form
    q = misclassified(2025, firms=[FIRM, {**FIRM, "reason": "A", "letter_date": "2025-05-01"}])
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []
    name = "uncollected_tax_wages."
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", name + "facts_true": "1", name + "social_security_wages.taxpayer": "40000",
             name + "firms.0.form_1099": "1", **{f"{name}firms.0.{k}": v for k, v in FIRM.items() if k not in ("who", "form_1099")}}
    assert set(typed) <= {field for _title, fields in e.SECTIONS for field, *_ in fields}
    assert e.build(typed)["uncollected_tax_wages"] == PAY
    assert "uncollected_tax_wages" not in e.build({"tax_year": "2026", "none_apply": "1"})


@YEARS
def test_a_firm_name_wider_than_its_box_is_refused(year):
    """The 2026 page cut the last letter of this name."""
    with pytest.raises(DiagnosticError, match="firm 1"):
        ENGINE[year].compute(misclassified(year, firms=[{**FIRM, "firm": "Oak Studio Landscape and Design Partners"}]))
