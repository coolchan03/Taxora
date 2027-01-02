"""The app's "approve and print" calls: the same commands as the terminal, without typing a digest."""
import json
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web" / "api"))
sys.path.insert(0, str(Path(__file__).parent))

import web_filing  # noqa: E402
from taxora_web import METHODS  # noqa: E402
from test_la_filing import single as la_single  # noqa: E402
from taxora import la_filing, reviewed_print  # noqa: E402

needs_la = pytest.mark.skipif(la_filing.template() is None, reason="pinned IT-540 not downloaded")


def test_the_page_can_reach_it():
    assert "filing_copy" in METHODS


@needs_la
def test_draft_then_approval_by_name():
    text = json.dumps(la_single())
    draft = web_filing.filing_copy("la-it540", text)
    assert len(draft["digest"]) == 64
    assert all("NOT FOR FILING" in p.extract_text() for p in PdfReader(draft["path"]).pages)
    final = web_filing.filing_copy("la-it540", text, reviewer="R", digest=draft["digest"])
    assert all("NOT FOR FILING" not in p.extract_text() for p in PdfReader(final["path"]).pages)


@needs_la
def test_approval_needs_the_draft_of_the_same_entries():
    draft = web_filing.filing_copy("la-it540", json.dumps(la_single()))
    changed = la_single()
    changed["address"]["street"] = "9 Other St"
    with pytest.raises(ValueError, match="changed"):
        web_filing.filing_copy("la-it540", json.dumps(changed), reviewer="R", digest=draft["digest"])
    with pytest.raises(ValueError, match="draft"):
        web_filing.filing_copy("la-it540", json.dumps(la_single()), reviewer="R")


def test_uploaded_blanks_are_recognised_by_their_contents(tmp_path):
    files = reviewed_print.blanks("IL IL-1040")
    if not files:
        pytest.skip("pinned IL blanks not downloaded")
    renamed = [tmp_path / f"whatever the user called it {n}.pdf" for n in range(len(files))]
    for target, source in zip(renamed, files):
        target.write_bytes(source.read_bytes())
    values = {"filing_status": reviewed_print.entry_states.fields("IL IL-1040")[0].choices[0],
              "federal_agi": "50000", "use_tax": "0", "reviewed": "1"}
    draft = web_filing.filing_copy("state", json.dumps({"form": "IL IL-1040", "values": values}), blanks=[str(p) for p in renamed])
    assert draft["digest"] and "by hand" in draft["message"]


def test_the_sample_return_still_makes_a_draft():
    """The browser test and the docs use this file, so it must stay a valid return."""
    from taxora import individual_filing

    q = json.loads((ROOT / "examples" / "1040-filing-2025-synthetic.json").read_text(encoding="utf-8"))
    assert individual_filing.compute(q)["34"]
