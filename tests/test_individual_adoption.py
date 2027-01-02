"""Form 8839, the adoption credit, on a 2025 Form 1040 filing copy."""
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing as f, individual_filing_form as form, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.individual_adoption import FACTS
from test_individual_2026 import wage
from test_individual_farm import copied
from test_individual_filing import HIGH_FACTS, family, greener_home, joint

ROBIN = {"first": "Robin", "last": "Sample", "birth_year": "2020", "ssn": "000-00-0077", "disabled": False, "special_needs": False,
         "foreign": False, "final": "2025", "expenses": "12000"}


def adopter(q=None, *children, carryforward="0", **change):
    q = q or joint()
    q["adoption"] = {"children": list(children) or [{**ROBIN, **change}], "carryforward_from_2024": carryforward, "facts": dict.fromkeys(FACTS, True)}
    return q


def amounts(sheet, *names):
    return [Decimal(sheet[1, name]) for name in names]


def test_five_thousand_is_paid_back_and_the_rest_is_limited_by_the_tax():
    """12,000: 5,000 refundable and 7,000 that is not."""
    q = adopter()
    lines, sheets = f.compute(q), f.figure(q)
    tax = Decimal(lines["18"])
    assert tax > 7000 or tax == Decimal(lines["20"])
    sheet = sheets["8839"]
    assert amounts(sheet, "w14", "4", "5", "6", "11a", "11b", "11c", "12", "13", "14", "15", "16") == [
        17280, 17280, 12000, 12000, 12000, 5000, 5000, 12000, 5000, 7000, 0, 7000]
    assert Decimal(sheet[1, "17"]) == Decimal(sheet[1, "18"]) == min(tax, Decimal(7000)) == Decimal(lines["20"])
    assert Decimal(lines["30"]) == 5000 and Decimal(lines["32"]) == 5000
    assert amounts(sheets["1040s3"], "6c", "7", "8") == [min(tax, Decimal(7000))] * 3
    assert {box for _, box in sheet if box.startswith("cb")} == {"cb4", "cb13", "cb15"}
    assert (1, "8") not in sheet


def test_the_child_tax_credit_keeps_what_worksheet_b_leaves_it():
    """Joint, tax 7,746. Worksheet B line 14 is 1,000, so adoption can use 6,746 (as with Form 5695)."""
    lines = f.compute(adopter(family(), expenses="17280"))
    assert [Decimal(lines[n]) for n in ("19", "20", "30")] == [1000, 6746, 5000]


def test_high_income_shrinks_the_credit():
    """279,190 is 20,000 over, half of the 40,000 range."""
    q = adopter()
    q["income"] = {"wages": "279190", "medicare_wages": "279190"}
    q["high_income"] = {"medicare_tax_withheld": "4760.97", "state_tax_on_investment_income": "0", "facts": dict(HIGH_FACTS)}
    sheet = f.figure(q)["8839"]
    assert amounts(sheet, "7", "8", "10", "11a") == [279190, 20000, 6000, 6000]
    assert (sheet[1, "w26"], sheet[1, "w27"]) == ("0", "500")


def test_a_child_with_special_needs_counts_the_full_amount():
    sheet = f.figure(adopter(special_needs=True, expenses="0", used_before="1280"))["8839"]
    assert amounts(sheet, "w17", "4", "5", "6") == [1280, 16000, 16000, 16000]


def test_three_children_fill_three_columns():
    q = adopter(None, ROBIN, {**ROBIN, "first": "Lee", "ssn": "000-00-0078", "expenses": "3000", "final": "no"},
                {**ROBIN, "first": "Kai", "ssn": "000-00-0079", "expenses": "1000", "final": "before_2025", "foreign": True})
    sheet = f.figure(q)["8839"]
    assert amounts(sheet, "5", "w22", "w23", "11b", "w32", "w33", "11c", "12") == [12000, 3000, 1000, 5000, 3000, 1000, 9000, 16000]
    assert [sheet[1, k] for k in ("1", "w6", "w10")] == ["Robin", "Lee", "Kai"]


def test_a_carryforward_alone_can_be_used():
    q = adopter(None, {**ROBIN, "final": "before_2025", "expenses": "0", "used_before": "17280"}, carryforward="900")
    lines = f.compute(q)
    assert Decimal(lines["30"]) == 0 and Decimal(lines["20"]) == 900


@pytest.mark.parametrize("change, words", [
    ({"expenses": "0"}, "comes to nothing"), ({"final": "maybe"}, "final must be"), ({"foreign": True, "final": "no"}, "foreign"),
    ({"ssn": "1"}, "nine digits"), ({"birth_year": "20"}, "birth_year"), ({"expenses": "12.345"}, "expenses"),
    ({"special_needs": True}, "special needs"), ({"birth_year": "2001"}, "disabled"), ({"first": ""}, "first")])
def test_what_is_refused(change, words):
    with pytest.raises(DiagnosticError, match=words):
        f.compute(adopter(**change))


def test_solar_panels_and_2026_returns_are_refused():
    with pytest.raises(DiagnosticError, match="Form 5695"):
        f.compute(greener_home(adopter(), solar_electric="4000"))
    q = adopter()
    q["adoption"]["facts"][FACTS[0]] = False
    with pytest.raises(DiagnosticError, match=FACTS[0]):
        f.compute(q)
    with pytest.raises(DiagnosticError, match="unknown parts"):
        individual_simple.compute({**wage("40000"), "adoption": adopter()["adoption"]})


def test_the_copy_holds_form_8839():
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(2025, adopter()))).pages]
    page = next(p for p in pages if "Robin" in p)
    assert "000-00-0077" in page and "12000.00" in page


def test_the_form_keeps_it():
    q = adopter(None, ROBIN, {**ROBIN, "first": "Lee", "ssn": "000-00-0078", "used_before": "0"})
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []


def test_it_comes_after_the_home_improvement_credit():
    alone = Decimal(f.figure(greener_home(joint(), insulation="4000"))["5695"][4, "32"])
    lines = f.figure(greener_home(adopter(expenses="17280"), insulation="4000"))
    tax = Decimal(f.compute(joint())["18"])
    assert alone == 1200 and Decimal(lines["8839"][1, "17"]) == min(tax - alone, 12280)
