"""Printable line summary and attachments list for Form 1040 (2025).

Captions are the printed 2025 Form 1040 caption text, taken from f1040--2025.pdf
(IRS prior-year PDF, sha256 3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982),
with dot leaders and extra whitespace removed. Attachment titles and printed sequence
numbers come from the 2025 schedule and form PDFs named in ATTACHMENT_SOURCES.

Refusals (never invented, never zeroed):
- a supplied line that is not in the printed caption table -> UnknownLineError
- a supplied line with no amount (None) -> MissingAmountError
- a line or attachment with no printed caption/title -> MissingCaptionError
- an extra attachment that is not in the catalog -> UnknownAttachmentError

Attachments that a line value requires are derived only from the printed "from Schedule N"
references on the lines listed in ATTACHMENT_TRIGGERS. Conditional attachments (Schedule A,
B, C, D, E, SE, Forms 8949, 8960, 6251, 8995, 8995-A) must be named by the caller in `extra`.
Form 8960 sequence 72 and title are from f8960--2025.pdf.
This module does not decide whether they are required.
"""
from decimal import Decimal

from taxora.money import money, amount

TAX_YEAR = 2025

# Printed 2025 Form 1040 caption table, in printed order.
LINE_CAPTIONS = (
    ("1a", "Total amount from Form(s) W-2, box 1 (see instructions)"),
    ("1b", "Household employee wages not reported on Form(s) W-2"),
    ("1c", "Tip income not reported on line 1a (see instructions)"),
    ("1d", "Medicaid waiver payments not reported on Form(s) W-2 (see instructions)"),
    ("1e", "Taxable dependent care benefits from Form 2441, line 26"),
    ("1f", "Employer-provided adoption benefits from Form 8839, line 31"),
    ("1g", "Wages from Form 8919, line 6"),
    ("1h", "Other earned income (see instructions). Enter type and amount:"),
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
    ("7a", "Capital gain or (loss). Attach Schedule D if required"),
    ("8", "Additional income from Schedule 1, line 10"),
    ("9", "Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a, and 8. This is your total income"),
    ("10", "Adjustments to income from Schedule 1, line 26"),
    ("11a", "Subtract line 10 from line 9. This is your adjusted gross income"),
    ("11b", "Amount from line 11a (adjusted gross income)"),
    ("12e", "Standard deduction or itemized deductions (from Schedule A)"),
    ("13a", "Qualified business income deduction from Form 8995 or Form 8995-A"),
    ("13b", "Additional deductions from Schedule 1-A, line 38"),
    ("14", "Add lines 12e, 13a, and 13b"),
    ("15", "Subtract line 14 from line 11b. If zero or less, enter -0-. This is your taxable income"),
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
    ("26", "2025 estimated tax payments and amount applied from 2024 return"),
    ("27a", "Earned income credit (EIC)"),
    ("27b", "Clergy filing Schedule SE (see instructions)"),
    ("28", "Additional child tax credit (ACTC) from Schedule 8812. If you do not want to claim the ACTC, check here"),
    ("29", "American opportunity credit from Form 8863, line 8"),
    ("30", "Refundable adoption credit from Form 8839, line 13"),
    ("31", "Amount from Schedule 3, line 15"),
    ("32", "Add lines 27a, 28, 29, 30, and 31. These are your total other payments and refundable credits"),
    ("33", "Add lines 25d, 26, and 32. These are your total payments"),
    ("34", "If line 33 is more than line 24, subtract line 24 from line 33. This is the amount you overpaid"),
    ("35a", "Amount of line 34 you want refunded to you. If Form 8888 is attached, check here"),
    ("36", "Amount of line 34 you want applied to your 2026 estimated tax"),
    ("37", "Subtract line 33 from line 24. This is the amount you owe."),
    ("38", "Estimated tax penalty (see instructions)"),
)

