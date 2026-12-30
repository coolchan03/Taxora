"""Simple 2025 Form 1040: drafts are stamped; only an approved, complete return prints clean.

Hand figures (2025 rates, Tax Table midpoint of the $50 bracket):
single, wages 60,000: 60,000 - 15,750 = 44,250; 1,192.50 + 12% x (44,275 - 11,925) = 5,074.50 -> 5,075.
joint, wages 100,000: 100,000 - 31,500 = 68,500; 2,385 + 12% x (68,525 - 23,850) = 7,746.
"""
import io
import json
from decimal import Decimal

import pytest
from pypdf import PdfReader

from taxora import filing_approval, individual_filing as f
from taxora.diagnostics import DiagnosticError
from taxora.form1040_pdf import default_template_dir

TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 Form 1040 not downloaded")

NONE_APPLY = {name: False for name in f.CONFIRM_NOT}


def single():
    return {"filing_status": "single",
            "taxpayer": {"first": "Sam", "last": "Sample", "ssn": "000-00-0001", "occupation": "Teacher"},
            "address": {"street": "1 Main St", "city": "Austin", "state": "TX", "zip": "78701"},
            "digital_assets": False, "confirm": dict(NONE_APPLY),
            "income": {"wages": "60000", "medicare_wages": "60000"}, "payments": {"w2_withholding": "6000"}}


def joint():
    q = single()
    q.update(filing_status="mfj", income={"wages": "100000", "medicare_wages": "100000"}, payments={"w2_withholding": "7000"},
             spouse={"first": "Pat", "last": "Sample", "ssn": "000-00-0002", "occupation": "Nurse"})
    return q


def approve(q):
    return f.approve(q, reviewer="R. Reviewer", date="2026-03-01", digest=f.digest(q))


def pages(pdf):
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


@pytest.mark.parametrize("case,tax,refund,owed", [(single, 5075, 925, 0), (joint, 7746, 0, 746)])
def test_the_tax_matches_the_hand_figure(case, tax, refund, owed):
    lines = f.compute(case())
    assert [Decimal(lines[n]) for n in ("16", "34", "37")] == [tax, refund, owed]


@needs_templates
def test_draft_pages_are_stamped_and_the_filing_copy_is_not():
    q = single()
    assert all("NOT FOR FILING" in t for t in pages(f.build_pdf(q, TEMPLATES)))
    clean = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(clean) == 2 and all("NOT FOR FILING" not in t for t in clean)


@needs_templates
def test_the_filing_copy_names_the_taxpayer_and_shows_the_amounts():
    q = joint()
    pdf = f.build_pdf(q, TEMPLATES, approval=approve(q))
    shown = [str(a.get_object().get("/V", "")) for p in PdfReader(io.BytesIO(pdf)).pages
             for a in p.get("/Annots", [])] + pages(pdf)
    text = " ".join(shown)
    text += " " + "".join(text.split())  # SSNs print one digit per cell
    for value in ("Sam", "Sample", "000000001", "Pat", "000000002", "1 Main St", "Austin", "78701", "Teacher",
                  "Nurse", "100,000", "7,746"):
        assert value in text.replace(".00", "") or value.replace(",", "") in text, value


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
            q = q.setdefault(key, {})
        q[last] = value
    return change


@pytest.mark.parametrize("change,why", [
    (_set("confirm.age_65_or_blind", True), "age_65_or_blind"),
    (_set("confirm.has_dependents", True), "has_dependents"),
    (_set("confirm.claims_earned_income_credit", True), "claims_earned_income_credit"),
    (lambda q: q["confirm"].pop("foreign_accounts"), "foreign_accounts"),
    (_set("income.interest", "1500.01"), "Schedule B"),
    (_set("income.dividends", "2000"), "Schedule B"),
    (_set("income.wages", "250000"), "200,000"),
    (_set("income.self_employment", "1"), "self_employment"),
    (_set("income.qualified_dividends", "10"), "qualified"),
    (_set("income.wages", "-5"), "wages"),
    (_set("income.wages", "NaN"), "wages"),
    (_set("taxpayer.ssn", "123"), "ssn"),
    (_set("taxpayer.first", ""), "first"),
    (_set("address.zip", "abc"), "zip"),
    (_set("digital_assets", "no"), "digital_assets"),
    (_set("filing_status", "mfs"), "filing_status"),
])
def test_a_return_it_cannot_finish_is_refused(change, why):
    q = single()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_a_joint_return_needs_the_spouse():
    q = joint()
    del q["spouse"]
    with pytest.raises((DiagnosticError, ValueError), match="spouse"):
        approve(q)


@needs_templates
def test_the_command_drafts_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "in.json", tmp_path / "out.pdf"
    source.write_text(json.dumps(single()), encoding="utf-8")
    assert filing_approval.main(["--form", "1040", str(source), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1040", str(source), str(out), "--reviewer", "R", "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in t for t in pages(out.read_bytes()))
