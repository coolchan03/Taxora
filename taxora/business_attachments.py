"""Official 2025 Forms 4562 and 4797 filled from the reviewed entries a business return already holds.

`corporate_4562` and `corporate_4797` figure each box by its number on the official form (f1_20 is
`{20: ...}`). The print set names boxes by the field map's keys, so this module only translates.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from . import corporate_4562, corporate_4797, form4562_pdf
from .diagnostics import refuse

MAPS = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"


@lru_cache(maxsize=None)
def _keys(form):
    """{(page, box number): map key} for a 2025 form's text boxes."""
    out = {}
    mapped = json.loads((MAPS / f"{form}-2025.json").read_text(encoding="utf-8"))["mapped"]
    for name, field in mapped.items():
        found = re.search(r"\.f(\d)_(\d+)\[0\]$", field)
        if found:
            out[int(found[1]), int(found[2])] = name.split(":", 1)[1]
    return out


def _translate(form, pages):
    keys, out = _keys(form), {}
    for page, values in pages.items():
        for number, value in values.items():
            if (page, number) not in keys:
                raise refuse(f"Form {form}", f"page {page}", f"Box {number} on page {page} has no checked position.",
                             f"Prepare Form {form} by hand.")
            out[page, keys[page, number]] = str(value)
    return out


def form4562(source, extras, header, activity):
    """Form 4562 values from the equipment list and the Part VI or Section C entries; {} without either."""
    out = {}
    if extras:
        out.update(form4562_pdf.form_values(part_vi=extras.get("part_vi"), section_c=extras.get("section_c")))
    if source is not None:
        fields, total, _ = corporate_4562.prepare(source)
        out.update(_translate("4562", {1: fields, 2: {2: total}}))
    if out and header:
        out.update(_translate("4562", {1: {1: header["name"], 2: activity, 3: header["ein"]}}))
    return out


def form4797(source, header, *, pass_through=False):
    """Form 4797 values from the reviewed equipment sales; {} without any."""
    if source is None:
        return {}
    sales = corporate_4797.compute(source, pass_through=pass_through)
    first = {1: header["name"], 2: header["ein"]} if header else {}
    return _translate("4797", {1: {**first, **sales.first}, 2: sales.second})


def statement_rows(sources):
    """[(title, [(text, amount)])]: section 179 property that doesn't fit Form 4562 line 6."""
    source = (sources or {}).get("form_4562")
    rows = corporate_4562.prepare(source)[2] if source is not None else []
    if len(rows) <= 2:
        return []
    return [("Form 4562, line 6 - property, cost, elected cost",
             [(f"{name}, cost {cost:,.2f}", f"{elected:,.2f}") for name, cost, elected in rows])]