# Printed attachment titles, in printed attachment sequence order. Each value is
# (printed sequence number, printed title). Two-line titles are joined with " - ".
ATTACHMENT_TITLES = {
    "Schedule 1": ("01", "Additional Income and Adjustments to Income"),
    "Schedule 1-A": ("1A", "Additional Deductions"),
    "Schedule 2": ("02", "Additional Taxes"),
    "Schedule 3": ("03", "Additional Credits and Payments"),
    "Schedule A": ("07", "Itemized Deductions"),
    "Schedule B": ("08", "Interest and Ordinary Dividends"),
    "Schedule C": ("09", "Profit or Loss From Business"),
    "Schedule D": ("12", "Capital Gains and Losses"),
    "Form 8949": ("12A", "Sales and Other Dispositions of Capital Assets"),
    "Schedule E": ("13", "Supplemental Income and Loss"),
    "Schedule SE": ("17", "Self-Employment Tax"),
    "Schedule 8812": ("47", "Credits for Qualifying Children and Other Dependents"),
    "Form 6251": ("32", "Alternative Minimum Tax - Individuals"),
    "Form 5329": ("29", "Additional Taxes on Qualified Plans (Including IRAs) and Other Tax-Favored Accounts"),
    "Schedule EIC": ("43", "Earned Income Credit"),
    "Form 8960": ("72", "Net Investment Income Tax - Individuals, Estates, and Trusts"),
    "Form 8995": ("55", "Qualified Business Income Deduction - Simplified Computation"),
    "Form 8995-A": ("55A", "Qualified Business Income Deduction"),
    "Form 1116": ("19", "Foreign Tax Credit"),
    "Form 8863": ("50", "Education Credits (American Opportunity and Lifetime Learning Credits)"),
    "Schedule F": ("14", "Profit or Loss From Farming"),
    "Schedule H": ("44", "Household Employment Taxes"),
    "Schedule J": ("20", "Income Averaging for Individuals With Income From Farming or Fishing"),
    "Schedule R": ("16", "Credit for the Elderly or the Disabled"),
    "Form 2441": ("21", "Child and Dependent Care Expenses"),
    "Form 4797": ("27", "Sales of Business Property"),
    "Form 8829": ("176", "Expenses for Business Use of Your Home"),
    "Form 4562": ("179", "Depreciation and Amortization"),
    "Form 8582": ("858", "Passive Activity Loss Limitations"),
    "Form 8889": ("52", "Health Savings Accounts (HSAs)"),
    "Form 8959": ("71", "Additional Medicare Tax"),
    "Form 8962": ("73", "Premium Tax Credit (PTC)"),
}

ATTACHMENT_SOURCES = {
    "Form 5329": "f5329--2025.pdf",
    "Form 1116": "f1116--2025.pdf",
    "Form 8863": "f8863--2025.pdf",
    "Schedule EIC": "f1040sei--2025.pdf",
    "Schedule 1": "f1040s1--2025.pdf",
    "Schedule 1-A": "f1040s1a--2025.pdf",
    "Schedule 2": "f1040s2--2025.pdf",
    "Schedule 3": "f1040s3--2025.pdf",
    "Schedule A": "f1040sa--2025.pdf",
    "Schedule B": "f1040sb--2025.pdf",
    "Schedule C": "f1040sc--2025.pdf",
    "Schedule D": "f1040sd--2025.pdf",
    "Form 8949": "f8949--2025.pdf",
    "Schedule E": "f1040se--2025.pdf",
    "Schedule SE": "f1040sse--2025.pdf",
    "Schedule 8812": "f1040s8--2025.pdf",
    "Form 6251": "f6251--2025.pdf",
    "Form 8960": "f8960--2025.pdf",
    "Form 8995": "f8995--2025.pdf",
    "Form 8995-A": "f8995a--2025.pdf",
    "Schedule F": "f1040sf--2025.pdf",
    "Schedule H": "f1040sh--2025.pdf",
    "Schedule J": "f1040sj--2025.pdf",
    "Schedule R": "f1040sr--2025.pdf",
    "Form 2441": "f2441--2025.pdf",
    "Form 4797": "f4797--2025.pdf",
    "Form 8829": "f8829--2025.pdf",
    "Form 4562": "f4562--2025.pdf",
    "Form 8582": "f8582--2025.pdf",
    "Form 8889": "f8889--2025.pdf",
    "Form 8959": "f8959--2025.pdf",
    "Form 8962": "f8962--2025.pdf",
}

