"""Year-specific federal 1120-H arithmetic; explicitly incomplete return coverage."""
from decimal import Decimal
from .engine import Input, Rule, Source, Package, evaluate, money
from .model import CalculationResult, Diagnostic, validate_year
from .generated_2025 import FORM_1120H
from .diagnostics import refuse

FORM_SOURCE = "irs-1120h-2024-form"
INSTRUCTION_SOURCE = "irs-1120h-2024-instructions"

# Per-year source names, URLs and pinned SHA-256 digests of the saved official PDFs.
# 2025 form and instructions were read from https://www.irs.gov/pub/irs-pdf/f1120h.pdf
# and https://www.irs.gov/pub/irs-pdf/i1120h.pdf (printed headers confirmed 2025).
_SOURCE_META = {
    2024: {
        "form_name": "irs-1120h-2024-form", "instruction_name": "irs-1120h-2024-instructions",
        "form_url": "https://www.irs.gov/pub/irs-prior/f1120h--2024.pdf",
        "form_sha": "9d78b08c745e6f50c4797a77add349d8cb56af5e478e34022ff38d763da9c3ea",
        "instruction_url": "https://www.irs.gov/pub/irs-prior/i1120h--2024.pdf",
        "instruction_sha": "724848a5d49161c4d324b8f88df1b1900e6cdc54bc86dc17bf0956a704eb9850",
    },
    2025: {
        "form_name": "irs-1120h-2025-form", "instruction_name": "irs-1120h-2025-instructions",
        "form_url": "https://www.irs.gov/pub/irs-pdf/f1120h.pdf",
        "form_sha": "dffaa4d3079cc0ba14e7f50c823bf19ff9595c54c274d03ffe859c60382eab6f",
        "instruction_url": "https://www.irs.gov/pub/irs-pdf/i1120h.pdf",
        "instruction_sha": "7d858eda25a2ffba81ebb9f2c1d03b101090bf3c215c8bf1359e6d9230d4428c",
    },
}

INCOME_FIELDS = (
    ("dividends", "1  Dividends"), ("interest", "2  Taxable interest"),
    ("rents", "3  Gross rents"), ("royalties", "4  Gross royalties"),
    ("capital_gain", "5  Capital gain net income"),
    ("gain_4797", "6  Form 4797 ordinary gain or loss"),
    ("other_income", "7  Other nonexempt income"),
)
DEDUCTION_FIELDS = (
    ("wages", "9  Salaries and wages"), ("repairs", "10  Repairs and maintenance"),
    ("rent_expense", "11  Rents"), ("taxes", "12  Taxes and licenses"),
    ("interest_expense", "13  Interest"), ("depreciation", "14  Depreciation"),
    ("other_deductions", "15  Other directly connected deductions"),
)
PAYMENT_FIELDS = (
    ("prior_overpayment", "23a  Prior-year overpayment applied"),
    ("estimated_payments", "23b  Estimated tax paid"),
    ("extension_payment", "23c  Form 7004 payment"),
    ("capital_gain_credit", "23d  Form 2439 credit"),
    ("fuel_credit", "23e  Form 4136 credit"),
    ("elective_payment", "23f  Form 3800 elective payment"),
    ("backup_withholding", "23g  Backup withholding included"),
)

