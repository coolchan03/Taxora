"""A reviewer's approval of one exact Form 1065 is what removes the draft stamp."""
import copy
import io
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import filing_approval as fa
from taxora.diagnostics import DiagnosticError
from taxora.form1065_pdf import build_1065_pdf, default_template_dir
from taxora.print_set import PrintSetError

CASE = Path(__file__).resolve().parent.parent / "examples" / "1065-return-2025-synthetic.json"
TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 Form 1065 PDFs not downloaded")


ADDRESS = "Example Partners LLC, 1 Main St, Austin, TX 78701"


def case():
    """The synthetic partnership with what a mailed return also needs: a full address and a service center."""
    q = json.loads(CASE.read_text(encoding="utf-8"))
    q["k1_parts"]["partnership"].update(name_address=ADDRESS, irs_center="Ogden, UT")
    return q


def approved(q):
    return fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


@needs_templates
def test_without_approval_the_copy_stays_stamped():
    _, pdf, manifest = build_1065_pdf(case(), TEMPLATES, copy="government")
    assert "NOT FOR FILING" in pages(pdf)[0]
    assert "filing_copy" not in manifest


@needs_templates
def test_approved_return_prints_with_no_draft_wording_on_any_page():
    q = case()
    approval = fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))
    _, pdf, manifest = build_1065_pdf(q, TEMPLATES, copy="government", approval=approval)
    text = pages(pdf)
    assert [n for n, page in enumerate(text) if "DRAFT" in page.upper() and "NOT FOR FILING" in page.upper()] == []
    assert "Example Partners LLC" in text[0]
    assert len(text) == 11
    assert manifest["filing_copy"] == {"reviewer": "R. Reviewer", "date": "2026-12-30"}


@needs_templates
def test_approval_lapses_when_the_return_changes():
    q = case()
    approval = fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))
    changed = copy.deepcopy(q)
    changed["header"]["A"] = "Advising"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1065_pdf(changed, TEMPLATES, approval=approval)


def test_approval_needs_the_digest_of_what_was_reviewed():
    with pytest.raises(DiagnosticError, match="changed since it was reviewed"):
        fa.approve_1065(case(), reviewer="R. Reviewer", date="2026-12-30", digest="0" * 64)


@pytest.mark.parametrize("reviewer,date", [("  ", "2026-12-30"), ("R. Reviewer", "yesterday")])
def test_approval_needs_a_reviewer_and_a_real_date(reviewer, date):
    q = case()
    with pytest.raises(DiagnosticError):
        fa.approve_1065(q, reviewer=reviewer, date=date, digest=fa.digest_1065(q))


def test_a_return_with_open_items_cannot_be_approved():
    q = case()
    del q["k1_parts"]
    with pytest.raises(DiagnosticError, match="open"):
        fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))


@needs_templates
def test_command_shows_the_digest_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "return.json", tmp_path / "return.pdf"
    source.write_text(json.dumps(case()), encoding="utf-8")
    assert fa.main([str(source), str(out)]) == 0
    assert "NOT FOR FILING" in pages(out.read_bytes())[0]  # the draft to review
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert fa.main([str(source), str(out), "--reviewer", "R. Reviewer", "--digest", digest]) == 0
    assert "NOT FOR FILING" not in pages(out.read_bytes())[0]


def test_k1_box_20_shows_the_code_that_points_to_a_statement():
    from taxora.form1065_pdf import K1_SLOTS, k1_fields
    from taxora.form1065_return import build

    fields = k1_fields(build(case())["forms"]["k1s"]["A"])
    printed = [(fields.get(code), fields.get(amount)) for code, amount in K1_SLOTS["20"]]
    assert ("Z*", "STMT") in printed  # i1065: code and asterisk when the box says STMT


@needs_templates
@pytest.mark.parametrize("extra", [{"attachments": {"8825": {(1, "10"): "not approved"}}},
                                   {"unverified": ["8867"]}])
def test_a_filing_copy_takes_no_pages_that_were_not_approved(extra):
    q = case()
    with pytest.raises(PrintSetError, match="filing copy"):
        build_1065_pdf(q, TEMPLATES, approval=approved(q), **extra)


def test_a_yes_answer_that_calls_for_another_form_blocks_approval():
    q = case()
    q["schedule_b"]["answers"]["24a"] = True
    with pytest.raises(DiagnosticError, match="(?i)not printed|open"):
        approved(q)


@pytest.mark.parametrize("change,word", [
    (lambda q, r: r.update(attachments=["Form 8990"]), "8990"),
    (lambda q, r: q["header"].update(J=True), "M-3"),
    (lambda q, r: q["page1"].update(cost_of_goods_sold="10000.00"), "1125-A"),
    (lambda q, r: q["page1"].update(other_income="10000.00"), "line 7"),
    (lambda q, r: q["page1"].update(ordinary_income_other_partnerships="5.00"), "line 4"),
    (lambda q, r: q["page1"].update(net_farm_profit="5.00"), "Schedule F"),
    (lambda q, r: q["schedule_b"]["answers"].update({"10a": True}), "10a"),
    (lambda q, r: q["schedule_b"]["answers"].update({"13a": "1"}), "13a"),
])
def test_everything_the_set_cannot_print_is_named(change, word):
    from taxora.form1065_return import build

    q = case()
    result = build(q)
    assert fa.not_printed(q, result) == []
    change(q, result)
    assert word in "; ".join(fa.not_printed(q, result))


@pytest.mark.parametrize("address", ["Example Partners LLC", "1", "Example Partners LLC, 1 Main St",
                                     "Example Partners, LLC, 1 Main St, Austin, TX 78701"])
def test_approval_needs_a_complete_partnership_address(address):
    q = case()
    q["k1_parts"]["partnership"]["name_address"] = address
    with pytest.raises(DiagnosticError, match="address"):
        approved(q)


def test_a_mailed_return_names_the_service_center():
    q = case()
    q["k1_parts"]["partnership"]["irs_center"] = "e-file"
    with pytest.raises(DiagnosticError, match="e-file"):
        approved(q)


@needs_templates
def test_approval_lapses_when_the_printed_pages_change(monkeypatch):
    from taxora import form1065_pdf

    q = case()
    approval = approved(q)
    monkeypatch.setattr(form1065_pdf, "page6_fields", lambda forms: {})
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1065_pdf(q, TEMPLATES, approval=approval)
