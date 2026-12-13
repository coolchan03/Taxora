"""Calendar-year review copy on the pinned IRS Form 1120-H (2025)."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from .hoa_income_classification import IncomeItem
from .hoa_screen import build_view
from .money import money
from .rules import calculate

FORM = Path(r"D:\AI Projects\Taxora\references\federal\irs\2025\f1120h--2025.pdf")
PIN = "dffaa4d3079cc0ba14e7f50c823bf19ff9595c54c274d03ffe859c60382eab6f"
TYPES = ("condominium", "residential", "timeshare")
INCOME = ("dividends", "interest", "rents", "royalties", "capital_gain", "gain_4797", "other_income")
EXPENSES = ("wages", "repairs", "rent_expense", "taxes", "interest_expense", "depreciation", "other_deductions")
PAYMENTS = ("prior_overpayment", "estimated_payments", "extension_payment", "capital_gain_credit",
            "fuel_credit", "elective_payment")


def review_pdf(*, inputs, items, expenditures, qualifying_expenditures, tax_exempt_interest,
               identity, template=FORM):
    """Fill items A-E and lines 1-25. Leave refund directions and signatures blank."""
    source = Path(template).read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise ValueError("Unexpected 2025 Form 1120-H template.")
    kind = inputs["association_type"]
    view = build_view(kind, [IncomeItem(**row) for row in items], expenditures, qualifying_expenditures)
    if view.status != "qualifies":
        raise ValueError("HOA qualification failed. Review income and expenditure tests.")
    result = calculate(2025, "1120-H", inputs)
    lines = result.lines
    if any(d.code not in {"QUALIFICATION_NOT_VALIDATED", "COVERAGE_PARTIAL", "FILING_UNAVAILABLE"}
           for d in result.diagnostics):
        raise ValueError("Resolve HOA calculation diagnostics before export.")
    if money(view.nonexempt_income) != money(lines["line8"]):
        raise ValueError("Classified nonexempt income must match line 8.")
    if money(inputs["backup_withholding"]) or money(inputs["credit_recapture"]):
        raise ValueError("Backup withholding and recapture require additional annotations.")
    if money(tax_exempt_interest) < 0:
        raise ValueError("Item E cannot be negative.")
    def amounts(keys):
        return [inputs[key] for key in keys]

    values = [view.exempt_function_income, qualifying_expenditures, expenditures, tax_exempt_interest,
              *amounts(INCOME), lines["line8"], *amounts(EXPENSES),
              *(lines[f"line{i}"] for i in range(16, 21)), inputs["tax_credits"], lines["line22"],
              *amounts(PAYMENTS), lines["line23g"], lines["line24"], lines["line25"]]
    keys = ("name", "street", "suite", "city", "state", "country", "zip", "ein", "formed")
    if set(identity) != set(keys) or any(type(identity[k]) is not str or
            (k != "suite" and not identity[k].strip()) for k in keys):
        raise ValueError("Provide the association identity and address, including an optional blank suite.")
    fields = {f"f1_{i:02}[0]": identity[k].strip() for i, k in enumerate(keys, 4)}
    fields["f1_04[0]"] = "DRAFT - NOT FOR FILING - " + fields["f1_04[0]"]
    fields.update({f"f1_{i:02}[0]": str(money(v)) for i, v in enumerate(values, 13)})
    index = TYPES.index(kind)
    fields[f"c1_5[{index}]"] = f"/{index + 1}"
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.update_page_form_field_values(writer.pages[0], fields, auto_regenerate=False)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()
