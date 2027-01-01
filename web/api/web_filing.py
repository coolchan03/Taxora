"""Drafts and approved filing copies in the browser: taxora.filing_copy with the browser's files."""
import json
import shutil
import sys
from pathlib import Path

from taxora_web import method

from taxora import filing_copy as engine
from taxora import individual_entry
from taxora.reference_files import reference_path

OUT = Path("/tmp/out")


def _provide_blanks():
    """In the browser the official PDFs arrive as downloads; put them where the engine looks."""
    if sys.platform != "emscripten":
        return
    source = Path("/tmp/forms2025")
    target = reference_path("federal", "irs", "2025")
    target.mkdir(parents=True, exist_ok=True)
    for pdf in source.glob("*.pdf"):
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
def individual_entry_fields():
    return {"sections": individual_entry.SECTIONS}


@method
def individual_entry_build(values):
    """The 1040 return file for what was typed on the fill-in form."""
    return json.dumps(individual_entry.build(values), indent=2)
