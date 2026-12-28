"""Fill 2025 Form 1118 Schedule H Part II from the reviewed allocation workpaper."""
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject,
                           IndirectObject, NameObject, StreamObject)

from .reference_files import reference_path
from .source_registry import require_verified
from .diagnostics import refuse

FORM_NAME = "f1118--2025.pdf"
PIN = "3d013b2727273854fb2888092a4c4f694f7ed9596eb861539be0474510804e00"


def _amount(value):
    return "" if not value else f"{value:.2f}"


def _line_values(row):
    return [row.get("assets_nonfinancial", 0), row.get("assets_financial", 0),
            row.get("interest_nonfinancial", 0), row.get("interest_financial", 0),
            row.get("stewardship", 0), row.get("industrial_investor_damages", 0),
            row.get("other_asset_based", 0), row.get("total_expenses", 0)]


def append_pdf(writer, identity, calculation):
    """Append the pinned Schedule H page with computed interest and asset deductions."""
    source = require_verified("f1118", 2025)
    if source.sha256 != PIN:
        raise refuse(FORM_NAME, 'n/a', "Unexpected IRS Form 1118 source registry pin.", "Unexpected IRS Form 1118 source registry pin.")
    raw = reference_path("federal", "irs", "2025", FORM_NAME).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise refuse(FORM_NAME, 'n/a', "The IRS Form 1118 PDF does not match its pinned SHA-256.", "The IRS Form 1118 PDF does not match its pinned SHA-256.")
    if (type(identity) is not dict or type(identity.get("name")) is not str
            or not identity["name"].strip() or type(identity.get("ein")) is not str):
        raise refuse(FORM_NAME, 'n/a', "Schedule H needs the reviewed organization name and EIN.", "Schedule H needs the reviewed organization name and EIN.")
    if (type(calculation) is not dict or calculation.get("tax_year") != 2025
            or type(calculation.get("groups")) is not list
            or type(calculation.get("form_lines")) is not dict):
        raise refuse(FORM_NAME, 'n/a', "Schedule H needs a computed reviewed 2025 Part II workpaper.", "Schedule H needs a computed reviewed 2025 Part II workpaper.")

    temp = PdfWriter(clone_from=PdfReader(BytesIO(raw)))
    page = temp.pages[10]
    values = {"c11_1[0]": "/1" if calculation["asset_value_method"] == "tax_book" else "/Off",
              "c11_1[1]": "/2" if calculation["asset_value_method"] == "alternative_tax_book" else "/Off"}
    line_ids = {"1a": 1, "1b": 9, "1c": 17, "1d": 25, "2": 33}
    for line, start in line_ids.items():
        fields = _line_values(calculation["form_lines"][line])
        values.update({f"f11_{start + offset}[0]": _amount(value)
                       for offset, value in enumerate(fields)})

    statutory = [row for row in calculation["groups"] if row["code"] != "US"]
    if len(statutory) > 5:
        raise refuse(FORM_NAME, 'n/a', "Schedule H supports up to five statutory grouping rows plus U.S. source residual.", "Schedule H supports up to five statutory grouping rows plus U.S. source residual.")
    residual = [row for row in calculation["groups"] if row["code"] == "US"]
    if len(residual) != 1:
        raise refuse(FORM_NAME, 'n/a', "Schedule H needs exactly one U.S. source residual row.", "Schedule H needs exactly one U.S. source residual row.")

    def add_group(row, index, *, residual_group=False):
        code_field = 41 + 25 * index
        row_start = 42 + 25 * index
        if not residual_group:
            values[f"f11_{code_field}[0]"] = row["code"]
        amounts_245a = [row["assets_nonfinancial_245a"], row["assets_financial_245a"],
                        row["interest_nonfinancial_245a"] + row["interest_nonfinancial_related_party_245a"],
                        row["interest_financial_245a"] + row["interest_financial_related_party_245a"],
                        row["stewardship_245a"], row["industrial_investor_damages_245a"],
                        row["other_asset_based_245a"], row["section_245a_deductions"]]
        amounts_other = [row["assets_nonfinancial_other"], row["assets_financial_other"],
                         row["interest_nonfinancial_other"] + row["interest_nonfinancial_related_party_other"],
                         row["interest_financial_other"] + row["interest_financial_related_party_other"],
                         row["stewardship_other"], row["industrial_investor_damages_other"],
                         row["other_asset_based_other"],
                         row["other_non245a_deductions"] + row["direct_interest_non245a"]]
        amounts_total = [row["assets_nonfinancial"], row["assets_financial"],
                         row["interest_nonfinancial"], row["interest_financial"],
                         row["stewardship"], row["industrial_investor_damages"],
                         row["other_asset_based"], sum((row[key] for key in (
                             "interest_nonfinancial", "interest_financial", "stewardship",
                             "industrial_investor_damages", "other_asset_based")), 0)]
        for row_offset, row_values in enumerate((amounts_245a, amounts_other, amounts_total)):
            for column, amount in enumerate(row_values):
                values[f"f11_{row_start + row_offset * 8 + column}[0]"] = _amount(amount)

    for index, row in enumerate(statutory):
        add_group(row, index)
    add_group(residual[0], 5, residual_group=True)
    values["f11_191[0]"] = _amount(calculation["section_245a_deductions"])

    resources = page["/Resources"].get_object()
    fonts = resources["/Font"].get_object()
    fonts[NameObject("/F1")] = temp._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))
    mark = DecodedStreamObject()
    mark.set_data(b"BT /F1 8 Tf 0.5 g 36 40 Td (DRAFT - NOT FOR FILING - SCHEDULE H PART II) Tj ET")
    contents = page["/Contents"].get_object()
    existing_contents = list(contents) if isinstance(contents, ArrayObject) else [page["/Contents"]]
    page[NameObject("/Contents")] = ArrayObject([*existing_contents, temp._add_object(mark)])
    temp.update_page_form_field_values(page, values, auto_regenerate=False, flatten=True)
    page_contents = page["/Contents"].get_object()
    if isinstance(page_contents, ArrayObject):
        normalized = []
        for item in page_contents:
            if isinstance(item, IndirectObject):
                normalized.append(item)
            elif isinstance(item, StreamObject):
                normalized.append(temp._add_object(item))
            else:
                raise refuse(FORM_NAME, 'n/a', "Unexpected IRS Schedule H PDF content object.", "Unexpected IRS Schedule H PDF content object.")
        page[NameObject("/Contents")] = ArrayObject(normalized)
    page[NameObject("/Annots")] = ArrayObject(
        annotation for annotation in page.get("/Annots", [])
        if annotation.get_object().get("/Subtype") != "/Widget")
    output = BytesIO()
    temp.write(output)
    filled = PdfReader(BytesIO(output.getvalue()))
    writer.add_page(filled.pages[10])
