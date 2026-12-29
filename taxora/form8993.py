"""Reviewed 2025 Form 8993 calculation for section 250 FDII/GILTI deductions.

Source-form allocations (DEI expenses, foreign-derived receipts/COGS, section 861
apportionments, QBAI, Form 8992 GILTI, and the section 78 gross-up) remain
reviewed inputs. This module computes the printed rollups, ratios, limitations,
and section 250 deduction, and refuses internally inconsistent allocations.
"""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO

from .money import money
from .reference_files import reference_path
from .source_registry import require_verified
from .diagnostics import refuse

FORM_SOURCE = require_verified("f8993", 2025)
INSTRUCTIONS_SOURCE = require_verified("i8993", 2025)
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
CATEGORIES = ("general", "intangible", "services")
EXCLUSIONS = ("2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h")


def _amount(value, label):
    if value is None or isinstance(value, bool):
        raise refuse("Form 8993", 'n/a', f"Form 8993 {label} is required as a reviewed amount.", 'Enter this amount as a reviewed number; leave no field blank.')
    result = money(value)
    if result < ZERO:
        raise refuse("Form 8993", 'n/a', f"Form 8993 {label} cannot be negative in this supported calculation.", 'Enter this amount as zero or more.')
    return result


def _category_amounts(value, label):
    if type(value) is not dict or set(value) != set(CATEGORIES):
        raise refuse("Form 8993", 'n/a', f"Form 8993 {label} requires general, intangible, and services columns.", 'Enter all three columns: general, intangible and services.')
    return {key: _amount(value[key], f"{label} {key}") for key in CATEGORIES}