def package_1120h(tax_year):
    validate_year(tax_year)
    if tax_year not in _SOURCE_META:
        raise refuse('Rules', 'n/a', "No validated calculation package is installed for this year.", "No validated calculation package is installed for this year.")
    meta = _SOURCE_META[tax_year]
    form_source, instruction_source = meta["form_name"], meta["instruction_name"]
    inputs = (Input("association_type", "Association type", "choice",
                    ("condominium", "residential", "timeshare")),)
    inputs += tuple(Input(name, label, allow_negative=(name == "gain_4797"))
                    for name, label in INCOME_FIELDS + DEDUCTION_FIELDS)
    inputs += (Input("tax_credits", "21  Tax credits (support required)"),
               Input("credit_recapture", "22  Credit recapture tax (support required)"))
    inputs += tuple(Input(name, label) for name, label in PAYMENT_FIELDS)
    generated = {}
    if tax_year == 2025:
        if FORM_1120H.sources[0].sha256 != meta["form_sha"]:
            raise refuse('Rules', 'n/a', "Generated HOA rules do not match the installed form.", "Generated HOA rules do not match the installed form.")
        generated = {"line" + rule.id: rule for rule in FORM_1120H.rules}
    fields = {label.split()[0]: key for key, label in INCOME_FIELDS + DEDUCTION_FIELDS}

    def line(name, label, operation, dependencies=(), parameters=(), instructions=False):
        sources = (form_source, instruction_source) if instructions else (form_source,)
        if name in generated:
            # Preserve the 2024 definitions as an independent compatibility check.
            rule = generated[name]
            mapped = tuple(fields.get(n, "line" + n) for n in rule.dependencies)
            if (rule.operation, mapped) != (operation, tuple(dependencies)):
                raise refuse('Rules', 'n/a', f"Review changed HOA arithmetic for {name}.", f"Review changed HOA arithmetic for {name}.")
            operation, dependencies = rule.operation, mapped
        return Rule(name, label, operation, tuple(dependencies), tuple(parameters), sources)
    rules = (
        line("line8", "8  Gross income excluding exempt function income", "sum",
             [x[0] for x in INCOME_FIELDS]),
        line("line16", "16  Total directly connected deductions", "sum",
             [x[0] for x in DEDUCTION_FIELDS]),
        line("line17", "17  Income before specific deduction", "difference", ("line8", "line16")),
        line("line18", "18  Specific deduction", "constant", (), (("value", "100.00"),), True),
        line("line19", "19  Taxable income", "difference", ("line17", "line18")),
        line("line20", "20  Income tax before credits", "tax", ("line19", "association_type"),
             (("condominium", "0.30"), ("residential", "0.30"), ("timeshare", "0.32")), True),
        line("tax_after_credits", "Tax after entered credits", "floor_difference",
             ("line20", "tax_credits"), instructions=True),
        line("line22", "22  Total tax including entered credit recapture", "sum",
             ("tax_after_credits", "credit_recapture"), instructions=True),
        line("line23g", "23g  Total payments and credits", "sum", [x[0] for x in PAYMENT_FIELDS], instructions=True),
        line("line24", "24  Amount owed", "floor_difference", ("line22", "line23g")),
        line("line25", "25  Overpayment before allocation", "floor_difference", ("line23g", "line22")),
    )
    sources = (
        Source(form_source, f"{tax_year} Form 1120-H",
               meta["form_url"], tax_year,
               "Page 1, lines 1-25", meta["form_sha"]),
        Source(instruction_source, f"{tax_year} Instructions for Form 1120-H",
               meta["instruction_url"], tax_year,
               "Tax rate; taxable income; lines 20-23g and recapture instructions",
               meta["instruction_sha"]),
    )
    return Package(tax_year, "US", "1120-H", f"{tax_year}.US.1120-H.0.1.0", inputs, rules, sources)

def calculate(tax_year, form, inputs, *, jurisdiction="US", input_sources=None):
    validate_year(tax_year)
    if jurisdiction != "US" or form != "1120-H" or tax_year not in _SOURCE_META:
        return CalculationResult(tax_year, jurisdiction, form, None, None, None,
            diagnostics=[Diagnostic("UNSUPPORTED_RETURN", "error",
                "No calculation package supports this year, jurisdiction and return. Do not file.")])
    result = evaluate(package_1120h(tax_year), inputs, input_sources=input_sources)
    attachments = (
        ("capital_gain", "1120-Schedule-D", "Capital gains schedule"),
        ("gain_4797", "4797", "Sales of business property"),
        ("depreciation", "4562", "Depreciation and amortization"),
        ("other_income", "Other-income-statement", "Other income supporting statement"),
        ("other_deductions", "Other-deductions-statement", "Other deductions supporting statement"),
        ("tax_credits", "Credit-support", "Applicable credit forms and limitations"),
        ("credit_recapture", "Credit-recapture-support", "Applicable credit recapture forms"),
        ("capital_gain_credit", "2439", "Undistributed long-term capital gains credit"),
        ("fuel_credit", "4136", "Fuel tax credit"),
        ("elective_payment", "3800", "Elective payment supporting form"),
    )
    for field, attachment, label in attachments:
        try:
            active = money(inputs[field]) != 0
        except (KeyError, ValueError):
            active = False
        if active:
            result.required_attachments.append({"form": attachment, "title": label,
                "purpose": "government", "trigger_input": field,
                "status": "required-not-implemented"})
            result.diagnostics.append(Diagnostic("UNSUPPORTED_ATTACHMENT", "error",
                label + " is required and is not yet implemented.", (field,)))
    result.diagnostics.append(Diagnostic("QUALIFICATION_NOT_VALIDATED", "error",
        "Section 528 eligibility, exempt-function classification, the 60%/90% tests, elections, deduction limitations, credit recapture and state/local requirements need separate verification."))
    return result
