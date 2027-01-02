"""Filling in a simple 1040 on screen builds the same return file the printer takes."""
import json
import sys
from pathlib import Path

import pytest

from taxora import individual_entry as e, individual_simple as f
from taxora.diagnostics import DiagnosticError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web" / "api"))

SINGLE = {"filing_status": "single", "taxpayer.first": "Sam", "taxpayer.last": "Sample", "taxpayer.ssn": "000-00-0001",
          "taxpayer.occupation": "Teacher", "address.street": "1 Main St", "address.city": "Austin",
          "address.state": "TX", "address.zip": "78701", "digital_assets": "no", "none_apply": "1",
          "income.wages": "60000", "income.medicare_wages": "60000", "payments.w2_withholding": "6000"}


def test_a_filled_form_computes_like_the_file():
    q = e.build(SINGLE)
    assert "spouse" not in q and "dependents" not in q
    assert f.compute(q)["16"] == "5075.00" or float(f.compute(q)["16"]) == 5075


def test_dependents_payers_and_age_are_carried():
    q = e.build(dict(SINGLE, **{
        "filing_status": "hoh", "paid_over_half_cost_of_home": "1", "taxpayer.blind": "1",
        "income.wages": "70000", "income.medicare_wages": "70000", "income.interest": "2000",
        "interest_payers.0.name": "Bank A", "interest_payers.0.amount": "2000",
        "dependents.0.first": "Kid", "dependents.0.last": "Sample", "dependents.0.ssn": "000-00-0101",
        "dependents.0.relationship": "Daughter", "dependents.0.birth_date": "2016-05-01",
        "dependents.0.lived_with_you_over_half_year": "1", "dependents.0.lived_in_us": "1",
        "dependents.0.us_citizen_or_resident": "1", "dependents.0.meets_dependent_tests": "1"}))
    assert q["confirm"]["has_dependents"] and q["confirm"]["age_65_or_blind"]
    assert q["interest_payers"] == [["Bank A", "2000"]] and q["dependents"][0]["disabled"] is False
    assert float(f.compute(q)["19"]) == 2200


def test_without_the_attestation_the_printer_refuses():
    with pytest.raises(DiagnosticError, match="answered"):
        f.compute(e.build(dict(SINGLE, none_apply="")))


def test_every_field_is_one_the_builder_knows_and_the_page_can_reach_it():
    import web_filing  # noqa: F401
    from taxora_web import METHODS
    names = [name for _title, fields in e.SECTIONS for name, _label, _kind in fields]
    assert len(names) == len(set(names))
    assert {"individual_entry_fields", "individual_entry_build"} <= set(METHODS)
    assert json.loads(METHODS["individual_entry_build"](SINGLE))["taxpayer"]["first"] == "Sam"


def test_the_earned_income_credit_can_be_claimed_on_the_form():
    q = e.build(dict(SINGLE, **{"income.wages": "15000", "income.medicare_wages": "15000", "claim_eic": "1",
                                "earned_income_credit.taxpayer_birth_date": "1995-03-04",
                                "no_prior_disallowance": "1", "payments.w2_withholding": "500"}))
    assert float(f.compute(q)["27a"]) == 312


def test_itemized_deductions_can_be_entered_on_the_form():
    q = e.build(dict(SINGLE, **{"income.wages": "100000", "income.medicare_wages": "100000",
                                "itemize": "1", "itemized.state_income_taxes": "6000",
                                "itemized.real_estate_taxes": "5000", "itemized.mortgage_interest": "12000",
                                "itemized.mortgage_average_balance": "300000", "itemized.cash_gifts": "2000"}))
    assert float(f.compute(q)["12e"]) == 25000


def test_a_business_can_be_entered_on_the_form():
    q = e.build(dict({k: v for k, v in SINGLE.items() if not k.startswith(("income.", "payments."))},
                     **{"has_business": "1", "business.description": "Lawn care", "business.code": "561730",
                        "business.gross_receipts": "60000", "business.expenses.22": "10000",
                        "business.materially_participated": "1", "business.no_1099_payments": "1"}))
    assert float(f.compute(q)["24"]) == 9775.78
