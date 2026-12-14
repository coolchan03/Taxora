from datetime import date

import pytest

from taxora.clients import new_client_id
from taxora.coverage import CoverageEntry, CoverageLevel, CoverageRegistry, FilingMode
from taxora.diagnostics import Diagnostic, DiagnosticReport, Severity
from taxora.returns import Authorization, ReturnError, ReturnKind, ReturnStatus, TaxReturn

COV = CoverageRegistry([CoverageEntry(2023, "US", "1065", CoverageLevel.VALIDATED, ("synthetic-suite",))])
FORMS = [("US", "1065")]


def fresh():
    return TaxReturn(new_client_id(), 2023, "US", "1065")


def through_review(r):
    r.mark_prepared("prep")
    r.start_review("rev")
    r.complete_review("rev")


def test_full_lifecycle_and_history():
    r = fresh()
    through_review(r)
    r.approve_for_filing("rev", DiagnosticReport(), COV, FORMS, FilingMode.PAPER)
    with pytest.raises(ReturnError):
        r.mark_filed("prep", "mail-1")  # no authorization yet
    r.record_authorization(Authorization("8879-PE", date(2024, 3, 1), "doc-sig-1", "Synthetic Partner"))
    r.mark_filed("prep", "certified-mail-0001")
    r.record_outcome("prep", True)
    assert r.status is ReturnStatus.ACCEPTED
    assert [e.status for e in r.events][-2:] == [ReturnStatus.FILED, ReturnStatus.ACCEPTED]
    assert r.to_json()["authorization"]["form"] == "8879-PE"


def test_reviewer_must_differ():
    r = fresh()
    r.mark_prepared("prep")
    with pytest.raises(ReturnError):
        r.start_review("prep")


def test_blockers_and_coverage_stop_approval():
    r = fresh()
    through_review(r)
    bad = DiagnosticReport([Diagnostic("X", Severity.CRITICAL, "blocked")])
    with pytest.raises(ReturnError):
        r.approve_for_filing("rev", bad, COV, FORMS, FilingMode.PAPER)
    with pytest.raises(ReturnError):
        r.approve_for_filing("rev", DiagnosticReport(), COV, FORMS, FilingMode.EFILE)  # only VALIDATED
    with pytest.raises(ReturnError):
        r.approve_for_filing("rev", DiagnosticReport(), COV, [("US-TX", "05-158")], FilingMode.PAPER)
    assert r.status is ReturnStatus.REVIEWED


def test_invalid_transitions():
    r = fresh()
    with pytest.raises(ReturnError):
        r.complete_review("rev")
    with pytest.raises(ReturnError):
        r.record_outcome("x", True)


def test_amended_and_superseded_need_link():
    with pytest.raises(ReturnError):
        TaxReturn(new_client_id(), 2023, "US", "1065", ReturnKind.AMENDED)
    with pytest.raises(ReturnError):
        TaxReturn(new_client_id(), 2023, "US", "1065", replaces="x")
    r = fresh()
    through_review(r)
    r.approve_for_filing("rev", DiagnosticReport(), COV, FORMS, FilingMode.PAPER)
    r.record_authorization(Authorization("8879-PE", date(2024, 3, 1), "doc", "Signer"))
    r.mark_filed("prep", "ref")
    with pytest.raises(ReturnError):
        r.amend(2)
    r.record_outcome("prep", True)
    a = r.amend(2)
    assert a.kind is ReturnKind.AMENDED and a.replaces == r.return_id and a.status is ReturnStatus.DRAFT


def test_short_year_and_period_validation():
    r = TaxReturn(new_client_id(), 2023, "US", "1120", period_start=date(2023, 7, 1), period_end=date(2023, 12, 31))
    assert r.short_year
    full = TaxReturn(new_client_id(), 2023, "US", "1120", period_start=date(2023, 1, 1), period_end=date(2023, 12, 31))
    assert not full.short_year
    with pytest.raises(ReturnError):
        TaxReturn(new_client_id(), 2023, "US", "1120", period_start=date(2023, 1, 1))
    with pytest.raises(ReturnError):
        TaxReturn(new_client_id(), 2023, "US", "1120", period_start=date(2023, 1, 1), period_end=date(2024, 6, 1))


def test_rejected_returns_to_draft():
    r = fresh()
    through_review(r)
    r.approve_for_filing("rev", DiagnosticReport(), COV, FORMS, FilingMode.PAPER)
    r.record_authorization(Authorization("8879-PE", date(2024, 3, 1), "doc", "Signer"))
    r.mark_filed("prep", "ref")
    r.record_outcome("prep", False, "synthetic rejection")
    r.reopen("prep", "fix rejection")
    assert r.status is ReturnStatus.DRAFT


def test_reopen_after_approval_clears_authorization():
    r = fresh()
    through_review(r)
    r.approve_for_filing("rev", DiagnosticReport(), COV, FORMS, FilingMode.PAPER)
    r.record_authorization(Authorization("8879-PE", date(2024, 3, 1), "doc", "Signer"))
    r.reopen("prep", "client sent a corrected K-1")
    assert r.authorization is None and r.filing_mode is None
