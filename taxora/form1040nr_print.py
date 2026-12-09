"""Readable draft summary for supported 2025 Form 1040-NR review results.

This is not the official government layout and does not authorize filing.
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form1040NRPrintError(DiagnosticError):
    """Structured refusal for incomplete Form 1040-NR draft output."""


def _refused(line, message, fix):
    raise Form1040NRPrintError(make("blocker", "Form 1040-NR", line, message, fix))


LINE_CAPTIONS = (
    ("1a", "Wages, salaries, tips, etc."),
    ("1b", "Household employee wages not reported on Form W-2"),
    ("1c", "Tip income not reported on line 1a"),
    ("1d", "Medicaid waiver payments not reported on Form W-2"),
    ("1e", "Dependent care benefits from Form W-2"),
    ("1f", "Employer-provided adoption benefits from Form W-2"),
    ("1g", "Wages from Form 8919"),
    ("1h", "Other earned income"),
    ("1z", "Total wages, salaries, tips, etc."),
    ("2b", "Taxable interest"),
    ("3b", "Ordinary dividends"),
    ("4b", "Taxable amount from IRA distributions"),
    ("5b", "Taxable amount from pensions and annuities"),
    ("7a", "Capital gain or (loss)"),
    ("8", "Schedule 1, line 8 additional income"),
    ("9", "Effectively connected income"),
    ("10", "Adjustments to income"),
    ("11a", "Adjusted gross income"),
    ("11b", "Adjusted gross income"),
)

EXTENDED_LINE_CAPTIONS = (
    ("3a", "Qualified dividends"),
    ("12", "Itemized deductions or eligible standard deduction"),
    ("13a", "Qualified business income deduction"),
    ("13b", "Estate or trust exemption"),
    ("13c", "Additional deductions from Schedule 1-A"),
    ("14", "Total deductions"),
    ("15", "Taxable income"),
    ("16", "Tax"),
    ("17", "Schedule 2, line 3 additional tax"),
    ("18", "Tax after additional tax"),
    ("19", "Child tax credit or credit for other dependents"),
    ("20", "Schedule 3, line 8 credits"),
    ("21", "Total nonrefundable credits"),
    ("22", "Tax after nonrefundable credits"),
    ("23a", "Tax on non-effectively connected income"),
    ("23b", "Other taxes"),
    ("23c", "Transportation tax"),
    ("23d", "Total other taxes"),
    ("24", "Total tax"),
    ("25a", "Federal income tax withheld from Forms W-2"),
    ("25b", "Federal income tax withheld from Forms 1099"),
    ("25c", "Federal income tax withheld from other forms"),
    ("25d", "Total federal income tax withheld"),
    ("25e", "Withholding from Form 8805"),
    ("25f", "Withholding from Form 8288-A"),
    ("25g", "Withholding from Form 1042-S"),
    ("26", "Estimated tax payments and prior-year amount applied"),
    ("27", "Reserved"),
    ("28", "Additional child tax credit"),
    ("29", "Amount paid with Form 1040-C"),
    ("30", "Refundable adoption credit"),
    ("31", "Schedule 3, line 15 refundable credits"),
    ("32", "Other payments and refundable credits"),
    ("33", "Total payments"),
    ("34", "Overpayment"),
    ("35a", "Refund requested"),
    ("36", "Amount applied to next-year estimated tax"),
    ("37", "Amount owed"),
    ("38", "Estimated tax penalty"),
)

TAXABLE_INCOME_LINES = {"12", "13a", "13b", "13c", "14", "15"}
TAX_LINES = {"3a", "16"}
SETTLEMENT_LINES = {
    "17", "18", "19", "20", "21", "22", "23a", "23b", "23c", "23d",
    "24", "25a", "25b", "25c", "25d", "25e", "25f", "25g", "26", "27",
    "28", "29", "30", "31", "32", "33", "34", "35a", "36", "37", "38",
}


def _amount(line, value):
    if value is None:
        _refused(line, "Form 1040-NR output contains a missing amount.",
                 "Recalculate the reviewed Form 1040-NR result before printing.")
    try:
        return f"{Decimal(value):.2f}"
    except Exception:
        _refused(line, "Form 1040-NR output contains an invalid amount.",
                 "Recalculate the reviewed Form 1040-NR result before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict):
        _refused("result", "A reviewed Form 1040-NR result is required.",
                 "Provide the reviewed Form 1040-NR result before printing.")
    if "lines" in result:
        if not isinstance(result.get("lines"), dict) or not isinstance(result.get("income_lines"), dict):
            _refused("result", "Composed Form 1040-NR output must include income_lines and lines objects.",
                     "Recalculate the reviewed Form 1040-NR result before printing.")
        values = {**result["income_lines"], **result["lines"]}
        supplied = set(result["lines"])
        if supplied & TAXABLE_INCOME_LINES and not TAXABLE_INCOME_LINES <= supplied:
            _refused("12-15", "Composed Form 1040-NR output has an incomplete lines 12-15 group.",
                     "Recalculate Form 1040-NR lines 12-15 before printing.")
        if "16" in supplied and not (TAXABLE_INCOME_LINES | TAX_LINES) <= supplied:
            _refused("12-16", "Composed Form 1040-NR output is missing deduction, taxable-income, qualified-dividend, or tax lines.",
                     "Recalculate Form 1040-NR lines 12-16 before printing.")
        if supplied & SETTLEMENT_LINES and not SETTLEMENT_LINES <= supplied:
            _refused("17-38", "Composed Form 1040-NR output has an incomplete settlement line group.",
                     "Recalculate Form 1040-NR lines 17-38 before printing.")
    else:
        values = result
    required = {key for key, _ in LINE_CAPTIONS} | {"non_effectively_connected"}
    missing = sorted(required - set(values))
    if missing:
        _refused("result", "Reviewed Form 1040-NR result is missing line(s): " + ", ".join(missing),
                 "Recalculate the reviewed Form 1040-NR result before printing.")
    if fileable:
        _refused("output format", "This text summary is not an official fileable Form 1040-NR layout.",
                 "Use this output for review only; implement and verify the official form package before filing.")
    out = ["DRAFT - NOT FOR FILING. Reviewed Form 1040-NR line summary."]
    out += ["Form 1040-NR (2025)", "-" * 78]
    captions = (*LINE_CAPTIONS[:10], EXTENDED_LINE_CAPTIONS[0],
                *LINE_CAPTIONS[10:], *EXTENDED_LINE_CAPTIONS[1:])
    for line, caption in captions:
        if line in values:
            out.append(f"  Line {line:>2}  {caption:<54} {_amount(line, values[line]):>12}")
    out.append(f"  Non-ECI  Non-effectively connected income{'':<25} {_amount('non-ECI', values['non_effectively_connected']):>12}")
    return "\n".join(out) + "\n"
