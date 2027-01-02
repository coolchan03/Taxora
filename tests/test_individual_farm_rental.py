"""Farm land rented for a share of the crops (Form 4835) on 2025 and 2026 Form 1040 filing copies.

Hand check: 20,000 of crops and 3,000 of program payments less 5,000 of costs is 18,000. With 60,000 of wages, adjusted gross income is
78,000. There is no self-employment tax and no business deduction.
"""
import copy
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing, individual_filing_form as form, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.farm_rental_4835 import farm_rental_4835
from taxora.individual_farm_rental import ENTRY, FACTS
from test_individual_2026 import wage
from test_individual_farm import ENGINE, YEARS, copied, farmer
from test_individual_filing import single

LAND = {"actively_participated": True, "income": {"1": "20000", "3a": "4000", "3b": "3000"}, "expenses": {"15": "2500", "27": "2000"},
        "other_expenses": [{"name": "Soil tests", "amount": "500"}], "facts": dict.fromkeys(FACTS, True)}


def landlord(year, **change):
    q = wage("60000", withheld="9000") if year == 2026 else single()
    q["income"] = {"wages": "60000", "medicare_wages": "60000"}
    q[ENTRY] = {**copy.deepcopy(LAND), **change}
    return q


@pytest.mark.parametrize("year, line", [(2025, "4a"), (2026, "4a"), (2026, "19c")])
def test_form_4835_counts_every_printed_line(year, line):
    """Line 4a is in the right column of Part I, and 2026 splits the vehicle loan interest from other interest."""
    income, expenses = ({"1": "100", "4a": "50"}, {}) if line == "4a" else ({"1": "100"}, {"19c": "50"})
    assert farm_rental_4835(income=income, expenses=expenses, tax_year=year)["line32"] == ("150.00" if line == "4a" else "50.00")


def test_2025_has_no_line_19c():
    with pytest.raises(DiagnosticError, match="19c"):
        farm_rental_4835(income={"1": "100"}, expenses={"19c": "50"})


def test_the_2026_estimate_screen_takes_the_new_lines():
    from taxora import screens_2026
    assert "4a" in screens_2026._4835_INCOME and "19c" in screens_2026._4835_EXPENSES


@YEARS
def test_the_profit_is_income_without_self_employment_tax(year):
    lines = ENGINE[year].compute(landlord(year))
    assert [Decimal(lines[n]) for n in ("8", "11a")] == [18000, 78000]
    assert not Decimal(lines.get("23") or 0) and not Decimal(lines.get("13a") or 0)
    assert lines["16"] == ENGINE[year].compute(plain(year))["16"]


def plain(year):
    q = landlord(year)
    del q[ENTRY]
    q["income"] = {"wages": "78000", "medicare_wages": "78000"}
    return q


@YEARS
@pytest.mark.parametrize("change, words", [
    ({"expenses": {"15": "30000"}}, "profit"), ({"expenses": {"12": "500"}}, "takes only"), ({"expenses": {"8": "500"}}, "takes only"),
    ({"expenses": {"10": "500"}}, "takes only"), ({"income": {"2a": "500"}}, "takes only"), ({"income": {"1": "9000", "3a": "1", "3b": "2"}}, "3b"),
    ({"income": {"1": "9000", "5a": "100", "5b": "900"}}, "5b"), ({"actively_participated": "yes"}, "actively_participated"),
    ({"ein": "12"}, "ein"), ({"other_expenses": [{"name": "", "amount": "5"}]}, "other_expenses"),
    ({"other_expenses": [{"name": "W" * 40, "amount": "5"}]}, "too"),
    ({"facts": {**dict.fromkeys(FACTS, True), FACTS[0]: False}}, FACTS[0])])
def test_what_is_refused(year, change, words):
    with pytest.raises(DiagnosticError, match=words):
        ENGINE[year].compute(landlord(year, **change))


@YEARS
@pytest.mark.parametrize("other", ["rentals", "k1_income"])
def test_beside_other_passive_income_is_refused(year, other):
    with pytest.raises(DiagnosticError, match="not figured together with"):
        ENGINE[year].compute({**landlord(year), other: {}})


@YEARS
def test_it_sits_beside_the_owners_own_farm(year):
    """44,500 of farm profit and 18,000 of crop share: only the farm owes self-employment tax."""
    q = {**farmer(year), ENTRY: copy.deepcopy(LAND)}
    lines = ENGINE[year].compute(q)
    assert Decimal(lines["8"]) == 62500 and Decimal(lines["23"]) == Decimal("6287.65")


def test_it_counts_as_net_investment_income_in_2025():
    from test_individual_farm import HIGH_FACTS
    q = landlord(2025)
    q["income"] = {"wages": "195000", "medicare_wages": "195000"}
    q["high_income"] = {"medicare_tax_withheld": "2827.50", "state_tax_on_investment_income": "0", "facts": dict.fromkeys(HIGH_FACTS, True)}
    found = individual_filing.figure(q)["8960"]
    assert Decimal(found[1, "4a"]) == 18000 and Decimal(found[1, "17"]) == Decimal("494.00")      # 3.8% of the 13,000 over 200,000


@YEARS
def test_the_copy_holds_form_4835_and_schedule_e(year):
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, landlord(year, ein="12-3456789")))).pages]
    sheet = next(p for p in pages if "Farm Rental Income and Expenses" in p and "Soil tests" in p)
    for text in ("20000.00", "4000.00", "3000.00", "23000.00", "5000.00", "18000.00"):
        assert text in sheet
    assert any("Supplemental Income" in p or "Part V" in p for p in pages if "23000.00" in p and p is not sheet)
    assert sum("18000.00" in p for p in pages) >= 3                         # Form 4835, Schedule E and Schedule 1
    assert not any("General Instructions" in p for p in pages)


def test_the_2025_form_keeps_it():
    q = landlord(2025, ein="12-3456789")
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []


def test_the_2026_entry_form_takes_it():
    from taxora import individual_entry as e
    name = ENTRY + "."
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", name + "facts_true": "1", name + "actively_participated": "1",
             name + "other_expenses.0.name": "Soil tests", name + "other_expenses.0.amount": "500",
             **{f"{name}{part}.{k}": v for part in ("income", "expenses") for k, v in LAND[part].items()}}
    assert set(typed) <= {field for _title, fields in e.SECTIONS for field, *_ in fields}
    assert e.build(typed)[ENTRY] == LAND
    assert ENTRY not in e.build({"tax_year": "2026", "none_apply": "1"})
