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
from taxora.diagnostics import DiagnosticError, make
from .diagnostics import refuse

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
    "Form 8960": ("72", "Net Investment Income Tax - Individuals, Estates, and Trusts"),
    "Form 8995": ("55", "Qualified Business Income Deduction - Simplified Computation"),
    "Form 8995-A": ("55A", "Qualified Business Income Deduction"),
}

ATTACHMENT_SOURCES = {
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
}

# Lines whose printed caption names a schedule or form: nonzero value requires it.
ATTACHMENT_TRIGGERS = {
    "Schedule 1": ("8", "10"),
    "Schedule 1-A": ("13b",),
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


def validate_attachment_catalog(titles=ATTACHMENT_TITLES, sources=ATTACHMENT_SOURCES):
    """Validate the reviewed 2025 attachment title/source catalog."""
    if not isinstance(titles, dict) or not isinstance(sources, dict) or set(titles) != set(sources):
        raise refuse('Form 1040', 'n/a', "Form 1040 attachment titles and sources must cover the same catalog.", "Form 1040 attachment titles and sources must cover the same catalog.")
    sequences = set()
    for name, entry in titles.items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(entry, tuple)
                or len(entry) != 2 or not isinstance(entry[0], str) or not entry[0].strip()
                or not isinstance(entry[1], str) or not entry[1].strip()):
            raise refuse('Form 1040', 'n/a', "Form 1040 attachment catalog contains an invalid title entry.", "Form 1040 attachment catalog contains an invalid title entry.")
        if entry[0] in sequences:
            raise refuse('Form 1040', 'n/a', "Form 1040 attachment catalog contains duplicate sequence numbers.", "Form 1040 attachment catalog contains duplicate sequence numbers.")
        sequences.add(entry[0])
        if not isinstance(sources[name], str) or not sources[name].strip():
            raise refuse('Form 1040', 'n/a', "Form 1040 attachment catalog contains an invalid source entry.", "Form 1040 attachment catalog contains an invalid source entry.")
    return True


def _refused(error, line, message, fix):
    raise error(make("blocker", "Form 1040", line, message, fix))


def _validate_reconciliations(values):
    checks = (
        ("1z", ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h"),
         lambda amounts: sum(amounts),
         "Form 1040 line 1z does not reconcile to lines 1a through 1h."),
        ("9", ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8"),
         lambda amounts: sum(amounts),
         "Form 1040 line 9 does not reconcile to the reported income lines."),
        ("11a", ("9", "10"),
         lambda amounts: amounts[0] - amounts[1],
         "Form 1040 line 11a does not reconcile to line 9 less line 10."),
        ("11b", ("11a",),
         lambda amounts: amounts[0],
         "Form 1040 line 11b does not reconcile to line 11a."),
        ("14", ("12e", "13a", "13b"),
         lambda amounts: sum(amounts),
         "Form 1040 line 14 does not reconcile to lines 12e, 13a, and 13b."),
        ("15", ("11b", "14"),
         lambda amounts: max(amounts[0] - amounts[1], money("0")),
         "Form 1040 line 15 does not reconcile to adjusted gross income less deductions."),
        ("18", ("16", "17"),
         lambda amounts: sum(amounts),
         "Form 1040 line 18 does not reconcile to lines 16 and 17."),
        ("21", ("19", "20"),
         lambda amounts: sum(amounts),
         "Form 1040 line 21 does not reconcile to lines 19 and 20."),
        ("22", ("18", "21"),
         lambda amounts: max(amounts[0] - amounts[1], money("0")),
         "Form 1040 line 22 does not reconcile to lines 18 and 21."),
        ("24", ("22", "23"),
         lambda amounts: sum(amounts),
         "Form 1040 line 24 does not reconcile to lines 22 and 23."),
        ("25d", ("25a", "25b", "25c"),
         lambda amounts: sum(amounts),
         "Form 1040 line 25d does not reconcile to lines 25a through 25c."),
        ("32", ("27a", "28", "29", "30", "31"),
         lambda amounts: sum(amounts),
         "Form 1040 line 32 does not reconcile to the other payments and credits."),
        ("33", ("25d", "26", "32"),
         lambda amounts: sum(amounts),
         "Form 1040 line 33 does not reconcile to total payments components."),
        ("34", ("33", "24"),
         lambda amounts: max(amounts[0] - amounts[1], money("0")),
         "Form 1040 line 34 does not reconcile to payments over total tax."),
        ("37", ("24", "33"),
         lambda amounts: max(amounts[0] - amounts[1], money("0")),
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
                     "Reconcile the supplied Form 1040 component lines before printing.")
    if all(line in values for line in ("34", "35a", "36")):
        try:
            overpaid, refund, applied = (money(values[line]) for line in ("34", "35a", "36"))
        except (TypeError, ValueError):
            return
        if refund < 0 or applied < 0 or refund + applied > overpaid:
            _refused(MissingAmountError, "35a/36",
                     "Form 1040 refund and estimated-tax application exceed line 34 overpayment.",
                     "Reconcile lines 34, 35a, and 36 before printing.")


def _sequence_key(name):
    seq = ATTACHMENT_TITLES[name][0]
    return (int(seq.rstrip("A")), seq.endswith("A"))


def render_lines(values, captions=LINE_CAPTIONS):
    """Return PrintLine rows for the supplied lines, in printed order.

    values maps printed line ids (for example "8", "25d") to money strings or ints.
    Only supplied lines are printed; no line is filled in.
    """
    table = dict(captions)
    if not isinstance(values, dict):
        _refused(MissingAmountError, "values", "Form 1040 print values must be a mapping.",
                 "Provide reviewed Form 1040 line amounts before printing.")
    for line in values:
        if line not in dict(LINE_CAPTIONS):
            _refused(UnknownLineError, line, f"Line {line!r} has no printed Form 1040 caption.",
                     "Use a line from the verified 2025 Form 1040 caption table.")
    rows = []
    _validate_reconciliations(values)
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
    """Return attachment names: line-triggered ones plus caller-named extras, in printed sequence order."""
    if titles is ATTACHMENT_TITLES:
        validate_attachment_catalog(titles, ATTACHMENT_SOURCES)
    names = set()
    for name, lines in ATTACHMENT_TRIGGERS.items():
        for line in lines:
            raw = values.get(line)
            if raw is not None and money(raw) != 0:
                names.add(name)
    for name in extra:
        if name not in ATTACHMENT_SOURCES:
            _refused(UnknownAttachmentError, "attachments", f"{name!r} is not in the attachment catalog.",
                     "Choose an attachment from the verified 2025 catalog.")
        names.add(name)
    for name in names:
        if name not in titles:
            _refused(MissingCaptionError, "attachments", f"Attachment {name!r} has no printed title.",
                     "Supply a verified printed title before assembling the package.")
    return sorted(names, key=_sequence_key)


def render(values, extra=(), fileable=False, readiness=None):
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
    if readiness is not None:
        if not isinstance(readiness, dict) or readiness.get("schema") != "taxora/filing-readiness/1":
            _refused(MissingAmountError, "readiness", "A Taxora filing-readiness report is required.",
                     "Run the filing-readiness gate and pass its report to render.")
        out.append("-" * 78)
        out.append("Filing readiness")
        out.append(f"Status: {readiness.get('status', 'blocked').upper()} - {readiness.get('summary', '')}")
        out.append(f"Blockers: {readiness.get('blocker_count', 0)}  Warnings: {readiness.get('warning_count', 0)}")
    return "\n".join(out) + "\n"
