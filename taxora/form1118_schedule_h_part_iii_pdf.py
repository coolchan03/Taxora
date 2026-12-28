"""Fill the pinned 2025 Form 1118 Schedule H Part III page."""
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from .reference_files import reference_path
from .source_registry import require_verified
from .diagnostics import refuse

FORM_NAME = "f1118--2025.pdf"
PIN = "3d013b2727273854fb2888092a4c4f694f7ed9596eb861539be0474510804e00"


def _amount(value):
    return "" if not value else f"{value:.2f}"


def append_pdf(writer, calculation):
    """Append the official Schedule H Part III page with reviewed allocations."""
    source = require_verified("f1118", 2025)
    if source.sha256 != PIN:
        raise refuse(FORM_NAME, 'n/a', "Unexpected IRS Form 1118 source registry pin.", "Unexpected IRS Form 1118 source registry pin.")
    raw = reference_path("federal", "irs", "2025", FORM_NAME).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise refuse(FORM_NAME, 'n/a', "The IRS Form 1118 PDF does not match its pinned SHA-256.", "The IRS Form 1118 PDF does not match its pinned SHA-256.")
    if (type(calculation) is not dict or calculation.get("tax_year") != 2025
            or type(calculation.get("claims")) is not list
            or type(calculation.get("deductions_by_group")) is not dict):
        raise refuse(FORM_NAME, 'n/a', "Schedule H Part III needs a computed reviewed 2025 workpaper.", "Schedule H Part III needs a computed reviewed 2025 workpaper.")

    groups = calculation["deductions_by_group"]
    statutory = sorted(code for code in groups if code != "US")
    if len(statutory) > 5 or "US" not in groups:
        raise refuse(FORM_NAME, 'n/a', "Schedule H Part III supports up to five categories and the U.S. residual.", "Schedule H Part III supports up to five categories and the U.S. residual.")
    form_lines = calculation["form_lines"]
    line1 = form_lines["1"]
    line1_columns = (line1["officers_compensation"], 0, 0,
                     line1["product_liability_damages"], 0)
    line1_total = sum(line1_columns)
    values = {f"f12_{index}[0]": _amount(amount)
              for index, amount in enumerate((*line1_columns, 0, line1_total), 1)}

    def set_group_rows(first_start, group):
        # Rows (1) and (2) carry the section 245A and other amounts. Row (3)
        # is the per-column sum; columns (f) and (g) are totals columns only.
        first = (group["section_245a"], 0, 0, 0, 0, group["section_245a"], 0)
        second = (group["other_officers_compensation"], 0, 0,
                  group["other_product_liability_damages"], 0, 0, group["other_total"])
        third = (first[0] + second[0], 0, 0, second[3], 0, 0, 0)
        for row_offset, row in enumerate((first, second, third)):
            values.update({f"f12_{first_start + row_offset * 7 + offset}[0]": _amount(value)
                           for offset, value in enumerate(row)})

    for index in range(5):
        code_start = 8 + 22 * index
        row1 = 9 + 22 * index
        if index < len(statutory):
            code = statutory[index]
            values[f"f12_{code_start}[0]"] = code
            detail = form_lines["2"][code]
        else:
            detail = form_lines["2"]["US"]
        set_group_rows(row1, detail)
    set_group_rows(118, form_lines["2"]["US"])
    values["f12_139[0]"] = _amount(form_lines["3_section_245a"])

    temp = PdfWriter(clone_from=PdfReader(BytesIO(raw)))
    page = temp.pages[11]
    resources = page["/Resources"].get_object()
    fonts = resources["/Font"].get_object()
    fonts[NameObject("/F1")] = temp._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))
    mark = DecodedStreamObject()
    mark.set_data(b"BT /F1 8 Tf 0.5 g 36 40 Td (DRAFT - NOT FOR FILING - SCHEDULE H PART III) Tj ET")
    page[NameObject("/Contents")] = ArrayObject(
        [*page["/Contents"], temp._add_object(mark)])
    temp.update_page_form_field_values(page, values, auto_regenerate=False, flatten=True)
    page[NameObject("/Annots")] = ArrayObject(
        annotation for annotation in page.get("/Annots", [])
        if annotation.get_object().get("/Subtype") != "/Widget")
    output = BytesIO()
    temp.write(output)
    writer.add_page(PdfReader(BytesIO(output.getvalue())).pages[11])
