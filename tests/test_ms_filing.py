"""Mississippi 2025 resident return (80-105 with 80-107): drafts stamped, approved copies clean.

Hand figures: 0% on the first $10,000 of taxable income, 4.4% above it.
single, wages 40,000: 40,000 - 2,300 - 6,000 = 31,700; 21,700 x 4.4% = 954.80 -> 955.
joint, wages 40,000 and 30,000: column B takes the whole 4,600 deduction and 12,000 exemption:
A 40,000 -> 1,320; B 13,400 -> 149.60 -> 150; total 1,470.
"""
import io
import json

import pytest
from pypdf import PdfReader

from taxora import filing_approval, ms_filing as f, print_states
from taxora.diagnostics import DiagnosticError

needs_templates = pytest.mark.skipif(f.templates() is None, reason="pinned 2025 Mississippi PDFs not downloaded")


def w2(who, wages, tax):
    return {"who": who, "employer": "Example Employer LLC", "employer_ein": "00-0000009", "street": "2 Oak Ave",
            "city": "Jackson", "state": "MS", "zip": "39201", "ms_wages": wages, "ms_withholding": tax}


def single():
    return {"filing_status": "single", "taxpayer": {"first": "Sam", "last": "Sample", "ssn": "000-00-0001"},
            "address": {"street": "1 Main St", "city": "Jackson", "state": "MS", "zip": "39201", "county_code": "25"},
            "confirm": {name: False for name in f.CONFIRM_NOT}, "w2s": [w2("taxpayer", "40000", "1200")]}


def joint():
    q = single()
    q.update(filing_status="married_joint", spouse={"first": "Pat", "last": "Sample", "ssn": "000-00-0002"},
             w2s=[w2("taxpayer", "40000", "900"), w2("spouse", "30000", "400")])
    return q


def approve(q):
    return f.approve(q, reviewer="R. Reviewer", date="2026-03-01", digest=f.digest(q))


def text(pdf):
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


@pytest.mark.parametrize("case,tax,refund,due", [(single, 955, 245, 0), (joint, 1470, 0, 170)])
def test_the_tax_matches_the_hand_figure(case, tax, refund, due):
    lines = print_states.line_values(f.compute(case()))
    assert [int(lines.get(n, 0)) for n in ("17", "34", "35")] == [tax, refund, due]


@needs_templates
def test_draft_pages_are_stamped_and_the_filing_copy_names_everyone():
    q = joint()
    draft = PdfReader(io.BytesIO(f.build_pdf(q))).pages
    assert all("NOT FOR FILING" in p.extract_text().upper() for p in draft)
    clean = text(f.build_pdf(q, approval=approve(q)))
    assert "NOT FOR FILING" not in clean.upper() and "REVIEW COPY" not in clean
    for value in ("Sam", "Sample", "000-00-0001", "Pat", "000-00-0002", "1 Main St", "Jackson", "39201",
                  "Example Employer LLC", "00-0000009"):
        assert value in clean, value


def test_approval_lapses_when_the_return_changes():
    q = single()
    approval = approve(q)
    q["w2s"][0]["ms_withholding"] = "1300"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        f.check(approval, q)


def _set(path, value):
    def change(q):
        *parents, last = path.split(".")
        for key in parents:
            q = q[int(key)] if key.isdigit() else q[key]
        q[last] = value
    return change


@pytest.mark.parametrize("change,why", [
    (_set("confirm.other_income", True), "other_income"),
    (_set("confirm.has_dependents", True), "has_dependents"),
    (_set("filing_status", "head_of_family"), "filing_status"),
    (_set("taxpayer.ssn", "1"), "ssn"),
    (_set("taxpayer.first", "Jos\u00e9"), "first"),
    (_set("address.county_code", ""), "county_code"),
    (_set("w2s.0.employer_ein", "x"), "employer_ein"),
    (_set("w2s.0.ms_wages", "-1"), "ms_wages"),
    (_set("w2s", []), "w2s"),
])
def test_a_return_it_cannot_finish_is_refused(change, why):
    q = single()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


@needs_templates
def test_the_command_drafts_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "in.json", tmp_path / "out.pdf"
    source.write_text(json.dumps(single()), encoding="utf-8")
    assert filing_approval.main(["--form", "ms-80-105", str(source), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "ms-80-105", str(source), str(out), "--reviewer", "R",
                                 "--digest", digest]) == 0
    assert "NOT FOR FILING" not in text(out.read_bytes()).upper()
