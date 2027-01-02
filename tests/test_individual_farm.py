"""A farm (Schedule F) on 2025 and 2026 Form 1040 filing copies.

Hand check: 60,000 of crops and 5,000 of program payments less 20,500 of costs is 44,500. Self-employment tax is 15.3% of 92.35% of it,
6,287.65, so 3,143.83 is deducted and adjusted gross income is 41,356.17.
"""
import copy
from decimal import Decimal
from io import BytesIO

import pytest

from taxora import individual_filing, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.individual_farm import FACTS
from taxora.individual_high_income import FACTS as HIGH_FACTS
from test_individual_2026 import wage
from test_individual_filing import approve, single

ENGINE = {2025: individual_filing, 2026: individual_simple}
YEARS = pytest.mark.parametrize("year", [2025, 2026])
FARM = {"owner": "taxpayer", "activity": "Corn and soybeans", "code": "111100", "made_1099_payments": False,
        "income": {"2": "60000", "4a": "5000", "4b": "5000"}, "expenses": {"16": "12000", "17": "8000"},
        "other_expenses": [{"name": "Soil tests", "amount": "500"}], "social_security_wages": "0", "facts": dict.fromkeys(FACTS, True)}


def farmer(year, wages="0", **farm):
    q = wage(wages, withheld="0") if year == 2026 else single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"estimated_payments": "9000"}
    q["farm"] = {**copy.deepcopy(FARM), **farm}
    return q


def copied(year, q):
    engine = ENGINE[year]
    folder = engine.default_template_dir() if year == 2025 else engine.template_dir(2026)
    if folder is None:
        pytest.skip("official PDFs not downloaded")
    grant = approve(q) if year == 2026 else engine.approve(q, reviewer="Alex Owner", date="2027-01-02", digest=engine.digest(q))
    return engine.build_pdf(q, folder, approval=grant)


@YEARS
def test_the_profit_reaches_form_1040(year):
    lines = ENGINE[year].compute(farmer(year))
    assert [Decimal(lines[n]) for n in ("8", "10", "11a", "23")] == [Decimal(n) for n in ("44500", "3143.83", "41356.17", "6287.65")]
    taxable = Decimal("41356.17") - (15750 if year == 2025 else 16100)
    assert Decimal(lines["13a"]) == round(taxable * Decimal("0.2"), 2)


@YEARS
def test_wages_use_up_the_social_security_limit(year):
    limit = 176100 if year == 2025 else 184500
    q = farmer(year, wages="150000", social_security_wages="150000")
    earnings = Decimal("44500") * Decimal("0.9235")
    want = round(min(earnings, Decimal(limit - 150000)) * Decimal("0.124"), 2) + round(earnings * Decimal("0.029"), 2)
    assert Decimal(ENGINE[year].compute(q)["23"]) == want


@YEARS
@pytest.mark.parametrize("change, words", [
    ({"income": {"2": "100"}}, "loss_all_at_risk"), ({"loss_all_at_risk": True}, "loss_all_at_risk"), ({"income": {"2": "100"}, "expenses": {"16": "300000"}, "loss_all_at_risk": True}, "200,000"), ({"income": {"2": "100"}, "loss_all_at_risk": False}, "loss_all_at_risk"), ({"expenses": {"14": "500"}}, "takes only"), ({"expenses": {"10": "500"}}, "takes only"),
    ({"income": {"3a": "500"}}, "takes only"), ({"income": {"2": "60000", "4a": "1", "4b": "2"}}, "4b"), ({"code": "11"}, "six digits"),
    ({"activity": " "}, "activity"), ({"made_1099_payments": True}, "will_file_1099s"), ({"owner": "spouse"}, "owner"),
    ({"social_security_wages": "5"}, "medicare_wages"), ({"facts": {**dict.fromkeys(FACTS, True), FACTS[0]: False}}, FACTS[0])])
