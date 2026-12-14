import pytest

from taxora.coverage import CoverageEntry, CoverageError, CoverageLevel, CoverageRegistry, FilingMode
from taxora.diagnostics import DiagnosticReport


def test_default_is_unsupported_and_blocks():
    reg = CoverageRegistry()
    assert reg.level(2023, "US", "1065") is CoverageLevel.UNSUPPORTED
    diags = reg.check(2023, [("US", "1065")], FilingMode.PREVIEW)
    assert len(diags) == 1 and not DiagnosticReport(diags).is_fileable()


def test_levels_gate_modes():
    reg = CoverageRegistry([
        CoverageEntry(2023, "US", "1065", CoverageLevel.VALIDATED, ("tests/fixture-a",)),
        CoverageEntry(2023, "US-TX", "05-158", CoverageLevel.CALCULATES, ("tests/fixture-b",)),
    ])
    forms = [("US", "1065"), ("US-TX", "05-158")]
    assert reg.check(2023, forms, FilingMode.PREVIEW) == []
    paper = reg.check(2023, forms, FilingMode.PAPER)
    assert [d.target for d in paper] == ["US-TX/05-158"]
    assert len(reg.check(2023, forms, FilingMode.EFILE)) == 2
    assert reg.level(2022, "US", "1065") is CoverageLevel.UNSUPPORTED  # per-year


def test_evidence_required_and_validation():
    with pytest.raises(CoverageError):
        CoverageEntry(2023, "US", "1120", CoverageLevel.CALCULATES)
    CoverageEntry(2023, "US", "1120", CoverageLevel.IN_DEVELOPMENT)
    with pytest.raises(Exception):
        CoverageEntry(2009, "US", "1120", CoverageLevel.IN_DEVELOPMENT)
    with pytest.raises(CoverageError):
        CoverageEntry(2023, "US", "bad form!", CoverageLevel.IN_DEVELOPMENT)


def test_json_roundtrip():
    reg = CoverageRegistry([CoverageEntry(2023, "US", "1120-S", CoverageLevel.VALIDATED, ("x",), "n")])
    again = CoverageRegistry.from_json(reg.to_json())
    assert again.to_json() == reg.to_json()
    assert again.summary()["VALIDATED"] == 1
