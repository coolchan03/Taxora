"""Findings from the 2026-12-30 review: each of these once produced a wrong or incomplete filing copy."""
import io

import pytest
from pypdf import PdfReader

from taxora import individual_filing as fed, la_filing as la, ms_filing as ms
from taxora.diagnostics import DiagnosticError
from test_individual_filing import joint as fed_joint, needs_templates, single as fed_single, TEMPLATES
from test_la_filing import joint as la_joint, single as la_single
from test_ms_filing import joint as ms_joint, single as ms_single

FILERS = [(fed, fed_single), (ms, ms_single), (la, la_single)]


def put(q, path, value):
    *parents, last = path.split(".")
    for key in parents:
        q = q[int(key)] if key.isdigit() else q[key]
    q[last] = value


def approve(module, q, date="2026-03-01"):
    return module.approve(q, reviewer="R", date=date, digest=module.digest(q))


def refused(module, q, why, **kw):
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(module, q, **kw)


@pytest.mark.parametrize("module,case", FILERS)
@pytest.mark.parametrize("path,value,why", [
    ("taxpayer.first", None, "first"),
    ("address.street", None, "street"),
    ("taxpayer.first", "W" * 40, "too long|fit"),
    ("taxpayer.last", "W" * 40, "too long|fit"),
    ("address.street", "W" * 60, "too long|fit"),
    ("taxpayer.ssn", "\u0660\u0660\u0660-00-0001", "ssn"),
    ("taxpayer.ssn", "000-00-0000", "ssn"),
    ("filing_status", [], "filing_status"),
])
def test_bad_identity_text_is_refused(module, case, path, value, why):
    q = case()
    put(q, path, value)
    refused(module, q, why)


@pytest.mark.parametrize("module,case", [(fed, fed_joint), (ms, ms_joint), (la, la_joint)])
def test_spouses_need_different_ssns(module, case):
    q = case()
    q["spouse"]["ssn"] = q["taxpayer"]["ssn"]
    refused(module, q, "same")


@pytest.mark.parametrize("module,case", FILERS)
def test_an_approval_cannot_be_dated_in_the_future(module, case):
    refused(module, case(), "future", date="2099-01-01")


@pytest.mark.parametrize("path,value,why", [
    ("filing_status", "hoh", "filing_status"),
    ("taxpayer.occupation", None, "occupation"),
    ("address.apt", "W" * 30, "too long|fit"),
    ("income.medicare_wages", "200001", "8959"),
    ("income.medicare_wages", None, "medicare_wages"),
    ("confirm.tax_exempt_interest", True, "tax_exempt_interest"),
    ("confirm.dependent_care_or_employer_hsa", True, "dependent_care_or_employer_hsa"),
    ("confirm.deceased", True, "deceased"),
    ("confirm.identity_protection_pin", True, "identity_protection_pin"),
    ("confirm.nonresident_or_dual_status_alien", True, "nonresident"),
    ("confirm.main_home_outside_us", True, "main_home_outside_us"),
])
def test_federal_facts_that_change_the_return_are_refused(path, value, why):
    q = fed_single()
    put(q, path, value)
    refused(fed, q, why)


@pytest.mark.parametrize("case,wages", [(fed_single, "9000"), (fed_joint, "10000")])
def test_an_income_low_enough_for_the_earned_income_credit_is_refused(case, wages):
    q = case()
    q["income"].update(wages=wages, medicare_wages=wages)
    refused(fed, q, "earned income credit")


@needs_templates
def test_the_federal_copy_checks_the_us_home_box():
    q = fed_single()
    fields = PdfReader(io.BytesIO(fed.build_pdf(q, TEMPLATES, approval=approve(fed, q))))
    assert fed._header_values(q)[(1, "cb5")] == "X" and len(fields.pages) == 2


def test_mississippi_rows_round_half_up_and_match_the_return():
    q = ms_single()
    row = dict(q["w2s"][0], ms_wages="100.50", ms_withholding="100.50")
    q["w2s"] = [row, dict(row)]
    lines = ms.print_states.line_values(ms.compute(q))
    printed = [t for _, name, _, t in ms._identity(q)["MS-107-2025"] if name.endswith("Taxable Income")]
    assert printed == ["101", "101"] and int(float(lines["24"])) == 202


@pytest.mark.parametrize("module,case,fact", [
    (ms, ms_single, "deceased"), (ms, ms_single, "income_from_outside_mississippi"), (la, la_single, "itin")])
def test_state_facts_that_change_the_return_are_refused(module, case, fact):
    q = case()
    q["confirm"][fact] = True
    refused(module, q, fact)


def test_mississippi_refuses_a_late_balance_due_and_underpaid_estimates():
    q = ms_joint()                                    # owes 170 of 1,470
    refused(ms, q, "interest", date="2026-04-16")
    approve(ms, q, date="2026-04-15")
    q = ms_single()
    q["w2s"][0]["ms_withholding"] = "0"               # nothing prepaid against 955
    refused(ms, q, "80%")


def test_louisiana_refuses_a_late_balance_due():
    q = la_joint()                                    # owes 50
    refused(la, q, "interest", date="2026-05-16")
    approve(la, q, date="2026-05-15")


@pytest.mark.parametrize("path,value,why", [
    ("taxpayer.birth_date", "01/01/1961", "65"),
    ("taxpayer.birth_date", "99/99/1980", "birth_date"),
    ("taxpayer.ssn", "900-70-0001", "ITIN"),
    ("phone", "12", "phone"),
])
def test_louisiana_identity_must_agree_with_the_answers(path, value, why):
    q = la_single()
    put(q, path, value)
    refused(la, q, why)
