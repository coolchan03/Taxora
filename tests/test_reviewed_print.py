"""Any printable 2025 state form: stamped draft, then an unstamped copy once the user approves that exact result."""
import io
import json

import pytest
from pypdf import PdfReader

from taxora import entry_states, filing_approval, print_states, reviewed_print as f
from taxora.diagnostics import DiagnosticError

KEY = "IL IL-1040"


def values(agi="50000"):
    status = next(s for s in entry_states.fields(KEY) if s.name == "filing_status").choices[0]
    return {"filing_status": status, "federal_agi": agi, "use_tax": "0", "reviewed": "1"}


FILES = f.blanks(KEY)
needs_blanks = pytest.mark.skipif(not FILES, reason="pinned IL blanks not downloaded")


def approve(v):
    return f.approve(KEY, v, reviewer="R", date="2026-03-01", digest=f.digest(KEY, v))


def text(pdf):
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


@needs_blanks
def test_draft_is_stamped_and_the_approved_copy_is_not():
    v = values()
    draft, _ = f.build_pdf(KEY, v, FILES)
    assert all("not for filing" in page for page in text(draft))
    clean, info = f.build_pdf(KEY, v, FILES, approval=approve(v))
    assert all("not for filing" not in page and "REVIEW COPY" not in page for page in text(clean))
    assert info["printed"]


@needs_blanks
def test_the_copy_keeps_the_blank_boxes_fillable_but_not_the_stamped_ones():
    v = values()
    clean, _ = f.build_pdf(KEY, v, FILES, approval=approve(v))
    reader = PdfReader(io.BytesIO(clean))
    assert reader.get_fields(), "name and SSN must still be typeable"
    widgets = sum(1 for p in reader.pages for a in p.get("/Annots", [])
                  if a.get_object().get("/Subtype") == "/Widget")
    blank = sum(1 for path in FILES for p in PdfReader(path).pages for a in p.get("/Annots", [])
                if a.get_object().get("/Subtype") == "/Widget")
    assert 0 < widgets < blank


def test_approval_lapses_when_an_entry_changes():
    v = values()
    approval = approve(v)
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        f.check(approval, KEY, values("60000"))


def test_a_missing_blank_is_refused():
    with pytest.raises(DiagnosticError, match="official PDF"):
        f.build_pdf(KEY, values(), [])


@needs_blanks
def test_the_command_drafts_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "in.json", tmp_path / "out.pdf"
    source.write_text(json.dumps({"form": KEY, "values": values()}), encoding="utf-8")
    assert filing_approval.main(["--form", "state", str(source), str(out)]) == 0
    printed = capsys.readouterr().out
    assert "by hand" in printed
    digest = printed.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "state", str(source), str(out), "--reviewer", "R",
                                 "--digest", digest]) == 0
    assert all("not for filing" not in page for page in text(out.read_bytes()))


@pytest.mark.parametrize("bad", [{}, {"form": "ZZ 1", "values": {}}, {"form": KEY, "values": []}])
def test_bad_input_is_a_message_not_a_crash(bad, tmp_path, capsys):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(bad), encoding="utf-8")
    assert filing_approval.main(["--form", "state", str(source), str(tmp_path / "o.pdf")]) == 2
    assert "Cannot continue" in capsys.readouterr().err
