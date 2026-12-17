"""Fill an official 2025 IRS fillable PDF from line values, using the generated field maps.

fill_form(form, year, template, values) reads the official PDF at `template`, refuses it unless its SHA-256 matches the pin
recorded in data/pdf_field_maps/<form>-<year>.json, and writes each value into the field that
taxora.field_map_generated maps for that (page, line). Lines on pages that were not visually checked are refused unless the
caller passes allow_unreviewed=True. Values are text only; amounts must be formatted by the caller. Every page of the template
is kept; filled pages are flattened and their widgets removed so the copy is static, matching taxora/form1065_pdf.py.
Refused (WorkpaperError): a template whose hash differs from the pin, an unmapped or unreviewed line, a non-text value, a
line given twice. Fields are addressed by fully qualified name, never by leaf name (Form 8825 has two f1_99[0]). Nothing is filled for fields printed "Reserved for future use"; callers must not supply those lines.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject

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
        by_page.setdefault(page, {})[field] = text   # fully qualified name: leaf names repeat in some IRS PDFs (Form 8825 f1_99[0])
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    writer.append(reader)
    for page_no, fields in by_page.items():
        if page_no < 1 or page_no > len(writer.pages):
            raise WorkpaperError(f"Page {page_no} is not in {path.name}.")
        page = writer.pages[page_no - 1]
        writer.update_page_form_field_values(page, {k: v for k, v in fields.items() if v != ""},
                                             auto_regenerate=False, flatten=True)
        page[NameObject("/Annots")] = ArrayObject(
            a for a in page.get("/Annots", []) if a.get_object().get("/Subtype") != "/Widget")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
