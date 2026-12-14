import pytest

from taxora.diagnostics import Diagnostic, DiagnosticError, DiagnosticReport, Override, Severity


def diag(code, sev, target="US/TEST/1"):
    return Diagnostic(code, sev, f"{code} message", target)


def test_critical_blocks_and_cannot_be_overridden():
    r = DiagnosticReport([diag("C1", Severity.CRITICAL)])
    assert not r.is_fileable()
    with pytest.raises(DiagnosticError):
        r.add_override(Override("C1", "US/TEST/1", "this is a long enough reason", "prep"))


def test_error_needs_approved_override():
    r = DiagnosticReport([diag("E1", Severity.ERROR), diag("W1", Severity.WARNING)])
    assert [d.code for d in r.blockers()] == ["E1"]
    o = Override("E1", "US/TEST/1", "client provided signed statement", "prep")
    r.add_override(o)
    assert not r.is_fileable()  # not approved yet
    r.add_override(o.approve("reviewer"))
    assert r.is_fileable()


def test_override_documentation_required():
    with pytest.raises(DiagnosticError):
        Override("E1", "t", "short", "prep")
    with pytest.raises(DiagnosticError):
        Override("E1", "t", "long enough reason here", "")
    o = Override("E1", "t", "long enough reason here", "prep")
    with pytest.raises(DiagnosticError):
        o.approve("prep")


def test_duplicates_collapsed_and_json():
    r = DiagnosticReport([diag("E1", Severity.ERROR), diag("E1", Severity.ERROR)])
    assert len(r.diagnostics) == 1
    assert r.to_json()["blockers"] == ["E1"]
