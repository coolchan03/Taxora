"""Fill the pinned IRS Form 1118 Schedule K for a reviewed 2025 HOA return."""
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from .reference_files import reference_path
from .source_registry import require_verified
from .diagnostics import refuse

FORM_NAME = "f1118sk--2018.pdf"
PIN = "e31a8a3e4655ca9e4dba37d442fab4445ea934d0ca0ddb00faf5886a38d9dba3"


def _field_map(page):
    """Return row field names in left-to-right order, using the PDF widget tree."""
    rows = {}
    for annotation in page.get("/Annots", []):
        widget = annotation.get_object()
        if widget.get("/FT") != "/Tx" and not widget.get("/Parent"):
            continue
        name = widget.get("/T")
        if not name:
            continue
        x = float(widget["/Rect"][0])
        parent = widget.get("/Parent")
        row = None
        while parent:
            obj = parent.get_object()
            if str(obj.get("/T", "")).startswith("Line"):
                row = str(obj["/T"])
                break
            parent = obj.get("/Parent")
        if row:
            rows.setdefault(row.removesuffix("[0]"), []).append((x, str(name)))
    return {row: [name for _, name in sorted(fields)] for row, fields in rows.items()}


def _amount(value):
    return "" if not value else f"{value:.2f}"


def append_pdf(writer, identity, ledger):
    """Append the pinned Schedule K and a vintage-detail continuation if needed."""
    source = require_verified("f1118sk", 2025)
    if source.sha256 != PIN:
        raise refuse(FORM_NAME, 'n/a', "Unexpected IRS Schedule K source registry pin.", "Unexpected IRS Schedule K source registry pin.")
    template = reference_path("federal", "irs", "2025", FORM_NAME)
    raw = template.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise refuse(FORM_NAME, 'n/a', "The IRS Schedule K PDF does not match its pinned SHA-256.", "The IRS Schedule K PDF does not match its pinned SHA-256.")
    if (type(identity) is not dict or type(identity.get("name")) is not str
            or type(identity.get("ein")) is not str):
        raise refuse(FORM_NAME, 'n/a', "Schedule K needs the reviewed organization name and EIN.", "Schedule K needs the reviewed organization name and EIN.")
    required = {"category", "line1", "line2", "line3", "line4", "line5_total",
                "line6_generated", "line6_total", "line7_carryback", "line7_total",
                "line8", "line2_total"}
    if (type(ledger) is not dict or not required <= set(ledger)
            or ledger.get("category") not in {"PAS", "GEN", "FB"}):
        raise refuse(FORM_NAME, 'n/a', "Schedule K needs a computed reviewed category ledger.", "Schedule K needs a computed reviewed category ledger.")

    source_reader = PdfReader(BytesIO(raw))
    fields_by_page = [_field_map(page) for page in source_reader.pages]
    temp = PdfWriter(clone_from=PdfReader(BytesIO(raw)))
    values = {}
    header = {"f1_1[0]": "25", "f1_6[0]": identity["name"],
              "f1_8[0]": identity["ein"], "f1_9[0]": ledger["category"]}
    values.update(header)
    # Page 1 columns i-vi are opening carryovers from years 2015-2020; vii is subtotal.
    for line, mapping in (("1", ledger["line1"]), ("2", ledger["line2"]),
                          ("3", ledger["line3"]), ("4", ledger["line4"])):
        row_fields = fields_by_page[0]["Line" + line]
        for field, year in zip(row_fields[:6], range(2015, 2021)):
            values[field] = _amount(mapping.get(year))
        values[row_fields[6]] = _amount(sum((mapping.get(y, 0) for y in range(2015, 2021)), 0))

    # Page 2 columns viii-xiv are the brought-forward subtotal, 2021-2025, and total.
    for line, mapping in (("1", ledger["line1"]), ("2", ledger["line2"]),
                          ("3", ledger["line3"]), ("4", ledger["line4"])):
        row_fields = fields_by_page[1]["Line" + line]
        values[row_fields[0]] = _amount(sum((mapping.get(y, 0) for y in range(2015, 2021)), 0))
        for field, year in zip(row_fields[1:6], range(2021, 2026)):
            values[field] = _amount(mapping.get(year))
        values[row_fields[6]] = _amount(sum(mapping.values(), 0))

    # Lines 2a and 2b have printed labels; 2c-2g take reviewed descriptions.
    entries_by_kind = {kind: [row for row in ledger.get("adjustment_entries", [])
                              if row["kind"] == kind]
                       for kind in ("carryback_adjustment", "section905c", "other")}
    detail_rows = {"carryback_adjustment": "Line2a", "section905c": "Line2b"}
    for kind, row_name in detail_rows.items():
        mapping = ledger["adjustments_by_type"][kind]
        for page_index, years in ((0, range(2015, 2021)), (1, range(2021, 2026))):
            fields = fields_by_page[page_index][row_name]
            amounts = fields[-7:]
            if page_index == 0:
                for field, year in zip(amounts[:6], years):
                    values[field] = _amount(mapping.get(year))
                values[amounts[6]] = _amount(sum((mapping.get(year, 0) for year in range(2015, 2021)), 0))
            else:
                values[amounts[0]] = _amount(sum((mapping.get(year, 0) for year in range(2015, 2021)), 0))
                for field, year in zip(amounts[1:6], years):
                    values[field] = _amount(mapping.get(year))
                values[amounts[6]] = _amount(sum(mapping.values(), 0))

    other_entries = [row for row in ledger.get("adjustment_entries", [])
                     if row["kind"] in {"reorganization", "audit", "other"}]
    descriptions = sorted({row["description"] for row in other_entries})
    if len(descriptions) > 5:
        raise refuse(FORM_NAME, 'n/a', "Schedule K supports at most five separately described other adjustments.", "Schedule K supports at most five separately described other adjustments.")
    for index, description in enumerate(descriptions):
        mapping = {year: sum((row["amount"] for row in other_entries
                              if row["description"] == description and row["origin_year"] == year), 0)
                   for year in range(2015, 2025)}
        for page_index in (0, 1):
            row_name = f"Line2{chr(ord('c') + index)}"
            fields = fields_by_page[page_index][row_name]
            amounts = fields[-7:]
            values[fields[0]] = description
            if page_index == 0:
                for field, year in zip(amounts[:6], range(2015, 2021)):
                    values[field] = _amount(mapping.get(year))
                values[amounts[6]] = _amount(sum((mapping.get(year, 0) for year in range(2015, 2021)), 0))
            else:
                values[amounts[0]] = _amount(sum((mapping.get(year, 0) for year in range(2015, 2021)), 0))
                for field, year in zip(amounts[1:6], range(2021, 2026)):
                    values[field] = _amount(mapping.get(year))
                values[amounts[6]] = _amount(sum(mapping.values(), 0))

    # Vintage-specific line 8 is rendered on a continuation ledger because the
    # pinned form hard-codes some columns to zero and cannot represent every vintage.
    line8_columns = {2015: (0, 0), 2016: (0, 1), 2017: (0, 2), 2018: (0, 3),
                     2019: (0, 4), 2020: (0, 5), 2021: (1, 1), 2022: (1, 2),
                     2023: (1, 3), 2024: (1, 4), 2025: (1, 5)}
    for year, amount in ledger["line8"].items():
        if not amount:
            continue
        page_index, column = line8_columns[year]
        field = fields_by_page[page_index]["Line8"][column]
        values[field] = _amount(amount)
    values[fields_by_page[0]["Line8"][6]] = _amount(sum(ledger["line8"].values(), 0))
    values[fields_by_page[1]["Line8"][0]] = _amount(sum(ledger["line8"].values(), 0))
    values[fields_by_page[1]["Line8"][6]] = _amount(sum(ledger["line8"].values(), 0))

    for page_index in (0, 1):
        fields = fields_by_page[page_index]["Line5"]
        values[fields[0]] = _amount(ledger["line5_total"])
        values[fields[6]] = _amount(ledger["line5_total"])
    for line, amount in (("6", ledger["line6_total"]), ("7", ledger["line7_total"])):
        row_fields = fields_by_page[1]["Line" + line]
        values[row_fields[5]] = _amount(amount)
        values[row_fields[6]] = _amount(amount)

    # Keep the entity name in its official box; append a visible draft mark.
    page = temp.pages[0]
    for page_index, y in ((0, 494), (1, 740)):
        page = temp.pages[page_index]
        resources = page["/Resources"].get_object()
        fonts = resources["/Font"].get_object()
        fonts[NameObject("/F1")] = temp._add_object(DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica")}))
        mark = DecodedStreamObject()
        mark.set_data(f"BT /F1 8 Tf 0.5 g 36 {y} Td (DRAFT - NOT FOR FILING) Tj ET".encode("ascii"))
        page[NameObject("/Contents")] = ArrayObject([*page["/Contents"], temp._add_object(mark)])
    for page in temp.pages:
        page_values = {key: value for key, value in values.items() if value != ""}
        temp.update_page_form_field_values(page, page_values, auto_regenerate=False, flatten=True)
        page[NameObject("/Annots")] = ArrayObject(
            annotation for annotation in page.get("/Annots", [])
            if annotation.get_object().get("/Subtype") != "/Widget")
    # Flatten per-schedule before copying, avoiding repeated field-name collisions.
    buf = BytesIO()
    temp.write(buf)
    filled = PdfReader(BytesIO(buf.getvalue()))
    writer.append_pages_from_reader(filled)
    continuation = []
    for year, amount in sorted(ledger["line8"].items()):
        if amount:
            continuation.append(f"{year} vintage: {amount:.2f}")
    if continuation:
        from .hoa_statements import append_table
        append_table(writer, identity, "Schedule K line 8 - vintage carryforward detail",
                     "Reviewed origin year and carryforward amount | USD", continuation)
