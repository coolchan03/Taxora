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
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from taxora import field_map_generated as maps
from taxora.field_map import FieldMapError
from taxora.individual_payroll import WorkpaperError, guided


class Rows(str):
    """Text for one field whose box is printed as several ruled rows: each line is drawn on its own row, blank lines included."""


def fill_form(form, year, template, values, *, allow_unreviewed=False):
    path = Path(template)
    try:
        data = path.read_bytes()
    except OSError:
        raise guided("Form " + str(form), "Official PDF",
            f"The official form {path.name} is not in the reference folder.",
            "Put the official IRS PDF for this form and year in the reference folder.") from None
    if sha256(data).hexdigest() != maps.pdf_sha256(form, year):
        raise guided("Form " + str(form), "Official PDF",
            f"{path.name} does not match its pinned SHA-256.",
            "Replace the file with the official PDF whose SHA-256 is pinned.")
    by_page = {}
    boxes = {}
    seen = set()
    for (page, line), text in values.items():
        if (page, line) in seen:
            raise guided("Form " + str(form), f"Page {page} line {line}",
                f"Line {line} on page {page} was given twice.",
                "Give each page and line only once in the values.")
        seen.add((page, line))
        if not isinstance(text, str):
            raise guided("Form " + str(form), f"Page {page} line {line}",
                f"Line {line} on page {page}: the value must be text.",
                "Pass the line value as text.")
        try:
            field = maps.field_for(form, year, page, line, allow_unreviewed=allow_unreviewed)
        except FieldMapError as exc:
            raise guided("Form " + str(form), f"Page {page} line {line}",
                str(exc),
                "Use a page and line that has a reviewed field map for this form and year.") from None
        if maps.field_type(form, year, field) == "/Btn":
            if text not in ("X", ""):
                raise guided("Form " + str(form), f"Page {page} line {line}",
                    f"Line {line} on page {page} is a check box: use X to check it.",
                    "Pass X to check the box or an empty string to leave it blank.")
            if text == "X":
                boxes.setdefault(page, set()).add(field)
            continue
        by_page.setdefault(page, {})[field] = text   # fully qualified name: leaf names repeat in some IRS PDFs (Form 8825 f1_99[0])
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    writer.append(reader)
    for page_no in boxes:
        if page_no < 1 or page_no > len(writer.pages):
            raise guided("Form " + str(form), f"Page {page_no}",
                f"Page {page_no} is not in {path.name}.",
                "Use a page number that exists in the form PDF.")
        by_page.setdefault(page_no, {})
    for page_no, fields in by_page.items():
        if page_no < 1 or page_no > len(writer.pages):
            raise guided("Form " + str(form), f"Page {page_no}",
                f"Page {page_no} is not in {path.name}.",
                "Use a page number that exists in the form PDF.")
        page = writer.pages[page_no - 1]
        _draw_checks(writer, page, boxes.get(page_no, ()), form, path.name)
        ruled = {name: text for name, text in fields.items() if isinstance(text, Rows)}
        _draw_rows(writer, page, ruled)
        fields = {name: text for name, text in fields.items() if name not in ruled}
        _fit_lengths(page, page_no, fields, form)
        writer.update_page_form_field_values(page, {k: v for k, v in fields.items() if v != ""},
                                             auto_regenerate=False, flatten=True)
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


def _fit_lengths(page, page_no, fields, form):
    """Drop the dashes of a number whose box holds only its digits. Refuse other text that would be cut off."""
    for annot in page.get("/Annots", []):
        widget = annot.get_object()
        name = _qualified(widget)
        text, most = fields.get(name), widget.get("/MaxLen", widget.get("/Parent", {}).get("/MaxLen"))
        if not text or not most or len(text) <= most:
            continue
        digits = text.replace("-", "").replace(" ", "")
        if len(digits) > most or not digits.isdigit():
            raise guided("Form " + str(form), f"Page {page_no}", f"A box on page {page_no} holds {most} characters, and {len(text)} were given.",
                         "Shorten the entry.")
        fields[name] = digits


def _draw_rows(writer, page, texts, size=9):
    """Draw each line of each text on its own printed row of the field, in the forms' own dark blue bold."""
    if not texts:
        return
    drawn = []
    for annot in page.get("/Annots", []):
        widget = annot.get_object()
        text = texts.get(_qualified(widget))
        if text is None:
            continue
        x0, y0, x1, y1 = (float(v) for v in widget["/Rect"])
        lines = text.split("\n")
        pitch = abs(y1 - y0) / len(lines)
        drawn += [f"1 0 0 1 {min(x0, x1) + 2:.2f} {max(y0, y1) - pitch * (n + 1) + 2.5:.2f} Tm <{line.encode('cp1252', 'replace').hex()}> Tj"
                  for n, line in enumerate(lines) if line]
    resources = page["/Resources"].get_object()
    fonts = resources.setdefault(NameObject("/Font"), DictionaryObject()).get_object()
    fonts[NameObject("/TxRows")] = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica-Bold"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
    _append(writer, page, f"q 0 0 0.502 rg BT /TxRows {size} Tf " + " ".join(drawn) + " ET Q")


def _append(writer, page, commands):
    """Add drawing commands after the page's own content."""
    extra = DecodedStreamObject()
    extra.set_data(commands.encode("ascii"))
    ref = writer._add_object(extra)
    contents = page.get("/Contents")
    kids = ArrayObject()
    if contents is not None:
        resolved = contents.get_object()
        kids.extend(resolved if isinstance(resolved, ArrayObject) else [contents])
    kids.append(ref)
    page[NameObject("/Contents")] = kids


def _draw_checks(writer, page, names, form="", source=""):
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
        raise guided("Form " + str(form), "Check boxes",
            "A mapped check box is not on its page.",
            "Correct the field map so each check box name is on the page it is listed for.")
    _append(writer, page, "q 0 G 1.2 w " + " ".join(strokes) + " Q")
