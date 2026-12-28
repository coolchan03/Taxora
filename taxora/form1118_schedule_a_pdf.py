"""Fill the 2025 IRS Form 1118 Schedule A from reviewed calculation rows."""
from hashlib import sha256
from io import BytesIO
from textwrap import wrap

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from .form1118_schedule_a import DEDUCTION_COLUMNS
from .hoa_statements import append_table
from .reference_files import reference_path
from .source_registry import require_verified
from .diagnostics import refuse

FORM_NAME = "f1118--2025.pdf"
PIN = "3d013b2727273854fb2888092a4c4f694f7ed9596eb861539be0474510804e00"


def _amount(value):
    return "" if not value else f"{value:.2f}"


def _sum(rows, key):
    return sum((row[key] for row in rows), 0)


def append_pdf(writer, identity, calculation, schedule_h_assets=None):
    """Append Schedule A pages per category and a source/deduction detail ledger."""
    source = require_verified("f1118", 2025)
    if source.sha256 != PIN:
        raise refuse(FORM_NAME, 'n/a', "Unexpected IRS Form 1118 source registry pin.", "Unexpected IRS Form 1118 source registry pin.")
    raw = reference_path("federal", "irs", "2025", FORM_NAME).read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise refuse(FORM_NAME, 'n/a', "The IRS Form 1118 PDF does not match its pinned SHA-256.", "The IRS Form 1118 PDF does not match its pinned SHA-256.")
    if (type(identity) is not dict or type(identity.get("name")) is not str
            or type(identity.get("ein")) is not str):
        raise refuse(FORM_NAME, 'n/a', "Form 1118 Schedule A needs the reviewed organization name and EIN.", "Form 1118 Schedule A needs the reviewed organization name and EIN.")
    if type(calculation) is not dict or type(calculation.get("rows")) is not list or not calculation["rows"]:
        raise refuse(FORM_NAME, 'n/a', "Form 1118 Schedule A needs computed reviewed rows.", "Form 1118 Schedule A needs computed reviewed rows.")

    groups = {}
    for row in calculation["rows"]:
        if type(row) is not dict or row.get("category") not in {"PAS", "GEN", "FB"}:
            raise refuse(FORM_NAME, 'n/a', "Form 1118 Schedule A contains an invalid computed category row.", "Form 1118 Schedule A contains an invalid computed category row.")
        groups.setdefault(row["category"], []).append(row)
    h_source_by_category = {}
    direct_interest = {}
    if schedule_h_assets is not None:
        by_category = (schedule_h_assets.get("foreign_deductions_by_category")
                       if type(schedule_h_assets) is dict else None)
        direct_interest = schedule_h_assets.get("foreign_direct_interest_by_category")
        if (type(by_category) is not dict or set(by_category) != set(groups)
                or type(direct_interest) is not dict or set(direct_interest) != set(groups)):
            raise refuse(FORM_NAME, 'n/a', "Schedule H categories must match the computed Schedule A categories.", "Schedule H categories must match the computed Schedule A categories.")
        h_source_by_category = {row["code"]: row["source_id"]
                                for row in schedule_h_assets.get("groups", [])
                                if row.get("code") in groups}
        if set(h_source_by_category) != set(groups):
            raise refuse(FORM_NAME, 'n/a', "Schedule H grouping source IDs must match the computed Schedule A categories.", "Schedule H grouping source IDs must match the computed Schedule A categories.")

    template = PdfReader(BytesIO(raw))
    continuation = []
    for category in sorted(groups):
        rows = groups[category]
        h_amount = 0
        if schedule_h_assets is not None:
            h_amount = by_category[category]
            if sum((row["line14"] for row in rows), 0) != h_amount:
                raise refuse(FORM_NAME, 'n/a', "Schedule A column 14 rows must reconcile to Schedule H Part II.", "Schedule A column 14 rows must reconcile to Schedule H Part II.")
        for chunk_start in range(0, len(rows), 3):
            chunk = rows[chunk_start:chunk_start + 3]
            h_on_this_page = h_amount if chunk_start == 0 else 0
            direct_on_this_page = (direct_interest[category] if schedule_h_assets is not None
                                    and chunk_start == 0 else 0)
            values = {"f1_1[0]": "25", "f1_6[0]": identity["name"],
                      "f1_7[0]": identity["ein"], "f1_8[0]": category}
            for index, row in enumerate(chunk):
                income = row["income"]
                deductions = row["deductions"]
                row_values = [row["foreign_taxpayer_id"], "", row["country_code"],
                              _amount(income["section_951_inclusions"]),
                              _amount(income["section_78_gross_up"]),
                              _amount(income["dividends"]), _amount(income["interest"])]
                row_fields = [f"f1_{11 + index * 7 + col}[0]" for col in range(7)]
                for field, value in zip(row_fields, row_values):
                    values[field] = value
                table2 = [f"f1_{36 + index * 7 + col}[0]" for col in range(7)]
                for field, value in zip(table2, (
                        _amount(income["rents_royalties_licenses"]), _amount(income["sales"]),
                        _amount(income["services"]), _amount(income["currency_gain"]),
                        row.get("currency_gain_code") or "", _amount(income["other_income"]),
                        _amount(row["line12"]))):
                    values[field] = value
                table3 = [f"f1_{64 + index * 7 + col}[0]" for col in range(7)]
                for field, key in zip(table3, (
                        "dividends_received", "section_250_fdii", "section_250_gilti",
                        "rental_depreciation_depletion_amortization", "rental_other_expenses",
                        "sales_expenses", "services_expenses")):
                    values[field] = _amount(deductions[key])
                table4 = [f"f1_{92 + index * 8 + col}[0]" for col in range(8)]
                if schedule_h_assets is None:
                    line14, line16, line17 = row["line14"], row["line16"], row["line17"]
                else:
                    # The instructions require Schedule H allocations on Schedule A's
                    # Totals row, not on individual taxpayer/country rows.
                    line14 = 0
                    line16 = row["line13k"] + row["line15"]
                    line17 = row["line12"] - line16
                table4_values = [deductions["currency_loss"], row.get("currency_loss_code") or "",
                                 deductions["other_allocable_deductions"], row["line13k"],
                                 line14, row["line15"], line16, line17]
                for field, value in zip(table4, table4_values):
                    values[field] = value if isinstance(value, str) else _amount(value)
                detail = ", ".join(f"{key}={deductions[key]:.2f}" for key in DEDUCTION_COLUMNS)
                text = (f"{category} | {row['foreign_taxpayer_id']} | {row['country_code']} | "
                        f"income={row['line12']:.2f} | deductions: {detail} | "
                        f"apportioned={row['line14']:.2f} | NOL={row['line15']:.2f} | "
                        f"line 17={row['line17']:.2f} | source={row['source_id']}")
                continuation.extend(wrap(text, 84, subsequent_indent="  "))

            # Totals for columns 3(a), 3(b), 4, and 5.
            for field, key in zip((f"f1_{n}[0]" for n in range(32, 36)), (
                    "section_951_inclusions", "section_78_gross_up", "dividends", "interest")):
                values[field] = _amount(sum((r["income"][key] for r in chunk), 0))
            # Totals for columns 6 through 12 (column 10 is a code, so leave blank).
            values_by_field = [
                _sum([r["income"] for r in chunk], "rents_royalties_licenses"),
                _sum([r["income"] for r in chunk], "sales"),
                _sum([r["income"] for r in chunk], "services"),
                _sum([r["income"] for r in chunk], "currency_gain"),
                "",
                _sum([r["income"] for r in chunk], "other_income"),
                _sum(chunk, "line12"),
            ]
            for field, value in zip((f"f1_{n}[0]" for n in range(57, 64)), values_by_field):
                values[field] = value if isinstance(value, str) else _amount(value)
            deduction_keys = ("dividends_received", "section_250_fdii", "section_250_gilti",
                              "rental_depreciation_depletion_amortization", "rental_other_expenses",
                              "sales_expenses", "services_expenses")
            for field, key in zip((f"f1_{n}[0]" for n in range(85, 92)), deduction_keys):
                values[field] = _amount(sum((r["deductions"][key] for r in chunk), 0))
            chunk_line14 = (_sum(chunk, "line14") if schedule_h_assets is None else h_on_this_page)
            chunk_line16 = (_sum(chunk, "line16") if schedule_h_assets is None else
                            _sum(chunk, "line13k") + direct_on_this_page
                            + _sum(chunk, "line15") + h_on_this_page)
            chunk_line17 = (_sum(chunk, "line17") if schedule_h_assets is None else
                            _sum(chunk, "line12") - chunk_line16)
            values_by_field = [
                _sum([r["deductions"] for r in chunk], "currency_loss"), "",
                _sum([r["deductions"] for r in chunk], "other_allocable_deductions") + direct_on_this_page,
                _sum(chunk, "line13k") + direct_on_this_page,
                chunk_line14, _sum(chunk, "line15"),
                chunk_line16, chunk_line17,
            ]
            for field, value in zip((f"f1_{n}[0]" for n in range(116, 124)), values_by_field):
                values[field] = value if isinstance(value, str) else _amount(value)

            filled_writer = PdfWriter(clone_from=template)
            page = filled_writer.pages[0]
            fonts = page["/Resources"].get_object()["/Font"].get_object()
            fonts[NameObject("/F1")] = filled_writer._add_object(DictionaryObject({
                NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica")}))
            mark = DecodedStreamObject()
            mark.set_data(b"BT /F1 8 Tf 0.5 g 36 48 Td (DRAFT - NOT FOR FILING - SCHEDULE A SUPPORT) Tj ET")
            page[NameObject("/Contents")] = ArrayObject(
                [*page["/Contents"], filled_writer._add_object(mark)])
            filled_writer.update_page_form_field_values(
                page, values, auto_regenerate=False, flatten=True)
            page[NameObject("/Annots")] = ArrayObject(
                annotation for annotation in page.get("/Annots", [])
                if annotation.get_object().get("/Subtype") != "/Widget")
            output = BytesIO()
            filled_writer.write(output)
            writer.add_page(PdfReader(BytesIO(output.getvalue())).pages[0])
        if direct_interest.get(category, 0):
            detail = (f"{category} | Schedule H Part II line 1b interest assigned to "
                      f"Schedule A column 13(j)={direct_interest[category]:.2f} | "
                      f"source={h_source_by_category[category]}")
            continuation.extend(wrap(detail, 84, subsequent_indent="  "))

    append_table(writer, identity, "Form 1118 Schedule A - source and deduction detail",
                 "Category | Reference ID | Country | Computed amounts (USD) and source", continuation)
