"""Louisiana 2025 resident return (IT-540): drafts stamped, approved copies clean.

Hand figures: (wages - 12,500 single or 25,000 joint) x 3%.
single, 40,000: 27,500 x 3% = 825; withheld 900, refund 75.
joint, 70,000: 45,000 x 3% = 1,350; withheld 1,300, owe 50.
"""
import io
import json

import pytest
from pypdf import PdfReader

from taxora import filing_approval, la_filing as f
from taxora.diagnostics import DiagnosticError

needs_templates = pytest.mark.skipif(f.template() is None, reason="pinned 2025 IT-540 not downloaded")


def single():
    return {"filing_status": "single",
            "taxpayer": {"first": "Sam", "last": "Sample", "ssn": "000-00-0001", "birth_date": "01/02/1980"},
            "address": {"street": "1 Main St", "city": "Baton Rouge", "state": "LA", "zip": "70801"},
            "phone": "225-555-0100",
            "confirm": {name: False for name in f.CONFIRM_NOT},
            "w2s": [{"who": "taxpayer", "wages": "40000", "la_withholding": "900"}]}


def joint():
    q = single()
    q.update(filing_status="married_joint",
             spouse={"first": "Pat", "last": "Sample", "ssn": "000-00-0002", "birth_date": "03/04/1981"},
             w2s=[{"who": "taxpayer", "wages": "40000", "la_withholding": "900"},
                  {"who": "spouse", "wages": "30000", "la_withholding": "400"}])
    return q


def approve(q):
    return f.approve(q, reviewer="R. Reviewer", date="2026-03-01", digest=f.digest(q))


def text(pdf):
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


@pytest.mark.parametrize("case,tax,refund,due", [(single, 825, 75, 0), (joint, 1350, 0, 50)])
def test_the_tax_matches_the_hand_figure(case, tax, refund, due):
    lines = f.compute(case())
    assert [int(lines[n]) for n in ("11", "38", "39")] == [tax, refund, due]


@needs_templates
def test_the_filing_copy_is_the_four_return_pages_and_clean():
    q = joint()
    draft = text(f.build_pdf(q))
    assert len(draft) == 4 and all("NOT FOR FILING" in page for page in draft)
    clean = text(f.build_pdf(q, approval=approve(q)))
    assert len(clean) == 4 and all("NOT FOR FILING" not in page and "REVIEW COPY" not in page for page in clean)
    for value in ("Sam", "Sample", "Pat", "1 Main St", "Baton Rouge", "70801"):
        assert value in clean[0], value


def test_approval_lapses_when_the_return_changes():
    q = single()
    approval = approve(q)
    q["address"]["street"] = "2 Main St"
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
    (_set("confirm.age_65_or_older", True), "age_65_or_older"),
    (_set("confirm.has_dependents", True), "has_dependents"),
    (_set("filing_status", "head_of_household"), "filing_status"),
    (_set("taxpayer.ssn", "1"), "ssn"),
    (_set("taxpayer.birth_date", "1980"), "birth_date"),
    (_set("address.zip", "x"), "zip"),
    (_set("w2s.0.wages", "-1"), "wages"),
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
    assert filing_approval.main(["--form", "la-it540", str(source), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "la-it540", str(source), str(out), "--reviewer", "R",
                                 "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in page for page in text(out.read_bytes()))
