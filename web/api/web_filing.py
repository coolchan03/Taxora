"""Drafts and approved filing copies in the browser: taxora.filing_copy with the browser's files."""
import json
import shutil
import sys
from pathlib import Path

from taxora_web import method

from taxora import filing_copy as engine, individual_entry, individual_filing_form as form1040
from taxora.reference_files import reference_path

OUT = Path("/tmp/out")


def _provide_blanks():
    """In the browser the official PDFs arrive as downloads; put them where the engine looks."""
    if sys.platform != "emscripten":
        return
    for year in ("2025", "2026"):
        target = reference_path("federal", "irs", year)
        target.mkdir(parents=True, exist_ok=True)
        for pdf in Path(f"/tmp/forms{year}").glob("*.pdf"):
            shutil.copyfile(pdf, target / pdf.name)


@method
def filing_copy(form, text, reviewer="", digest="", blanks=()):
    """A stamped draft, or with `reviewer` and the draft's `digest` the copy to mail."""
    OUT.mkdir(parents=True, exist_ok=True)
    _provide_blanks()
    source = OUT / "filing.json"
    source.write_text(text, encoding="utf-8")
    return engine.make(form, source, OUT / "filing.pdf", reviewer=reviewer, digest=digest, blanks=blanks)


@method
def filing_form():
    """The questions for a Form 1040 filing copy, as data for the screen to draw."""
    return form1040.screens()


@method
def filing_form_load(text):
    """Typed answers for a saved Form 1040 return file."""
    try:
        q = json.loads(text)
    except ValueError:
        raise ValueError("The return file is not valid JSON.") from None
    return form1040.from_return(q)


@method
def filing_form_text(values):
    """The return file for the typed answers."""
    return json.dumps(form1040.to_return(values), indent=2, ensure_ascii=False)


@method
def individual_entry_fields():
    return {"sections": individual_entry.SECTIONS}


@method
def individual_entry_build(values):
    """The 1040 return file for what was typed on the fill-in form."""
    return json.dumps(individual_entry.build(values), indent=2)
