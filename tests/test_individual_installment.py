"""Form 6252, installment sales of investments, on a 2025 Form 1040 filing copy."""
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing as f, individual_filing_form as form
from taxora.diagnostics import DiagnosticError
from taxora.individual_installment import FACTS
from test_individual_farm import copied
from test_individual_filing import investor, single

LAND = {"description": "Vacant land, Hill County", "personal_use": False, "acquired": "03/01/2015", "sold": "06/15/2024", "selling_price": "100000",
        "debts_assumed": "0", "basis": "18000", "selling_expenses": "2000", "payments_this_year": "10000", "payments_earlier": "25000"}


def seller(*sales, q=None, **change):
    q = q or single()
    q["installment_sales"] = {"sales": list(sales) or [{**LAND, **change}], "facts": dict.fromkeys(FACTS, True)}
    return q


def test_the_years_share_of_the_gain_is_taxed_at_capital_gain_rates():
    """80% of 10,000 is 8,000. 68,000 - 15,750 = 52,250. 44,250 of wages: 5,075. 4,100 is at 0%, and 3,900 at 15% is 585."""
    lines, sheets = f.compute(seller()), f.figure(seller())
    assert [Decimal(lines[n]) for n in ("7a", "11a", "16")] == [8000, 68000, 5660]
    sheet = sheets["6252"]
    assert sheet[1, "19"] == "0.8000" and sheet[1, "w3"] == "4 Vacant land, Hill County"
    assert [Decimal(sheet[1, n]) for n in ("5", "7", "13", "14", "16", "18", "20", "21", "22", "23", "24", "26")] == [
        100000, 100000, 20000, 80000, 80000, 100000, 0, 10000, 10000, 25000, 8000, 8000]
    assert {box for _, box in sheet if box.startswith("cb")} == {"cb2", "cb3"}
    assert Decimal(sheets["1040sd"][1, "11"]) == Decimal(sheets["1040sd"][1, "15"]) == 8000 and "8949" not in sheets


def test_a_short_term_sale_goes_on_line_4():
    q = seller(acquired="01/10/2025", sold="06/15/2025", payments_earlier="0", personal_use=True)
    sheets = f.figure(q)
    assert Decimal(sheets["1040sd"][1, "4"]) == 8000 and sheets["6252"][1, "w3"].startswith("2 ")


def test_exactly_one_year_is_short_term():
    assert (1, "4") in f.figure(seller(acquired="06/15/2023", sold="06/15/2024"))["1040sd"]
    assert (1, "11") in f.figure(seller(acquired="06/14/2023", sold="06/15/2024"))["1040sd"]
    assert (1, "11") in f.figure(seller(acquired="INHERITED"))["1040sd"]


def test_it_adds_to_stock_sales_and_each_sale_has_a_form():
    q = seller(LAND, {**LAND, "description": "Lake lot", "payments_this_year": "5000"}, q=investor())
    assert Decimal(f.compute(q)["7a"]) == 4500 + 8000 + 4000 and len(f.figure(q)["6252"]) == 2


def test_a_year_without_a_payment_still_has_the_form():
    q = seller(payments_this_year="0")
    assert Decimal(f.compute(q)["7a"]) == 0 and "6252" in f.figure(q)


@pytest.mark.parametrize("change, words", [
    ({"basis": "99000"}, "no gain"), ({"debts_assumed": "30000"}, "more than the basis"), ({"payments_this_year": "80000"}, "more than the contract"),
    ({"sold": "06/15/2026"}, "sold"), ({"sold": "06/15/2025"}, "payments_earlier"), ({"sold": "06/15/2025", "payments_earlier": "0", "payments_this_year": "100000"}, "not an installment"),
    ({"acquired": "soon"}, "acquired"), ({"acquired": "07/01/2024"}, "before"), ({"sold": "06/15/2001", "acquired": "06/15/1999"}, "2004"),
    ({"selling_price": "6000000"}, "5,000,000"), ({"description": ""}, "description")])
def test_what_is_refused(change, words):
    with pytest.raises(DiagnosticError, match=words):
        f.compute(seller(**change))


def test_the_copy_holds_form_6252():
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(2025, seller()))).pages]
    assert any("Vacant land" in p and "0.8000" in p for p in pages)
    assert not any("Pledge Rule" in p for p in pages)            # the form's own instructions are not mailed


def test_the_form_keeps_it():
    q = seller(LAND, {**LAND, "description": "Lake lot"})
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []
