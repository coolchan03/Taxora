"""Form 8814, a child's interest and dividends on a parent's 2025 Form 1040 filing copy."""
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing as f, individual_filing_form as form
from taxora.diagnostics import DiagnosticError
from taxora.individual_child_election import FACTS
from test_individual_farm import copied
from test_individual_filing import family, joint

KIM = {"name": "Kim Q Sample", "ssn": "000-00-0071", "interest": "3000", "ordinary_dividends": "500", "qualified_dividends": "0", "capital_gain_distributions": "0"}


def elected(*children, q=None, **change):
    q = q or joint()
    q["child_income"] = {"children": list(children) or [{**KIM, **change}], "facts": dict.fromkeys(FACTS, True)}
    return q


def extra(q):
    """What the election adds to line 8 and line 16, next to the same joint return without it."""
    with_it, without = f.compute(q), f.compute(joint())
    return [Decimal(with_it[n]) - Decimal(without.get(n, "0")) for n in ("8", "16")]


def test_income_over_2700_is_the_parents_and_the_rest_owes_135():
    """3,500 less 2,700 is 800, which at 12% is 96; and 135."""
    q = elected()
    assert extra(q) == [800, 231]
    sheets = f.figure(q)
    sheet = sheets["8814"]
    assert [Decimal(sheet[1, n]) for n in ("1a", "2a", "4", "6", "11", "12", "14", "15")] == [3000, 500, 3500, 800, 0, 800, 2150, 135]
    assert {box for _, box in sheet if box.startswith("cb")} == {"cb2"}
    assert (sheets["1040s1"][1, "w7"], Decimal(sheets["1040s1"][1, "8z"]), Decimal(sheets["1040s1"][1, "9"])) == ("Form 8814", 800, 800)
    assert sheets["1040"][2, "cb9"] == "X"


def test_under_2700_only_the_tax_moves():
    """2,000 less 1,350 is 650, and 10% is 65. Qualified dividends are fine, since none of them reach the parents' return."""
    q = elected(interest="0", ordinary_dividends="2000", qualified_dividends="1500")
    assert extra(q) == [0, 65]
    sheets = f.figure(q)
    assert (1, "6") not in sheets["8814"] and (1, "cb3") in sheets["8814"] and "1040s1" not in sheets


def test_two_children_each_have_a_form():
    q = elected(KIM, {**KIM, "name": "Lou Sample", "ssn": "000-00-0072", "interest": "5000", "ordinary_dividends": "0"})
    sheets = f.figure(q)
    assert len(sheets["8814"]) == 2 and all(sheet[1, "cb1"] == "X" for sheet in sheets["8814"])
    assert Decimal(sheets["1040s1"][1, "8z"]) == 800 + 2300 and extra(q) == [3100, 372 + 270]


def test_it_goes_with_the_child_tax_credit_and_unemployment():
    q = elected(q=family())
    q["other_income"] = {"unemployment": "1000", "facts": dict.fromkeys(("taxable_state_refund_figured_with_the_worksheet", "no_unemployment_repaid", "jury_pay_kept"), True)}
    lines = f.compute(q)
    assert Decimal(lines["8"]) == 1800 and Decimal(lines["19"]) == 2700


@pytest.mark.parametrize("change, words", [
    ({"qualified_dividends": "100"}, "qualified dividends"), ({"capital_gain_distributions": "50"}, "capital gain"), ({"interest": "13000"}, "13,500"),
    ({"interest": "800"}, "1,350"), ({"ssn": "5"}, "ssn"), ({"ssn": "000-00-0001"}, "same ssn"), ({"name": ""}, "name"), ({"interest": "-4"}, "interest"),
    ({"qualified_dividends": "501"}, "ordinary")])
def test_what_is_refused(change, words):
    with pytest.raises(DiagnosticError, match=words):
        f.compute(elected(**change))


def test_a_false_fact_and_other_entries_are_refused():
    q = elected()
    q["child_income"]["facts"][FACTS[1]] = False
    with pytest.raises(DiagnosticError, match=FACTS[1]):
        f.compute(q)
    with pytest.raises(DiagnosticError, match="not figured together with: marketplace"):
        f.compute({**elected(), "marketplace": {}})


def test_the_copy_holds_form_8814():
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(2025, elected()))).pages]
    assert "000-00-0071" in next(p for p in pages if "Kim Q Sample" in p) and any("Form 8814" in p and "800.00" in p for p in pages)


def test_the_form_keeps_it():
    q = elected(KIM, {**KIM, "name": "Lou Sample", "ssn": "000-00-0072"})
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []
