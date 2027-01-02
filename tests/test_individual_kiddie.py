"""Form 8615 on a 2025 Form 1040 filing copy. Hand check: wages 5,000 and interest 10,000 leave 9,550 taxable.

Line 5 is 7,300. The parents' tax goes from 22,828 on 150,000 to 24,434 on 157,300, so line 13 is 1,606; the tax on the other
2,250 is 226 and line 18 is 1,832, more than the 958 the child's own rates give.
"""
import copy
from decimal import Decimal

import pytest

from taxora import individual_adjustments, individual_filing as f
from taxora.diagnostics import DiagnosticError
from test_individual_claimed import student

PARENT = {"name": "Pat Sample", "ssn": "000-00-0009", "filing_status": "mfj", "taxable_income": "150000", "tax": "22828",
          "other_children_line_5": "0", "facts": {"parent_tax_from_table_or_computation_worksheet": True, "right_parent_chosen": True}}


FACTS = {name: True for name in individual_adjustments.FACTS}


def child(wages="5000", interest="10000", **parent):
    q = student(2025, wages, interest)
    q["interest_payers"], q["foreign_trust"] = [{"name": "Bank", "amount": interest}], False
    q["claimed_by_another"]["parent"] = {**copy.deepcopy(PARENT), **parent}
    return q


def test_the_tax_uses_the_parents_rate_and_reaches_form_1040():
    q = child()
    lines = f.compute(q)
    assert [Decimal(lines[n]) for n in ("15", "16", "24")] == [9550, 1832, 1832]
    sheet = f.figure(q)["8615"]
    want = {"1": 10000, "2": 2700, "3": 7300, "4": 9550, "5": 7300, "6": 150000, "8": 157300, "9": 24434, "10": 22828, "11": 1606,
            "13": 1606, "14": 2250, "15": 226, "16": 1832, "17": 958, "18": 1832}
    assert {n: Decimal(sheet[1, n]) for n in want} == want
    assert sheet[1, "cb2"] == "X" and sheet[1, "w3"] == "Pat Sample" and sheet[1, "w4"] == "000-00-0009"
    assert (1, "w6") not in sheet and (1, "12a") not in sheet and (1, "7") not in sheet


def test_other_children_share_the_added_tax():
    sheet = f.figure(child(other_children_line_5="2700"))["8615"]
    assert [Decimal(sheet[1, n]) for n in ("7", "8", "9", "11", "12a", "13", "18")] == [2700, 160000, 25028, 2200, 10000, 1606, 1832]
    assert sheet[1, "w6"] == "7300"           # the form prints the decimal point


def test_a_printed_share_is_the_one_used():
    sheet = f.figure(child(other_children_line_5="3000"))["8615"]
    share = Decimal("0." + sheet[1, "w6"])
    assert len(sheet[1, "w6"]) == 4 and Decimal(sheet[1, "13"]) == round(Decimal(sheet[1, "11"]) * share, 2)


def test_without_wages_line_1_is_adjusted_gross_income_and_the_early_withdrawal_penalty_comes_off():
    q = child("0", "10000")
    q["adjustments"] = {"early_withdrawal_penalty": "100", "facts": FACTS}
    assert Decimal(f.figure(q)["8615"][1, "1"]) == 9900
    q = child()
    q["adjustments"] = {"early_withdrawal_penalty": "100", "facts": FACTS}
    assert Decimal(f.figure(q)["8615"][1, "1"]) == 9900


@pytest.mark.parametrize("parent, words", [
    ({"tax": "20000"}, "22,828"), ({"filing_status": "married"}, "filing_status"), ({"ssn": "12"}, "parent"), ({"name": " "}, "name"),
    ({"taxable_income": "-1"}, "taxable_income"),
    ({"facts": {"parent_tax_from_table_or_computation_worksheet": False, "right_parent_chosen": True}}, "parent_tax_from_table")])
def test_wrong_parent_details_are_refused(parent, words):
    with pytest.raises(DiagnosticError, match=words):
        f.compute(child(**parent))


def test_what_form_8615_is_not_figured_with():
    q = child()
    q["income"].update(dividends="500", qualified_dividends="500")
    q["dividend_payers"] = [{"name": "Fund", "amount": "500"}]
    with pytest.raises(DiagnosticError, match="qualified dividends"):
        f.compute(q)
    q = child()
    q["claimed_by_another"]["form_8615_not_needed"] = True
    with pytest.raises(DiagnosticError, match="parent"):
        f.compute(q)
    with pytest.raises(DiagnosticError, match="2,700"):
        f.compute(child(interest="2700"))
    q = student(2026, "5000", "10000")
    q["interest_payers"] = [["Bank", "10000"]]
    q["claimed_by_another"]["parent"] = copy.deepcopy(PARENT)
    from taxora import individual_simple
    with pytest.raises(DiagnosticError, match="2026 Form 8615"):
        individual_simple.compute(q)


def test_the_copy_holds_form_8615():
    folder = f.default_template_dir()
    if folder is None:
        pytest.skip("official PDFs not downloaded")
    from io import BytesIO
    from pypdf import PdfReader
    q = child(other_children_line_5="2700")
    pdf = PdfReader(BytesIO(f.build_pdf(q, folder, approval=f.approve(q, reviewer="Alex Owner", date="2027-01-02", digest=f.digest(q)))))
    page = next(p.extract_text() for p in pdf.pages if "Children Who" in p.extract_text())
    assert "1832.00" in page.replace(",", "") and "Pat Sample" in page