def test_what_a_farm_is_refused_for(year, change, words):
    with pytest.raises(DiagnosticError, match=words):
        ENGINE[year].compute(farmer(year, **change))


@YEARS
def test_both_kinds_of_rent_count_and_print(year):
    q = farmer(year, expenses={"16": "12000", "17": "7000", "24a": "400", "24b": "600"})
    assert Decimal(ENGINE[year].compute(q)["8"]) == 44500
    from taxora import individual_farm
    sheet = individual_farm.schedule_f(q, individual_farm.figure(q, {"medicare_wages": Decimal(0)}, year), year)
    assert (sheet[1, "24a"], sheet[1, "24b"], sheet[1, "33"]) == ("400.00", "600.00", "20500.00")


@YEARS
def test_a_farm_beside_a_business_is_refused(year):
    with pytest.raises(DiagnosticError, match="not figured together with"):
        ENGINE[year].compute({**farmer(year), "business": {}})


@YEARS
def test_the_copy_holds_schedules_f_se_and_form_8995(year):
    from pypdf import PdfReader
    pages = [p.extract_text() for p in PdfReader(BytesIO(copied(year, farmer(year)))).pages]
    farm = next(p for p in pages if "Profit or Loss From Farming" in p)
    for text in ("Corn and soybeans", "1 1 1 1 0 0", "Soil tests", "65000.00", "20500.00", "44500.00"):
        assert text in farm
    assert any("44500.00" in p and "41095.75" in p for p in pages)          # Schedule SE
    assert any("41356.17" in p and "Corn and soybeans" in p and "Qualified Business Income" in p for p in pages)
    assert sum("44500.00" in p for p in pages) >= 3                         # and Schedule 1


@YEARS
def test_a_claimed_filer_counts_farm_profit_as_earned(year):
    q = farmer(year, income={"2": "25500"})
    q["confirm"]["claimed_as_dependent"], q["claimed_by_another"] = True, {"form_8615_not_needed": False}
    half = Decimal(ENGINE[year].compute(q)["10"])
    assert Decimal(ENGINE[year].compute(q)["12e"]) == 5000 - half + 450


HIGH = {"medicare_tax_withheld": "2827.50", "facts": {HIGH_FACTS[0]: True}}


def test_wages_and_profit_together_call_for_form_8959_in_2026():
    """195,000 of wages and 92.35% of a 10,000 profit is 4,235 over 200,000: 0.9% is 38.12, though neither alone is over."""
    q = farmer(2026, wages="195000", social_security_wages="184500", income={"2": "30500"})
    q["adjustments"] = {"early_withdrawal_penalty": "5000"}
    q["income"]["interest"] = "100"
    with pytest.raises(DiagnosticError, match="Form 8959"):
        individual_simple.compute(q)
    q["high_income"] = HIGH
    assert Decimal(individual_simple.compute(q)["23"]) == Decimal("267.82") + Decimal("38.12")


def test_a_2025_farm_over_the_medicare_limit_prints_form_8959():
    q = farmer(2025, wages="190000", social_security_wages="176100")
    q["high_income"] = {**HIGH, "medicare_tax_withheld": "2755.00", "state_tax_on_investment_income": "0", "facts": dict.fromkeys(HIGH_FACTS, True)}
    with pytest.raises(DiagnosticError, match="8995-A"):
        individual_filing.compute(q)
    q["income"] = {"wages": "190000", "medicare_wages": "190000"}
    q["farm"]["income"] = {"2": "35000"}            # profit 14,500
    found = individual_filing.figure(q)
    assert Decimal(found["8959"][1, "18"]) == round((190000 + Decimal("14500") * Decimal("0.9235") - 200000) * Decimal("0.009"), 2)


