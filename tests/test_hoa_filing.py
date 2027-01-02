"""Form 1120-H: every draft page is stamped; an approved return prints clean."""
import io
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import filing_approval
from taxora.diagnostics import DiagnosticError
from taxora.hoa_pdf import FORM, approve_1120h, digest_1120h, review_pdf

EXAMPLE = Path("examples/1120h-return-2025-synthetic.json")
pytestmark = pytest.mark.skipif(not FORM.is_file(), reason="pinned 2025 Form 1120-H not downloaded")


def case():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def approval_of(data):
    return approve_1120h(reviewer="R. Reviewer", date="2026-12-30", digest=digest_1120h(**data), **data)


def test_every_unapproved_page_is_stamped():
    assert all("NOT FOR FILING" in page for page in pages(review_pdf(**case())))


def test_an_approved_return_prints_clean():
    data = case()
    pdf = review_pdf(approval=approval_of(data), **data)
    assert all("NOT FOR FILING" not in page for page in pages(pdf))
    fields = PdfReader(io.BytesIO(pdf)).get_fields()
    assert [f["/V"] for name, f in fields.items() if name.endswith("f1_04[0]")] == ["Synthetic HOA"]


def test_approval_lapses_when_the_return_changes():
    data = case()
    approval = approval_of(data)
    data["identity"]["street"] = "2 Test St"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        review_pdf(approval=approval, **data)


@pytest.mark.parametrize("missing", ["name", "street", "city", "state", "zip", "ein"])
def test_approval_needs_the_mailing_identity(missing):
    data = case()
    data["identity"][missing] = ""
    with pytest.raises((DiagnosticError, ValueError), match=f"(?i){missing}"):
        approval_of(data)


def test_the_command_drafts_then_writes_the_filing_copy(tmp_path, capsys):
    out = tmp_path / "return.pdf"
    assert filing_approval.main(["--form", "1120h", str(EXAMPLE), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1120h", str(EXAMPLE), str(out), "--reviewer", "R. Reviewer",
                                 "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in page for page in pages(out.read_bytes()))


@pytest.mark.parametrize("form", ["1065", "1120s", "1120", "1120h"])
@pytest.mark.parametrize("content", [None, "{bad", "[]", "{}"])
def test_the_command_explains_bad_input_instead_of_crashing(form, content, tmp_path, capsys):
    source, out = tmp_path / "in.json", tmp_path / "out.pdf"
    if content is not None:
        source.write_text(content, encoding="utf-8")
    assert filing_approval.main(["--form", form, str(source), str(out)]) == 2
    assert capsys.readouterr().err.startswith("Cannot continue: ")
    assert not out.exists()


def test_a_filing_copy_is_one_page_with_no_draft_text():
    data = case()
    data["inputs"]["other_deductions"] = "100"
    data["statements"] = {"15": [{"type": "Management", "amount": "100"}]}
    with pytest.raises((DiagnosticError, ValueError)):
        approval = approval_of(data)
        assert all("NOT FOR FILING" not in page for page in pages(review_pdf(approval=approval, **data)))


@pytest.mark.parametrize("key,value", [("ein", "x"), ("state", "ZZZZ"), ("zip", "abc"), ("name", "N" * 90),
                                       ("city", "\u041c\u043e")])
def test_approval_checks_the_identity_entries(key, value):
    data = case()
    data["identity"][key] = value
    with pytest.raises((DiagnosticError, ValueError), match=f"(?i){key}"):
        approval_of(data)


def test_the_command_never_overwrites_its_input(tmp_path, capsys):
    source = tmp_path / "return.json"
    source.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    assert filing_approval.main(["--form", "1120h", str(source), str(source)]) == 2
    assert json.loads(source.read_text(encoding="utf-8"))