def _cent(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def compute(*, workpaper, form1120_line11, taxable_income_without_section250, tax_year=2025):
    """Calculate Form 8993 lines 1-29 with reviewed source allocations (2025 form).

    ``taxable_income_without_section250`` is line 24. The caller derives it
    after applying NOL and other special deductions, excluding only section 250.

    tax_year=2026 is refused: the pinned 2026 Form 8993 (Rev. December 2026) is a two-page form
    with new Sections 1-2 (lines 1-18g across columns (a)-(h)), renumbered exclusions 19a-19i and
    a different Part III (lines 20-29), and the 2026 instructions (i8993--2026.pdf) are not pinned.
    The 2025 line layout cannot be applied to 2026.
    """
    if tax_year == 2026:
        raise refuse("Form 8993", "n/a",
                     "Form 8993 for 2026 is refused: the pinned f8993--2026.pdf (Rev. December 2026) "
                     "changed the form face (new Sections 1-2 lines 1-18g, renumbered exclusions "
                     "19a-19i, new Part III lines 20-29) and i8993--2026.pdf is not pinned; the 2025 "
                     "line layout and rules cannot be applied to 2026.",
                     "Do not use the 2025 Form 8993 calculation for 2026. Pin i8993--2026.pdf, then "
                     "build the 2026 Form 8993 from the 2026 form face and instructions.")
    if tax_year != 2025:
        raise refuse("Form 8993", "n/a", "Form 8993 is built for 2025; 2026 is refused until the "
                     "2026 instructions are pinned.", "Use tax year 2025.")
    fields = {"exclusions", "dei_allocable_deductions", "qbai", "partnership_qbai",
              "foreign_receipts", "partnership_foreign_receipts", "foreign_cogs",
              "partnership_foreign_cogs", "foreign_allocable_deductions",
              "partnership_foreign_allocable_deductions", "interest_deductions",
              "research_deductions", "other_apportioned_deductions",
              "partnership_other_apportioned_deductions", "gilti_inclusion",
              "section78_gilti_grossup", "reviewed"}
    if type(workpaper) is not dict or set(workpaper) != fields or workpaper["reviewed"] is not True:
        raise refuse("Form 8993", 'n/a', "Provide a reviewed Form 8993 source-allocation workpaper with exact fields.", 'Complete the source-allocation workpaper with all exact fields and mark it reviewed.')
    if type(workpaper["exclusions"]) is not dict or set(workpaper["exclusions"]) != set(EXCLUSIONS):
        raise refuse("Form 8993", '2a-2h', "Form 8993 lines 2a-2h require explicit reviewed exclusion amounts, including zeros.", 'Enter an amount for each exclusion line 2a through 2h, using zero where none applies.')
    line1 = _amount(form1120_line11, "line 1 gross income (Form 1120 line 11)")
    exclusions = {key: _amount(value, f"line {key} exclusion")
                  for key, value in workpaper["exclusions"].items()}
    line3 = sum(exclusions.values(), ZERO)
    if line3 > line1:
        raise refuse("Form 8993", '3', "Form 8993 line 3 exclusions exceed line 1 gross income.", 'Reduce the exclusions so line 3 does not exceed line 1 gross income.')
    line4 = line1 - line3
    line5 = _amount(workpaper["dei_allocable_deductions"], "line 5 DEI-allocable deductions")
    line6 = max(line4 - line5, ZERO)
    qbai = _amount(workpaper["qbai"], "line 7a QBAI")
    partnership_qbai = _amount(workpaper["partnership_qbai"], "line 7b partnership QBAI")
    line7a = _cent(qbai * Decimal("0.10"))
    line7b = _cent(partnership_qbai * Decimal("0.10"))
    line7c = line7a + line7b
    line8 = max(line6 - line7c, ZERO)

    receipts = _category_amounts(workpaper["foreign_receipts"], "line 9a receipts")
    partner_receipts = _category_amounts(workpaper["partnership_foreign_receipts"], "line 9b partnership receipts")
    cogs = _category_amounts(workpaper["foreign_cogs"], "line 10a COGS")
    partner_cogs = _category_amounts(workpaper["partnership_foreign_cogs"], "line 10b partnership COGS")
    line9a_total = sum(receipts.values(), ZERO)
    line9b_total = sum(partner_receipts.values(), ZERO)
    line9c_columns = {key: receipts[key] + partner_receipts[key] for key in CATEGORIES}
    line10a_total = sum(cogs.values(), ZERO)
    line10b_total = sum(partner_cogs.values(), ZERO)
    line10c_columns = {key: cogs[key] + partner_cogs[key] for key in CATEGORIES}
    line11_columns = {}
    for key in CATEGORIES:
        if line10c_columns[key] > line9c_columns[key]:
            raise refuse("Form 8993", '10c', f"Form 8993 line 10c {key} COGS exceeds line 9c receipts; review source attribution.", 'Check the source attribution; COGS cannot exceed receipts for the same category.')
        line11_columns[key] = line9c_columns[key] - line10c_columns[key]
    line11 = sum(line11_columns.values(), ZERO)

    allocable = _category_amounts(workpaper["foreign_allocable_deductions"], "line 12 allocable deductions")
    partner_allocable = _category_amounts(workpaper["partnership_foreign_allocable_deductions"],
                                         "line 13 partnership allocable deductions")
    line12 = sum(allocable.values(), ZERO)
    line13 = sum(partner_allocable.values(), ZERO)
    line14 = _amount(workpaper["interest_deductions"], "line 14 interest deductions")
    line15 = _amount(workpaper["research_deductions"], "line 15 research and experimental deductions")
    line16 = _amount(workpaper["other_apportioned_deductions"], "line 16 other apportioned deductions")
    line17 = _amount(workpaper["partnership_other_apportioned_deductions"],
                     "line 17 partnership other apportioned deductions")
    line18 = sum((line12, line13, line14, line15, line16, line17), ZERO)
    if line18 > line11:
        raise refuse("Form 8993", '18', "Form 8993 allocable FDDEI deductions exceed gross FDDEI; loss allocation is not supported.", 'Reduce the allocable deductions so they do not exceed gross FDDEI; loss allocation is not supported.')
    line19 = line11 - line18
    if line19 > line6:
        raise refuse("Form 8993", '19', "Form 8993 line 19 FDDEI cannot exceed line 6 DEI; review source allocations.", 'Review the source allocations so FDDEI does not exceed line 6 DEI.')
    line20 = line19 / line6 if line6 else ZERO
    line21 = _cent(line8 * line20)
    line22 = _amount(workpaper["gilti_inclusion"], "line 22 GILTI inclusion")
    section78 = _amount(workpaper["section78_gilti_grossup"], "line 29 section 78 GILTI gross-up")
    line23 = line21 + line22
    line24 = _amount(taxable_income_without_section250, "line 24 taxable income without section 250")
    line25 = max(line23 - line24, ZERO)
    if line25 and not line23:
        raise refuse("Form 8993", '25', "Form 8993 line 25 limitation has a zero FDII/GILTI denominator.", 'Enter a nonzero FDII or GILTI amount, or review the line 25 limitation.')
    line26 = _cent(line25 * line21 / line23) if line23 else ZERO
    line27 = line25 - line26
    line28 = _cent(max(line21 - line26, ZERO) * Decimal("0.375"))
    line29 = _cent(max(line22 - line27 + section78, ZERO) * Decimal("0.50"))
    lines = {1: line1, **exclusions, 3: line3, 4: line4, 5: line5, 6: line6,
             "7a": line7a, "7b": line7b, "7c": line7c, 8: line8,
             "9a": line9a_total, "9a_columns": receipts,
             "9b": line9b_total, "9b_columns": partner_receipts,
             "9c": sum(line9c_columns.values(), ZERO),
             "9c_columns": line9c_columns, "10a": line10a_total, "10b": line10b_total,
             "10a_columns": cogs, "10b_columns": partner_cogs,
             "10c": sum(line10c_columns.values(), ZERO), "10c_columns": line10c_columns,
             11: line11, "11_columns": line11_columns,
             12: line12, "12_columns": allocable, 13: line13, "13_columns": partner_allocable,
             14: line14, 15: line15, 16: line16, 17: line17, 18: line18,
             19: line19, 20: line20, 21: line21, 22: line22, 23: line23,
             24: line24, 25: line25, 26: line26, 27: line27, 28: line28, 29: line29}
    return {"form": "8993", "lines": lines, "section250_deduction": line28 + line29,
            "source": {"form": FORM_SOURCE, "instructions": INSTRUCTIONS_SOURCE}}


def append_pdf(writer, identity, result):
    """Append the pinned fillable 2025 Form 8993 with the computed lines."""
    from pypdf import PdfReader, PdfWriter

    path = reference_path("federal", "irs", "2025", "f8993--2025.pdf")
    source = path.read_bytes()
    if sha256(source).hexdigest() != FORM_SOURCE.sha256:
        raise refuse("Form 8993", 'n/a', "Unexpected Form 8993 revision.", 'Restore the pinned official Form 8993 file in the references folder.')
    if type(result) is not dict or result.get("form") != "8993":
        raise refuse("Form 8993", 'n/a', "Attach a computed Form 8993 result.", 'Pass the result of compute() for the Form 8993.')
    if type(identity) is not dict or not all(type(identity.get(key)) is str for key in ("name", "ein")):
        raise refuse("Form 8993", 'n/a', "Form 8993 requires the reviewed return name and EIN.", 'Enter the return name and EIN and mark them reviewed.')
    lines = result["lines"]
    fields = {"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"]}
    def field(number, value):
        fields[f"f1_{number}[0]"] = f"{value:.2f}"
    for number, key in enumerate((1, "2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h",
                                  3, 4, 5, 6, "7a", "7b", "7c", 8), 3):
        field(number, lines[key])
    number = 20
    for key, total_key in (("9a_columns", "9a"), ("9b_columns", "9b"),
                           ("9c_columns", "9c"), ("10a_columns", "10a"),
                           ("10b_columns", "10b"), ("10c_columns", "10c"),
                           ("11_columns", 11), ("12_columns", 12),
                           ("13_columns", 13)):
        for category in CATEGORIES:
            field(number, lines[key][category])
            number += 1
        field(number, lines[total_key])
        number += 1
    for number, key in zip(range(56, 72), (14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29)):
        value = lines[key]
        fields[f"f1_{number}[0]"] = f"{value:.6f}" if key == 20 else f"{value:.2f}"
    doc = PdfWriter()
    doc.append(PdfReader(BytesIO(source)), pages=[0])
    doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
    buffer = BytesIO()
    doc.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form8993")
    writer.append(reader)
