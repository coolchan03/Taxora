"""Forms 1120-S and 1120: drafts are stamped; only an approved, complete return prints clean."""
import copy
import io

import pytest
from pypdf import PdfReader

from taxora import corporate_filing as cf
from taxora.diagnostics import DiagnosticError
from taxora.form1120_pdf import build_1120_pdf
from taxora.form1120s_pdf import build_1120s_pdf, default_template_dir
from taxora.print_set import PrintSetError
from test_form1120_return import tiny
from test_form1120_schedule_k import answers
from test_form1120s_return import ats5

TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 corporate PDFs not downloaded")

MAILING = {"street": "1 Main St", "city": "Austin", "state": "TX", "zip": "78701",
           "date_incorporated": "2020-01-15", "business_code": "541600"}


def s_case():
    """ATS 5 without the entries that call for forms this set does not print."""
    q = ats5()
    q["mailing"] = dict(MAILING, election_date="2020-02-01")
    return q


def c_case():
    """The small-corporation case with no cost of goods sold (no Form 1125-A) and its two statements."""
    q = tiny()
    q["schedule_k"] = answers(**{"29c": False})
    q["page1"].update(gross_receipts="150000", cost_of_goods_sold="0")
    q["statements"] = {"p1:10": [{"description": "Miscellaneous income", "amount": "500"}],
                       "p1:26": [{"description": "Office expense", "amount": "31500"}]}
    q["mailing"] = {k: v for k, v in MAILING.items() if k != "business_code"}  # no such box on page 1
    return q


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def unstamped_pages(pdf):
    return [n for n, text in enumerate(pages(pdf)) if "NOT FOR FILING" not in text]


@needs_templates
def test_every_unapproved_c_corporation_page_is_stamped():
    _, pdf, manifest = build_1120_pdf(tiny(), TEMPLATES)
    assert unstamped_pages(pdf) == []
    assert "filing_copy" not in manifest


@needs_templates
def test_approved_c_corporation_prints_clean_with_its_address():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    _, pdf, manifest = build_1120_pdf(q, TEMPLATES, approval=approval)
    text = pages(pdf)
    assert all("NOT FOR FILING" not in page for page in text)
    for value in ("1 Main St", "Austin", "TX", "78701", "2020-01-15"):
        assert value in text[0]
    assert manifest["filing_copy"] == {"reviewer": "R. Reviewer", "date": "2026-12-30"}


@needs_templates
def test_approval_lapses_when_the_address_changes():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    changed = copy.deepcopy(q)
    changed["mailing"]["street"] = "2 Main St"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1120_pdf(changed, TEMPLATES, approval=approval)


@pytest.mark.parametrize("missing", ["street", "city", "state", "zip", "date_incorporated"])
def test_approval_needs_the_mailing_details(missing):
    q = c_case()
    del q["mailing"][missing]
    with pytest.raises(DiagnosticError, match=missing):
        cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))


def test_a_line_that_says_attach_statement_needs_one_that_adds_up():
    values = {"1120": {(1, "26"): "100.00"}}
    assert any("line 26" in why for why in cf.unsupported("1120", values, {}))
    short = {"p1:26": [{"description": "Bank fees", "amount": "40.00"}]}
    assert any("add up" in why for why in cf.unsupported("1120", values, short))
    full = {"p1:26": [{"description": "Bank fees", "amount": "100.00"}]}
    assert cf.unsupported("1120", values, full) == []


def test_a_line_that_says_attach_a_form_needs_that_form_in_the_set():
    values = {"1120": {(1, "2"): "100.00"}}
    assert any("1125-A" in why for why in cf.unsupported("1120", values, {}))
    assert cf.unsupported("1120", dict(values, **{"1125a": {(1, "8"): "100.00"}}), {}) == []


@needs_templates
def test_a_filing_copy_takes_no_unapproved_attachments():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    with pytest.raises(PrintSetError, match="filing copy"):
        build_1120_pdf(q, TEMPLATES, approval=approval, attachments={"4562": {(3, "44"): "1.00"}})


@needs_templates
def test_s_corporation_statement_pages_come_from_the_entered_items():
    q = s_case()
    lines = cf.statements("1120s", q)
    assert lines["p1:20"] == [{"description": "Other deductions per Attachment 2", "amount": "52938"}]
    assert lines["p1:5"] == [{"description": "Miscellaneous Income", "amount": "4860"}]
    _, pdf, _ = build_1120s_pdf(q, TEMPLATES, attachments={"4562": {(1, "17"): "11463.00"},
                                                          "4797": {(1, "17"): "5179.00"}})
    assert unstamped_pages(pdf) == []
    assert any("Other deductions per Attachment 2" in page for page in pages(pdf))


@pytest.mark.parametrize("form,case,part", [("1120", c_case, "schedule_k"), ("1120s", s_case, "schedule_b")])
def test_approval_needs_the_questions_answered(form, case, part):
    q = case()
    del q[part]
    with pytest.raises(DiagnosticError, match="questions are not answered"):
        cf.approve(form, q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest(form, q))


@needs_templates
def test_the_s_corporation_page_1_shows_the_number_of_shareholders():
    q = s_case()
    result = build_1120s_pdf(q, TEMPLATES, attachments={"4562": {(1, "17"): "11463.00"},
                                                        "4797": {(1, "17"): "5179.00"}})[0]
    assert cf.mailing_values("1120s", q, result)[(1, "w16")] == "2"


@needs_templates
def test_the_command_drafts_then_writes_a_corporate_filing_copy(tmp_path, capsys):
    import json

    from taxora import filing_approval

    source, out = tmp_path / "return.json", tmp_path / "return.pdf"
    source.write_text(json.dumps(c_case()), encoding="utf-8")
    assert filing_approval.main(["--form", "1120", str(source), str(out)]) == 0
    assert unstamped_pages(out.read_bytes()) == []
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1120", str(source), str(out), "--reviewer", "R. Reviewer",
                                 "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in page for page in pages(out.read_bytes()))
