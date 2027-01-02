"""Form 4137 on 2025 and 2026 Form 1040 filing copies.

Hand check: 9,000 of tips with 6,000 reported leaves 3,000 of income. 100 came in a month under $20, so the tax is 7.65% of 2,900:
179.80 of social security and 42.05 of Medicare tax, 221.85.
"""
import copy
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.individual_unreported_tips import FACTS
from test_individual_2026 import wage
from test_individual_farm import ENGINE, FARM, YEARS, copied
from test_individual_filing import joint, single

TIPS = {"employers": [{"who": "taxpayer", "employer": "Corner Grill", "ein": "12-3456789", "received": "9000", "reported": "6000"}],
        "taxpayer": {"under_20_in_a_month": "100", "social_security_wages": "50000"}, "facts": dict.fromkeys(FACTS, True)}


def waiter(year, wages="50000", **tips):
    q = wage(wages, withheld="0") if year == 2026 else single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"w2_withholding": "6000"}
    q["unreported_tips"] = {**copy.deepcopy(TIPS), **tips}
    return q


def person(**change):
    return {**TIPS["taxpayer"], **change}


@YEARS
def test_the_tips_are_income_and_owe_the_tax(year):
    lines = ENGINE[year].compute(waiter(year))
    assert [Decimal(lines[n]) for n in ("1a", "1c", "1z", "11a", "23")] == [50000, 3000, 53000, 53000, Decimal("221.85")]


@YEARS
def test_wages_at_the_limit_leave_only_medicare_tax(year):
    most = "176100" if year == 2025 else "184500"
    q = waiter(year, wages="190000", taxpayer=person(social_security_wages=most))
    assert Decimal(ENGINE[year].compute(q)["23"]) == Decimal("42.05")


@YEARS
@pytest.mark.parametrize("change, words", [
    ({"taxpayer": person(under_20_in_a_month="3001")}, "under_20"), ({"taxpayer": person(social_security_wages="50001")}, "medicare_wages"),
    ({"spouse": person()}, "each person"), ({"facts": {**dict.fromkeys(FACTS, True), FACTS[0]: False}}, FACTS[0]), ({"employers": []}, "employers"),
    ({"employers": [{**TIPS["employers"][0], "ein": "1"}]}, "nine digits"), ({"employers": [{**TIPS["employers"][0], "reported": "9000"}]}, "more than tips reported"),
    ({"employers": [{**TIPS["employers"][0], "who": "spouse"}]}, "who must be")])
def test_what_is_refused(year, change, words):
    with pytest.raises(DiagnosticError, match=words):
        ENGINE[year].compute(waiter(year, **change))


@YEARS
def test_other_work_and_high_pay_are_refused(year):
    with pytest.raises(DiagnosticError, match="not figured together with: farm"):
        ENGINE[year].compute({**waiter(year), "farm": FARM})
    with pytest.raises(DiagnosticError, match="Form 8959"):
        ENGINE[year].compute(waiter(year, wages="198000"))


@YEARS
def test_the_copy_holds_form_4137_and_schedule_2(year):
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, waiter(year)))).pages]
    form = next(p for p in pages if "on Unreported Tip Income" in p and "Corner Grill" in p)
    for text in ("9000.00", "6000.00", "3000.00", "2900.00", "179.80", "42.05", "221.85"):
        assert text in form
    assert sum("221.85" in p for p in pages) >= 3                # with Schedule 2 and Form 1040 page 2
    assert "3000.00" in pages[0] and "53000.00" in pages[0]


def test_each_spouse_has_a_form():
    q = {**waiter(2025), **{k: joint()[k] for k in ("filing_status", "spouse")}}
    q["unreported_tips"]["employers"].append({"who": "spouse", "employer": "Diner", "ein": "98-7654321", "received": "500", "reported": "0"})
    q["unreported_tips"]["spouse"] = {"under_20_in_a_month": "0", "social_security_wages": "0"}
    sheets = individual_filing.figure(q)["4137"]
    assert [Decimal(s[1, "13"]) for s in sheets] == [Decimal("221.85"), Decimal("38.25")]


def test_both_entry_forms_take_unreported_tips():
    from taxora import individual_entry as e, individual_filing_form as form
    q = waiter(2025)
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []
    row = {f"unreported_tips.employers.0.{k}": v for k, v in TIPS["employers"][0].items() if k != "who"}
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", **row, "unreported_tips.facts_true": "1",
             **{f"unreported_tips.taxpayer.{k}": v for k, v in TIPS["taxpayer"].items()}}
    assert set(typed) <= {name for _title, fields in e.SECTIONS for name, *_ in fields}
    assert e.build(typed)["unreported_tips"] == TIPS
    assert "unreported_tips" not in e.build({"tax_year": "2026", "none_apply": "1"})