def test_both_entry_forms_take_a_farm():
    from taxora import individual_entry as e, individual_filing_form as form
    for q in (farmer(2025), farmer(2025, made_1099_payments=True, will_file_1099s=False, other_expenses=[])):
        values = form.from_return(q)
        assert form.to_return(values) == q and form.unanswered(values) == []
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", "farm.activity": "Corn and soybeans", "farm.code": "111100",
             "farm.income.2": "60000", "farm.income.4a": "5000", "farm.income.4b": "5000", "farm.expenses.16": "12000", "farm.expenses.17": "8000",
             "farm.other_expenses.0.name": "Soil tests", "farm.other_expenses.0.amount": "500", "farm.social_security_wages": "0",
             "farm.facts_true": "1", "farm.no_1099_payments": "1"}
    assert set(typed) <= {name for _title, fields in e.SECTIONS for name, *_ in fields}
    assert e.build(typed)["farm"] == FARM
    del typed["farm.no_1099_payments"]
    assert e.build({**typed, "farm.will_file_1099s": "1"})["farm"] == {**FARM, "made_1099_payments": True, "will_file_1099s": True}
    assert "farm" not in e.build({"tax_year": "2026", "none_apply": "1"})


def losing(year, wages="60000", **farm):
    """10,000 of crops less 20,500 of costs is a loss of 10,500."""
    return farmer(year, wages=wages, **{"income": {"2": "10000"}, "loss_all_at_risk": True, **farm})


@YEARS
def test_a_loss_comes_off_other_income(year):
    lines = ENGINE[year].compute(losing(year))
    assert [Decimal(lines[n]) for n in ("8", "11a")] == [-10500, 49500]
    assert not Decimal(lines.get("10") or 0) and not Decimal(lines.get("23") or 0) and not Decimal(lines.get("13a") or 0)


@YEARS
def test_a_loss_over_the_other_income_is_refused(year):
    with pytest.raises(DiagnosticError, match="net operating loss"):
        ENGINE[year].compute(losing(year, wages="5000"))


@YEARS
def test_a_farm_that_breaks_even_changes_nothing(year):
    q = losing(year, income={"2": "20500"})
    del q["farm"]["loss_all_at_risk"]
    lines = ENGINE[year].compute(q)
    assert Decimal(lines["11a"]) == 60000 and not Decimal(lines.get("23") or 0)


@YEARS
def test_the_copy_shows_the_loss_and_carries_it_to_next_year(year):
    from pypdf import PdfReader
    done = PdfReader(BytesIO(copied(year, losing(year))))
    pages = [p.extract_text() for p in done.pages]
    sheet = next(p for p in pages if "Profit or Loss From Farming" in p)
    assert "-10500.00" in sheet or "(10500.00" in sheet
    assert not any("Self-Employment Tax" in p and "Maximum amount of combined wages" in p for p in pages)
    deduction = next(p for p in pages if "Qualified Business Income" in p and "Corn and soybeans" in p)
    assert deduction.count("10500.00") >= 3              # line 1, line 2 and the loss carried to next year


@YEARS
def test_the_loss_box_is_checked(year):
    from taxora import individual_farm
    q = losing(year)
    sheet = individual_farm.schedule_f(q, individual_farm.figure(q, {"medicare_wages": Decimal(60000)}, year), year)
    assert sheet[1, "36a" if year == 2026 else "cb10"] == "X" and sheet[1, "34"] == "-10500.00"


def test_both_forms_take_the_loss_answer():
    from taxora import individual_entry as e, individual_filing_form as form
    q = losing(2025)
    values = form.from_return(q)
    assert form.to_return(values) == q and form.unanswered(values) == []
    typed = {"tax_year": "2026", "none_apply": "1", "farm.activity": "Corn", "farm.loss_all_at_risk": "1"}
    assert set(typed) <= {field for _title, fields in e.SECTIONS for field, *_ in fields}
    assert e.build(typed)["farm"]["loss_all_at_risk"] is True
    del typed["farm.loss_all_at_risk"]
    assert "loss_all_at_risk" not in e.build(typed)["farm"]
