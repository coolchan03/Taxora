"""Live preview of a return's form pages: the official blank filled with what is entered now, held in memory only.

A preview is a draft. It records no print in the audit log, saves nothing and writes no file. When the form cannot be filled
(an entry problem, a missing or different blank PDF) the caller gets the reason as a PreviewError, never an older page.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from taxora import field_map_generated, form_library, form_screens


class PreviewError(DiagnosticError):
    """The preview cannot be drawn; the text says why and what to do."""
    default_form = 'Live preview'
    default_fix = 'Import the official blank PDF named in the message into the form library, then retry.'


@dataclass(frozen=True)
class Job:
    """What one drawing needs, copied from the workspace so it can be drawn away from the window's thread."""
    form: str
    year: int
    library: Path
    values: tuple            # ((page, line), text) pairs of the chosen sheet
    sheet: int
    sheets: int


def forms(ws):
    """(form, title) of every form with something to show, in form order."""
    return [(i["form"], i["title"]) for i in ws.forms() if i["entered"]]


def job(ws, form, sheet=0) -> Job:
    if form not in form_screens.TITLES:
        raise PreviewError(f"There is no form {form!r}.")
    title = form_screens.TITLES[form]
    problems = [d for d in ws.diagnostics() if getattr(d.target, "screen", form) == form]
    if problems:
        more = f" ({len(problems)} problems on this form.)" if len(problems) > 1 else ""
        raise PreviewError(f"{title} cannot be drawn until this is fixed: {problems[0].text()}{more}")
    sheets = ws.sheets(form)
    if not sheets:
        raise PreviewError(f"Nothing is entered on {title} yet.")
    sheet = max(0, min(sheet, len(sheets) - 1))
    return Job(form, ws.year, Path(ws.library_dir), tuple(sheets[sheet].items()), sheet, len(sheets))


def fill(j: Job) -> bytes:
    """The filled PDF of one sheet. Refuses a blank that is missing or is not the pinned revision."""
    from taxora.individual_payroll import WorkpaperError
    from taxora.pdf_fill import fill_form
    path = template(j.library, j.form, j.year)
    try:
        return fill_form(j.form, j.year, path, dict(j.values))
    except WorkpaperError as exc:
        raise PreviewError(f"{form_screens.TITLES[j.form]} cannot be drawn: {exc}") from None


def template(library, form, year):
    for name in (f"f{form}--{year}.pdf", f"f{form}-{year}.pdf"):
        if (Path(library) / name).is_file():
            return Path(library) / name
    required = form_library.required(year)
    raise PreviewError(f"The blank official PDF for {form_screens.TITLES[form]} is not in the form library"
                       + (f" ({required[form]['file']})" if form in required else "") + ". Import or download the library in Settings.")


def page_image(pdf: bytes, page: int, scale: float):
    """(PIL image, page count) of one page, marked as a draft."""
    import pypdfium2
    from PIL import Image, ImageDraw, ImageFont
    doc = pypdfium2.PdfDocument(pdf)
    try:
        count = len(doc)
        page = max(0, min(page, count - 1))
        image = doc[page].render(scale=scale).to_pil().convert("RGBA")
    finally:
        doc.close()
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.text((image.width / 2, image.height / 2), "DRAFT", anchor="mm", fill=(146, 64, 14, 46),
              font=ImageFont.load_default(size=max(24, image.width // 5)))
    layer = layer.rotate(35, center=(image.width / 2, image.height / 2))
    return Image.alpha_composite(image, layer).convert("RGB"), count


@lru_cache(maxsize=32)
def _boxes(path, form, year):
    """{field name: (page index, left, top, right, bottom)} in fractions of the page, from the blank's own widgets."""
    from pypdf import PdfReader
    out = {}
    for number, page in enumerate(PdfReader(path).pages):
        x0, y0, x1, y1 = (float(v) for v in page.mediabox)
        for ref in page.get("/Annots") or ():
            note = ref.get_object()
            names, node = [], note
            while node is not None:
                if node.get("/T") is not None:
                    names.append(str(node["/T"]))
                node = node["/Parent"].get_object() if "/Parent" in node else None
            if names and "/Rect" in note:
                a, b, c, d = (float(v) for v in note["/Rect"])
                out[".".join(reversed(names))] = (number, (min(a, c) - x0) / (x1 - x0), (y1 - max(b, d)) / (y1 - y0),
                                                  (max(a, c) - x0) / (x1 - x0), (y1 - min(b, d)) / (y1 - y0))
    return out


def line_box(library, form, year, page, line):
    """Where a line prints, or None when the form has no reviewed map for it."""
    try:
        name = field_map_generated.field_for(form, year, page, line)
        return _boxes(str(template(library, form, year)), form, year).get(name)
    except ValueError:
        return None


_FORMS = {"Form 1040": "1040", "Schedule 1": "1040s1", "Schedule C": "1040sc", "Schedule D": "1040sd", "Schedule E": "1040se",
          "Form 4562": "4562"}


def entry_target(key, row, part, result):
    """(form, sheet, page or None, line) that a grid entry prints on, or None when no map says."""
    if key == "rentals":
        column, sheet = row % 3, row // 3
        fixed = {"address": f"w{3 + column}", "type": f"w{6 + 3 * column}", "days": f"w{7 + 3 * column}", "personal": f"w{8 + 3 * column}"}
        if part.id in fixed:
            return "1040se", sheet, 1, fixed[part.id]
        if part.id.isdigit() and 3 <= int(part.id) <= 22:
            k = int(part.id)
            first = {19: 49, 20: 51, 21: 53, 22: 55}.get(k, 16 + 2 * (k - 3))
            return "1040se", sheet, 1, part.id if column == 0 else f"w{first + column - 1}"
        return None
    if key == "dependents":
        first = {"first": 31, "last": 35, "ssn": 39, "relationship": 43}.get(part.id)
        return ("1040", 0, 1, f"w{first + row}") if first and row < 4 else None
    routed = result.values
    if key == "items":
        filled = (result.limitations.get("item_allocation") or {}).get("trace", ())
        line = next((t["to"].split(" ", 1) for t in filled if t.get("row") == row and t["jurisdiction"] == "Federal"), None)
        return (line[0], 0, None, line[1]) if line and tuple(line) in routed else None
    for name, form in _FORMS.items():
        match = re.search(name + r" line ((?:\d+[a-z]?)(?: or \d+[a-z]?)*)", getattr(part, "to", ""))
        for line in (match.group(1).split(" or ") if match else ()):
            if (form, line) in routed:
                return form, 0, None, line
    return None


__all__ = ["Job", "PreviewError", "entry_target", "fill", "forms", "job", "line_box", "page_image", "template"]
