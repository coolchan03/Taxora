"""Printable line summary and attachments list for Form 1040 (2024).

Captions are the printed 2024 Form 1040 caption text, taken from
references/federal/irs/2024/f1040--2024.pdf (sha256
0a7a54354283044c...).  Line ids differ from 2025: 2024 has line 7 (not 7a),
line 11 (not 11a/11b), lines 12 and 13 with line 14 = 12 + 13 (no Schedule
1-A lines 13b/14), line 27 (not 27a), and line 30 is "Reserved for future
use" and is refused.

Refusals (never invented, never zeroed):
- a supplied line not in the printed 2024 caption table -> UnknownLineError
- line 30 (reserved) -> UnknownLineError
- a supplied line with no amount -> MissingAmountError
- an extra attachment not in the 2024 catalog -> UnknownAttachmentError
- an attachment from 2025 (Schedule 1-A) -> UnknownAttachmentError
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.money import amount, money
from .diagnostics import refuse

TAX_YEAR = 2024

# Printed 2024 Form 1040 caption table, in printed order (line 30 is reserved).
LINE_CAPTIONS = (
    ("1a", "Total amount from Form(s) W-2, box 1 (see instructions)"),
    ("1b", "Household employee wages not reported on Form(s) W-2"),
    ("1c", "Tip income not reported on line 1a (see instructions)"),
    ("1d", "Medicaid waiver payments not reported on Form(s) W-2 (see instructions)"),
    ("1e", "Taxable dependent care benefits from Form 2441, line 26"),
    ("1f", "Employer-provided adoption benefits from Form 8839, line 29"),
    ("1g", "Wages from Form 8919, line 6"),
    ("1h", "Other earned income (see instructions)"),
    ("1i", "Nontaxable combat pay election (see instructions)"),
    ("1z", "Add lines 1a through 1h"),
    ("2a", "Tax-exempt interest"),
    ("2b", "Taxable interest"),
    ("3a", "Qualified dividends"),
    ("3b", "Ordinary dividends"),
    ("4a", "IRA distributions"),
    ("4b", "Taxable amount"),
    ("5a", "Pensions and annuities"),
    ("5b", "Taxable amount"),
    ("6a", "Social security benefits"),
    ("6b", "Taxable amount"),
    ("7", "Capital gain or (loss). Attach Schedule D if required"),
    ("8", "Additional income from Schedule 1, line 10"),
    ("9", "Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7, and 8. This is your total income"),
    ("10", "Adjustments to income from Schedule 1, line 26"),
    ("11", "Subtract line 10 from line 9. This is your adjusted gross income"),
    ("12", "Standard deduction or itemized deductions (from Schedule A)"),
    ("13", "Qualified business income deduction from Form 8995 or Form 8995-A"),
    ("14", "Add lines 12 and 13"),
    ("15", "Subtract line 14 from line 11. If zero or less, enter -0-. This is your taxable income"),
    ("16", "Tax (see instructions). Check if any from Form(s): 1 8814 2 4972 3"),
    ("17", "Amount from Schedule 2, line 3"),
    ("18", "Add lines 16 and 17"),
    ("19", "Child tax credit or credit for other dependents from Schedule 8812"),
    ("20", "Amount from Schedule 3, line 8"),
    ("21", "Add lines 19 and 20"),
    ("22", "Subtract line 21 from line 18. If zero or less, enter -0-"),
    ("23", "Other taxes, including self-employment tax, from Schedule 2, line 21"),
    ("24", "Add lines 22 and 23. This is your total tax"),
    ("25a", "Federal income tax withheld from: Form(s) W-2"),
    ("25b", "Federal income tax withheld from: Form(s) 1099"),
    ("25c", "Federal income tax withheld from: Other forms (see instructions)"),
    ("25d", "Add lines 25a through 25c"),
    ("26", "2024 estimated tax payments and amount applied from 2023 return"),
    ("27", "Earned income credit (EIC)"),
    ("28", "Additional child tax credit from Schedule 8812"),
    ("29", "American opportunity credit from Form 8863, line 8"),
    ("31", "Amount from Schedule 3, line 15"),
    ("32", "Add lines 27, 28, 29, and 31. These are your total other payments and refundable credits"),
    ("33", "Add lines 25d, 26, and 32. These are your total payments"),
    ("34", "If line 33 is more than line 24, subtract line 24 from line 33. This is the amount you overpaid"),
    ("35a", "Amount of line 34 you want refunded to you. If Form 8888 is attached, check here"),
    ("36", "Amount of line 34 you want applied to your 2025 estimated tax"),
    ("37", "Subtract line 33 from line 24. This is the amount you owe"),
    ("38", "Estimated tax penalty (see instructions)"),
)
RESERVED_LINES = {"30"}

# Printed attachment titles with their 2024 Attachment Sequence No. (read from
# each pinned 2024 PDF header).  Schedule 1-A does not exist for 2024.
ATTACHMENT_TITLES = {
    "Schedule 1": ("01", "Additional Income and Adjustments to Income"),
    "Schedule 2": ("02", "Additional Taxes"),
    "Schedule 3": ("03", "Additional Credits and Payments"),
    "Schedule A": ("07", "Itemized Deductions"),
    "Schedule B": ("08", "Interest and Ordinary Dividends"),
    "Schedule C": ("09", "Profit or Loss From Business"),
    "Schedule D": ("12", "Capital Gains and Losses"),
    "Form 8949": ("12", "Sales and Other Dispositions of Capital Assets"),
    "Schedule E": ("13", "Supplemental Income and Loss"),
    "Schedule SE": ("17", "Self-Employment Tax"),
    "Schedule 8812": ("47", "Credits for Qualifying Children and Other Dependents"),
    "Form 6251": ("32", "Alternative Minimum Tax - Individuals"),
    "Form 8960": ("72", "Net Investment Income Tax - Individuals, Estates, and Trusts"),
    "Form 8995": ("55", "Qualified Business Income Deduction - Simplified Computation"),
    "Form 8995-A": ("55", "Qualified Business Income Deduction"),
    "Schedule F": ("14", "Profit or Loss From Farming"),
    "Form 8889": ("52", "Health Savings Accounts (HSAs)"),
    "Form 7206": ("206", "Self-Employed Health Insurance Deduction"),
    "Form 8824": ("109", "Like-Kind Exchanges (and section 1043 conflict-of-interest sales)"),
    "Form 4684": ("26", "Casualties and Thefts"),
}

ATTACHMENT_SOURCES = {name: f"f{key}--2024.pdf" for name, key in (
    ("Schedule 1", "1040s1"), ("Schedule 2", "1040s2"), ("Schedule 3", "1040s3"),
    ("Schedule A", "1040sa"), ("Schedule B", "1040sb"), ("Schedule C", "1040sc"),
    ("Schedule D", "1040sd"), ("Form 8949", "8949"), ("Schedule E", "1040se"),
    ("Schedule SE", "1040sse"), ("Schedule 8812", "1040s8"), ("Form 6251", "6251"),
    ("Form 8960", "8960"), ("Form 8995", "8995"), ("Form 8995-A", "8995a"),
    ("Schedule F", "1040sf"), ("Form 8889", "8889"), ("Form 7206", "7206"),
    ("Form 8824", "8824"), ("Form 4684", "4684"),
)}

# Lines whose printed caption names a schedule or form: nonzero value requires it.
ATTACHMENT_TRIGGERS = {
    "Schedule 1": ("8", "10"),
    "Schedule 2": ("17", "23"),
    "Schedule 3": ("20", "31"),
    "Schedule 8812": ("19", "28"),
}


class UnknownLineError(DiagnosticError):
    pass


class MissingAmountError(DiagnosticError):
    pass


class MissingCaptionError(DiagnosticError):
    pass


class UnknownAttachmentError(DiagnosticError):
    pass


class PrintLine(tuple):
    __slots__ = ()

    def __new__(cls, line, caption, amount_text):
        return tuple.__new__(cls, (line, caption, amount_text))

    line = property(lambda self: self[0])
    caption = property(lambda self: self[1])
    amount = property(lambda self: self[2])


def _refused(error, line, message, fix):
    raise error(make("blocker", "Form 1040", line, message, fix))


def _validate_reconciliations(values):
    checks = (
        ("1z", ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h"),
         lambda a: sum(a), "Form 1040 line 1z does not reconcile to lines 1a through 1h."),
        ("9", ("1z", "2b", "3b", "4b", "5b", "6b", "7", "8"),
         lambda a: sum(a), "Form 1040 line 9 does not reconcile to the reported income lines."),
        ("11", ("9", "10"), lambda a: a[0] - a[1],
         "Form 1040 line 11 does not reconcile to line 9 less line 10."),
        ("14", ("12", "13"), lambda a: sum(a),
         "Form 1040 line 14 does not reconcile to lines 12 and 13."),
        ("15", ("11", "14"), lambda a: max(a[0] - a[1], money("0")),
         "Form 1040 line 15 does not reconcile to line 11 less line 14."),
        ("18", ("16", "17"), lambda a: sum(a),
         "Form 1040 line 18 does not reconcile to lines 16 and 17."),
        ("21", ("19", "20"), lambda a: sum(a),
         "Form 1040 line 21 does not reconcile to lines 19 and 20."),
        ("22", ("18", "21"), lambda a: max(a[0] - a[1], money("0")),
         "Form 1040 line 22 does not reconcile to line 18 less line 21."),
        ("24", ("22", "23"), lambda a: sum(a),
         "Form 1040 line 24 does not reconcile to lines 22 and 23."),
        ("25d", ("25a", "25b", "25c"), lambda a: sum(a),
         "Form 1040 line 25d does not reconcile to withholding components."),
        ("32", ("27", "28", "29", "31"), lambda a: sum(a),
         "Form 1040 line 32 does not reconcile to lines 27, 28, 29 and 31."),
        ("33", ("25d", "26", "32"), lambda a: sum(a),
         "Form 1040 line 33 does not reconcile to total payments components."),
        ("34", ("33", "24"), lambda a: max(a[0] - a[1], money("0")),
         "Form 1040 line 34 does not reconcile to payments over total tax."),
        ("37", ("24", "33"), lambda a: max(a[0] - a[1], money("0")),
         "Form 1040 line 37 does not reconcile to total tax over payments."),
    )
    for target, components, calculate, message in checks:
        if target not in values or any(line not in values for line in components):
            continue
        try:
            amounts = [money(values[line]) for line in components]
            expected = calculate(amounts)
            actual = money(values[target])
        except (TypeError, ValueError):
            continue
        if actual != expected:
            _refused(MissingAmountError, target, message,
                     "Reconcile the supplied 2024 Form 1040 component lines before printing.")
    if all(line in values for line in ("34", "35a", "36")):
        try:
            overpaid, refund, applied = (money(values[line]) for line in ("34", "35a", "36"))
        except (TypeError, ValueError):
            return
        if refund < 0 or applied < 0 or refund + applied > overpaid:
            _refused(MissingAmountError, "35a/36",
                     "Form 1040 refund and estimated-tax application exceed line 34 overpayment.",
                     "Reconcile lines 34, 35a, and 36 before printing.")


def render_lines(values, captions=LINE_CAPTIONS):
    """Return PrintLine rows for supplied 2024 line ids, in printed order."""
    table = dict(captions)
    if not isinstance(values, dict):
        _refused(MissingAmountError, "values", "Form 1040 print values must be a mapping.",
                 "Provide reviewed 2024 Form 1040 line amounts before printing.")
    for line in values:
        if line not in dict(LINE_CAPTIONS):
            message = (f"Line {line!r} is reserved for future use on the 2024 Form 1040."
                       if line in RESERVED_LINES else
                       f"Line {line!r} has no printed 2024 Form 1040 caption.")
            _refused(UnknownLineError, line, message,
                     "Use a line from the verified 2024 Form 1040 caption table.")
    _validate_reconciliations(values)
    rows = []
    for line, _ in LINE_CAPTIONS:
        if line not in values:
            continue
        raw = values[line]
        if raw is None:
            _refused(MissingAmountError, line, f"Line {line} has no amount; refusing to print zero.",
                     "Enter a reviewed amount explicitly, including zero when applicable.")
        if line not in table:
            _refused(MissingCaptionError, line, f"Line {line} has no caption in the supplied table.",
                     "Supply a verified caption table before printing.")
        rows.append(PrintLine(line, table[line], amount(money(raw))))
    return rows


def required_attachments(values, extra=(), titles=ATTACHMENT_TITLES):
    """Return 2024 attachment names in printed sequence order."""
    if titles is ATTACHMENT_TITLES and set(titles) != set(ATTACHMENT_SOURCES):
        raise refuse('Form 1040', 'n/a', "Form 1040 attachment titles and sources must cover the same catalog.", "Form 1040 attachment titles and sources must cover the same catalog.")
    names = set()
    for name, lines in ATTACHMENT_TRIGGERS.items():
        for line in lines:
            raw = values.get(line)
            if raw is not None and money(raw) != 0:
                names.add(name)
    for name in extra:
        if name not in ATTACHMENT_SOURCES:
            _refused(UnknownAttachmentError, "attachments",
                     f"{name!r} is not in the 2024 attachment catalog.",
                     "Choose an attachment from the verified 2024 catalog (Schedule 1-A is 2025 only).")
        names.add(name)
    for name in names:
        if name not in titles:
            _refused(MissingCaptionError, "attachments",
                     f"Attachment {name!r} has no printed title.",
                     "Supply a verified printed title before assembling the package.")
    return sorted(names, key=lambda n: ATTACHMENT_TITLES[n][0])
