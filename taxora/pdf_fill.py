"""Fill an official 2025 IRS fillable PDF from line values, using the generated field maps.

fill_form(form, year, template, values) reads the official PDF at `template`, refuses it unless its SHA-256 matches the pin
recorded in data/pdf_field_maps/<form>-<year>.json, and writes each value into the field that
taxora.field_map_generated maps for that (page, line). Lines on pages that were not visually checked are refused unless the
caller passes allow_unreviewed=True. Values are text only; amounts must be formatted by the caller. Every page of the template
is kept; filled pages are flattened and their widgets removed so the copy is static, matching taxora/form1065_pdf.py.
Check boxes: a mapped check box takes the text "X" (checked) or "" (left clear); any other value is refused. A checked box is drawn
as two crossing strokes inside the widget rectangle, so the copy needs no font and the printed box stays official.
Refused (WorkpaperError): a template whose hash differs from the pin, an unmapped or unreviewed line, a non-text value, a
line given twice. Fields are addressed by fully qualified name, never by leaf name (Form 8825 has two f1_99[0]). Nothing is filled for fields printed "Reserved for future use"; callers must not supply those lines.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject

from taxora import field_map_generated as maps
from taxora.field_map import FieldMapError
from taxora.individual_payroll import WorkpaperError


def fill_form(form, year, template, values, *, allow_unreviewed=False):
    path = Path(template)
    try:
        data = path.read_bytes()
    except OSError:
        raise WorkpaperError(f"The official form {path.name} is not in the reference folder.") from None
    if sha256(data).hexdigest() != maps.pdf_sha256(form, year):
        raise WorkpaperError(f"{path.name} does not match its pinned SHA-256.")
    by_page = {}
    boxes = {}
    seen = set()
    for (page, line), text in values.items():
        if (page, line) in seen:
            raise WorkpaperError(f"Line {line} on page {page} was given twice.")
        seen.add((page, line))
        if not isinstance(text, str):
            raise WorkpaperError(f"Line {line} on page {page}: the value must be text.")
        try:
            field = maps.field_for(form, year, page, line, allow_unreviewed=allow_unreviewed)
        except FieldMapError as exc:
            raise WorkpaperError(str(exc)) from None
        if maps.field_type(form, year, field) == "/Btn":
            if text not in ("X", ""):
                raise WorkpaperError(f"Line {line} on page {page} is a check box: use X to check it.")
            if text == "X":
                boxes.setdefault(page, set()).add(field)
            continue
        by_page.setdefault(page, {})[field] = text   # fully qualified name: leaf names repeat in some IRS PDFs (Form 8825 f1_99[0])
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    writer.append(reader)
    for page_no in boxes:
        if page_no < 1 or page_no > len(writer.pages):
            raise WorkpaperError(f"Page {page_no} is not in {path.name}.")
        by_page.setdefault(page_no, {})
    for page_no, fields in by_page.items():
        if page_no < 1 or page_no > len(writer.pages):
            raise WorkpaperError(f"Page {page_no} is not in {path.name}.")
        page = writer.pages[page_no - 1]
        writer.update_page_form_field_values(page, {k: v for k, v in fields.items() if v != ""},
                                             auto_regenerate=False, flatten=True)
        _draw_checks(writer, page, boxes.get(page_no, ()))
        page[NameObject("/Annots")] = ArrayObject(
            a for a in page.get("/Annots", []) if a.get_object().get("/Subtype") != "/Widget")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _qualified(widget):
    parts = []
    node = widget
    while node is not None:
        node = node.get_object()
        if node.get("/T") is not None:
            parts.append(str(node["/T"]))
        node = node.get("/Parent")
    return ".".join(reversed(parts))


def _draw_checks(writer, page, names):
    """Draw an X across each named check box widget, in the page content (no font needed)."""
    if not names:
        return
    strokes = []
    found = set()
    for annot in page.get("/Annots", []):
        widget = annot.get_object()
        base = _qualified(widget)
        states = [k[1:] for k in (widget.get("/AP", {}).get("/N", {}) or {}) if k != "/Off"]
        name = next((n for n in names if n == base or (n.startswith(base + "#") and n.split("#", 1)[1] in states)), None)
        if name is not None:
            x0, y0, x1, y1 = (float(v) for v in widget["/Rect"])
            x0, x1 = sorted((x0, x1))
            y0, y1 = sorted((y0, y1))
            pad = 1.5
            strokes.append(f"{x0 + pad:.2f} {y0 + pad:.2f} m {x1 - pad:.2f} {y1 - pad:.2f} l "
                           f"{x0 + pad:.2f} {y1 - pad:.2f} m {x1 - pad:.2f} {y0 + pad:.2f} l S")
            found.add(name)
    if found != set(names):
        raise WorkpaperError("A mapped check box is not on its page.")
    extra = DecodedStreamObject()
    extra.set_data(("q 0 G 1.2 w " + " ".join(strokes) + " Q").encode("ascii"))
    ref = writer._add_object(extra)
    contents = page.get("/Contents")
    kids = ArrayObject()
    if contents is not None:
        resolved = contents.get_object()
        kids.extend(resolved if isinstance(resolved, ArrayObject) else [contents])
    kids.append(ref)
    page[NameObject("/Contents")] = kids
