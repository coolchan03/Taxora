"""Printing: the desktop Workspace.print_set onto the official blank forms the build carries (SHA-256 checked)."""
from pathlib import Path

from taxora import form_library, form_screens
from taxora_web import method
from web_clients import FORMS, _current, ws

OUT = Path("/tmp/out")


@method
def print_choices():
    _current()
    w = ws()
    forms = [f for f in form_screens.available_forms() if w.values(f) or w.print_instances(f)]
    required = form_library.required(2025)
    return {"primary": w.primary_form(), "forms": [{"form": f, "title": form_screens.TITLES[f], "file": required[f]["file"]}
                                                  for f in forms if f in required]}


@method
def print_return(forms, copy):
    _current()
    OUT.mkdir(parents=True, exist_ok=True)
    pdf, manifest = ws().print_set(forms, copy=copy)
    target = OUT / "return.pdf"
    target.write_bytes(pdf)
    return {"path": str(target), "manifest": manifest}
