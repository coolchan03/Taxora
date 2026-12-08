"""DRAFT overlay of printed Form 1040 (2025) values onto the official 2025 PDF.

Each printed line's amount goes into the form's own fillable field whose box sits on the same
row as that line's printed label. Positions come from the PDF itself: the label text and widget
rectangles are read with pypdf. A line whose label does not map to exactly one amount box is
refused (never placed by guess). The output is marked DRAFT - NOT FOR FILING.

Covers the amount boxes of page 1 (lines 1a-11a etc.) as mapped by label position. Other pages
are not mapped here. The layout is the official form; values are review-only.
"""
import re
from io import BytesIO

import pypdf
from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject

from taxora.money import money, amount
from taxora.diagnostics import DiagnosticError, make

LABEL = re.compile(r"\d{1,2}[a-z]?\Z")
DRAFT_TEXT = "DRAFT - NOT FOR FILING"


class LayoutError(DiagnosticError):
    pass


def _refused(line, message, fix):
    raise LayoutError(make("blocker", "Form 1040", line, message, fix))


def _label_positions(page):
    rows = []

    def visitor(text, cm, tm, font, size):
        if text.strip():
            rows.append((float(cm[4] + tm[4]), float(cm[5] + tm[5]), text.strip()))

    page.extract_text(visitor_text=visitor)
    return [(x, y, t) for x, y, t in rows if LABEL.match(t) and 480 < x < 500]


def _amount_boxes(page):
    boxes = []
    for annot in page.get("/Annots", []):
        a = annot.get_object()
        if a.get("/Subtype") != "/Widget":
            continue
        parent = a.get("/Parent")
        ft = a.get("/FT") or (parent.get_object().get("/FT") if parent else None)
        if ft != "/Tx":
            continue
        name = str(a.get("/T") or parent.get_object().get("/T"))
        rect = [float(v) for v in a["/Rect"]]
        boxes.append((name, rect))
    return boxes


def placements(page):
    """Map each printed line id on this page to its single amount box, by label position."""
    boxes = _amount_boxes(page)
    out = {}
    for x, y, line in _label_positions(page):
        hits = [(n, r) for n, r in boxes if r[0] > x and r[1] <= y <= r[3]]
        if len(hits) == 1:
            if line in out:
                _refused(line, f"Line {line} has two labels on this page.",
                         "Use a verified Form 1040 PDF page with one printed label for the line.")
            out[line] = (hits[0][0], hits[0][1], y)
    return out


def fill_draft(pdf_bytes, values, page_index=0):
    """Return PDF bytes with DRAFT values placed in the line boxes of one page."""
    reader = pypdf.PdfReader(BytesIO(pdf_bytes))
    page = reader.pages[page_index]
    places = placements(page)
    field_values = {}
    for line, raw in values.items():
        if line not in places:
            _refused(line, f"Line {line} has no single amount box on this page.",
                     "Use a verified PDF field mapping before placing this value.")
        value = amount(money(raw))
        field_values[places[line][0]] = value
    writer = pypdf.PdfWriter(clone_from=reader)
    writer.update_page_form_field_values(writer.pages[page_index], field_values, auto_regenerate=False)
    writer.set_need_appearances_writer(True)
    _add_draft_banner(writer, writer.pages[page_index])
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _add_draft_banner(writer, page):
    """Add a visible DRAFT banner as a FreeText annotation across the top margin of the page."""
    box = [float(v) for v in page.mediabox]
    rect = [box[0] + 36, box[3] - 30, box[2] - 36, box[3] - 8]
    annot = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/FreeText"),
        NameObject("/Rect"): ArrayObject([FloatObject(v) for v in rect]),
        NameObject("/Contents"): TextStringObject(DRAFT_TEXT),
        NameObject("/DA"): TextStringObject("/Helv 12 Tf 0.8 0 0 rg"),
        NameObject("/F"): NumberObject(4),
    })
    page[NameObject("/Annots")] = ArrayObject(list(page.get("/Annots", [])) + [writer._add_object(annot)])