# Lines whose printed caption names a schedule or form: nonzero value requires it.
ATTACHMENT_TRIGGERS = {
    "Schedule 1": ("8", "10"),
    "Schedule 1-A": ("13b",),
    "Schedule 2": ("17", "23"),
    "Schedule 3": ("20", "31"),
    "Schedule 8812": ("19", "28"),
    # Verified against the printed captions (2025 PDFs). Dotted keys name the printed line of the
    # schedule or form in the caption: schedule1.4 = Schedule 1 line 4, and so on.
    "Schedule F": ("schedule1.6",),         # Schedule 1 line 6 "Attach Schedule F"
    "Schedule H": ("schedule2.9",),         # Schedule 2 line 9 "Attach Schedule H"
    "Form 8959": ("schedule2.11",),         # Schedule 2 line 11 "Attach Form 8959"
    "Form 8962": ("schedule3.9",),          # Schedule 3 line 9 "Attach Form 8962"
    "Form 2441": ("schedule3.2",),          # Schedule 3 line 2 "Attach Form 2441"
    "Schedule R": ("schedule3.6d",),        # Schedule 3 line 6d "Attach Schedule R"
    "Form 4797": ("schedule1.4",),          # Schedule 1 line 4 "Check if any from Form(s): 4797"
    "Form 8889": ("schedule1.13", "schedule1.8f"),  # Schedule 1 line 13 "Attach Form 8889"; line 8f income
    "Form 8829": ("schedulec.30",),         # Schedule C line 30 "Attach Form 8829 unless simplified"
}
# Caller-declared only (no printed caption names a trigger line): Schedule J (1040 line 16 caption names
# Forms 8814 and 4972 only; farm averaging is a caller answer), Form 4562 (depreciation, per the instructions)
# and Form 8582 (Schedule E "attach if required" is conditional on the passive-loss answer).
CALLER_DECLARED_ATTACHMENTS = ("Schedule J", "Form 4562", "Form 8582")


class UnknownLineError(ValueError):
    pass


class MissingAmountError(ValueError):
    pass


class MissingCaptionError(ValueError):
    pass


class UnknownAttachmentError(ValueError):
    pass


class PrintLine(tuple):
    __slots__ = ()

    def __new__(cls, line, caption, amount_text):
        return tuple.__new__(cls, (line, caption, amount_text))

    line = property(lambda self: self[0])
    caption = property(lambda self: self[1])
    amount = property(lambda self: self[2])


def _sequence_key(name):
    seq = ATTACHMENT_TITLES[name][0]
    return (int(seq.rstrip("A")), seq.endswith("A"))


def render_lines(values, captions=LINE_CAPTIONS):
    """Return PrintLine rows for the supplied lines, in printed order.

    values maps printed line ids (for example "8", "25d") to money strings or ints.
    Only supplied lines are printed; no line is filled in.
    """
    table = dict(captions)
    for line in values:
        if line not in dict(LINE_CAPTIONS):
            raise UnknownLineError(f"Line {line!r} has no printed Form 1040 caption.")
    rows = []
    for line, _ in LINE_CAPTIONS:
        if line not in values:
            continue
        raw = values[line]
        if raw is None:
            raise MissingAmountError(f"Line {line} has no amount; refusing to print zero.")
        if line not in table:
            raise MissingCaptionError(f"Line {line} has no caption in the supplied table.")
        rows.append(PrintLine(line, table[line], amount(money(raw))))
    return rows


def required_attachments(values, extra=(), titles=ATTACHMENT_TITLES):
    """Return attachment names: line-triggered ones plus caller-named extras, in printed sequence order."""
    names = set()
    for name, lines in ATTACHMENT_TRIGGERS.items():
        for line in lines:
            raw = values.get(line)
            if raw is not None and money(raw) != 0:
                names.add(name)
    for name in extra:
        if name not in ATTACHMENT_SOURCES:
            raise UnknownAttachmentError(f"{name!r} is not in the attachment catalog.")
        names.add(name)
    for name in names:
        if name not in titles:
            raise MissingCaptionError(f"Attachment {name!r} has no printed title.")
    return sorted(names, key=_sequence_key)


def render(values, extra=(), fileable=False):
    """Return printable text. Marks DRAFT unless fileable; this does not decide filing."""
    out = []
    if not fileable:
        out.append("DRAFT - NOT FOR FILING. Conditional attachments are named by the caller, not validated here.")
    out.append(f"Form 1040 (2025) - printed line summary")
    out.append("-" * 78)
    for row in render_lines(values):
        out.append(f"{row.line:>4}  {row.caption:<60} {row.amount:>14}")
    out.append("-" * 78)
    out.append("Attachments")
    for name in required_attachments(values, extra):
        seq, title = ATTACHMENT_TITLES[name]
        out.append(f"  {name} (Sequence No. {seq}) - {title}")
    return "\n".join(out) + "\n"
