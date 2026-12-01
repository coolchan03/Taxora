"""Year-specific federal 1120-H arithmetic; explicitly incomplete return coverage."""
from decimal import Decimal
from .engine import Input, Rule, Source, Package, evaluate, money
from .model import CalculationResult, Diagnostic, validate_year

FORM_SOURCE = "irs-1120h-2024-form"
INSTRUCTION_SOURCE = "irs-1120h-2024-instructions"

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
    if tax_year != 2024:
        raise ValueError("No validated calculation package is installed for this year.")
    inputs = (Input("association_type", "Association type", "choice",
                    ("condominium", "residential", "timeshare")),)
    inputs += tuple(Input(name, label, allow_negative=(name == "gain_4797"))
                    for name, label in INCOME_FIELDS + DEDUCTION_FIELDS)
    inputs += (Input("tax_credits", "21  Tax credits (support required)"),
               Input("credit_recapture", "22  Credit recapture tax (support required)"))
    inputs += tuple(Input(name, label) for name, label in PAYMENT_FIELDS)
    def line(name, label, operation, dependencies=(), parameters=(), instructions=False):
        sources = (FORM_SOURCE, INSTRUCTION_SOURCE) if instructions else (FORM_SOURCE,)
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
        Source(FORM_SOURCE, "2024 Form 1120-H",
               "https://www.irs.gov/pub/irs-prior/f1120h--2024.pdf", 2024,
               "Page 1, lines 1-25", "9d78b08c745e6f50c4797a77add349d8cb56af5e478e34022ff38d763da9c3ea"),
        Source(INSTRUCTION_SOURCE, "2024 Instructions for Form 1120-H",
               "https://www.irs.gov/pub/irs-prior/i1120h--2024.pdf", 2024,
               "Tax rate; taxable income; lines 20-23g and recapture instructions",
               "724848a5d49161c4d324b8f88df1b1900e6cdc54bc86dc17bf0956a704eb9850"),
    )
    return Package(2024, "US", "1120-H", "2024.US.1120-H.0.1.0", inputs, rules, sources)

def calculate(tax_year, form, inputs, *, jurisdiction="US", input_sources=None):
    validate_year(tax_year)
    if jurisdiction != "US" or form != "1120-H" or tax_year != 2024:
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
