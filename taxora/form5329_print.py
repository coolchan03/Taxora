"""Printable line summary for Form 5329 (2025), Additional Taxes on Qualified Plans
(Including IRAs) and Other Tax-Favored Accounts. Attachment Sequence No. 29.

Captions are the printed 2025 text from f5329--2025.pdf (reference tree
references/federal/irs/2025), with dot leaders and page wrapping removed. Lines are printed
in form order. Only lines the caller supplies are printed; nothing is filled in or zeroed.

Refusals (never invented, never zeroed):
- a supplied line that is not on the printed form -> UnknownLineError
- a supplied line with no amount (None) -> MissingAmountError

This module prints values computed by taxora.form5329; it does not decide whether the form
is required or whether the tax is reported directly on Schedule 2. Review-only.
"""
from taxora.money import money, amount
from taxora.diagnostics import DiagnosticError, make

TAX_YEAR = 2025
SEQUENCE_NO = "29"
TITLE = "Additional Taxes on Qualified Plans (Including IRAs) and Other Tax-Favored Accounts"

# Printed 2025 Form 5329 line captions, in printed order.
LINE_CAPTIONS = (
    ("1", "Early distributions includible in income (see instructions). For Roth IRA distributions, see instructions"),
    ("2", "Early distributions included on line 1 that are not subject to the additional tax (see instructions). Enter the appropriate exception number from the instructions"),
    ("3", "Amount subject to additional tax. Subtract line 2 from line 1"),
    ("4", "Additional tax. Enter 10% (0.10) of line 3. Include this amount on Schedule 2 (Form 1040), line 8"),
    ("5", "Distributions included in income from a Coverdell ESA, a QTP, or an ABLE account"),
    ("6", "Distributions included on line 5 that are not subject to the additional tax (see instructions)"),
    ("7", "Amount subject to additional tax. Subtract line 6 from line 5"),
    ("8", "Additional tax. Enter 10% (0.10) of line 7. Include this amount on Schedule 2 (Form 1040), line 8"),
    ("9", "Enter your excess contributions from line 16 of your 2024 Form 5329. See instructions. If zero, go to line 15"),
    ("10", "If your traditional IRA contributions for 2025 are less than your maximum allowable contribution, see instructions. Otherwise, enter -0-"),
    ("11", "2025 traditional IRA distributions included in income (see instructions)"),
    ("12", "2025 distributions of prior year excess contributions to traditional IRAs (see instructions)"),
    ("13", "Add lines 10, 11, and 12"),
    ("14", "Prior year excess contributions. Subtract line 13 from line 9. If zero or less, enter -0-"),
    ("15", "Excess contributions for 2025 (see instructions)"),
    ("16", "Total excess contributions. Add lines 14 and 15"),
    ("17", "Additional tax. Enter 6% (0.06) of the smaller of line 16 or the value of your traditional IRAs on December 31, 2025 (including 2025 contributions made in 2026). Include this amount on Schedule 2 (Form 1040), line 8"),
    ("18", "Enter your excess contributions from line 24 of your 2024 Form 5329. See instructions. If zero, go to line 23"),
    ("19", "If your Roth IRA contributions for 2025 are less than your maximum allowable contribution, see instructions. Otherwise, enter -0-"),
    ("20", "2025 distributions from your Roth IRAs (see instructions)"),
    ("21", "Add lines 19 and 20"),
    ("22", "Prior year excess contributions. Subtract line 21 from line 18. If zero or less, enter -0-"),
    ("23", "Excess contributions for 2025 (see instructions)"),
    ("24", "Total excess contributions. Add lines 22 and 23"),
    ("25", "Additional tax. Enter 6% (0.06) of the smaller of line 24 or the value of your Roth IRAs on December 31, 2025 (including 2025 contributions made in 2026). Include this amount on Schedule 2 (Form 1040), line 8"),
    ("26", "Enter the excess contributions from line 32 of your 2024 Form 5329. See instructions. If zero, go to line 31"),
    ("27", "If the contributions to your Coverdell ESAs for 2025 were less than the maximum allowable contribution, see instructions. Otherwise, enter -0-"),
    ("28", "2025 distributions from your Coverdell ESAs (see instructions)"),
    ("29", "Add lines 27 and 28"),
    ("30", "Prior year excess contributions. Subtract line 29 from line 26. If zero or less, enter -0-"),
    ("31", "Excess contributions for 2025 (see instructions)"),
    ("32", "Total excess contributions. Add lines 30 and 31"),
    ("33", "Additional tax. Enter 6% (0.06) of the smaller of line 32 or the value of your Coverdell ESAs on December 31, 2025 (including 2025 contributions made in 2026). Include this amount on Schedule 2 (Form 1040), line 8"),
    ("34", "Enter the excess contributions from line 40 of your 2024 Form 5329. See instructions. If zero, go to line 39"),
    ("35", "If the contributions to your Archer MSAs for 2025 are less than the maximum allowable contribution, see instructions. Otherwise, enter -0-"),
    ("36", "2025 distributions from your Archer MSAs from Form 8853, line 8"),
    ("37", "Add lines 35 and 36"),
    ("38", "Prior year excess contributions. Subtract line 37 from line 34. If zero or less, enter -0-"),
    ("39", "Excess contributions for 2025 (see instructions)"),
    ("40", "Total excess contributions. Add lines 38 and 39"),
    ("41", "Additional tax. Enter 6% (0.06) of the smaller of line 40 or the value of your Archer MSAs on December 31, 2025. Include this amount on Schedule 2 (Form 1040), line 8"),
    ("42", "Enter the excess contributions from line 48 of your 2024 Form 5329. If zero, go to line 47"),
    ("43", "If the contributions to your HSAs for 2025 are less than the maximum allowable contribution, see instructions. Otherwise, enter -0-"),
    ("44", "2025 distributions from your HSAs from Form 8889, line 16"),
    ("45", "Add lines 43 and 44"),
    ("46", "Prior year excess contributions. Subtract line 45 from line 42. If zero or less, enter -0-"),
    ("47", "Excess contributions for 2025 (see instructions)"),
    ("48", "Total excess contributions. Add lines 46 and 47"),
    ("49", "Additional tax. Enter 6% (0.06) of the smaller of line 48 or the value of your HSAs on December 31, 2025 (including 2025 contributions made in 2026). Include this amount on Schedule 2 (Form 1040), line 8"),
    ("50", "Excess contributions for 2025 (see instructions)"),
    ("51", "Additional tax. Enter 6% (0.06) of the smaller of line 50 or the value of your ABLE account on December 31, 2025. Include this amount on Schedule 2 (Form 1040), line 8"),
    ("52a", "Minimum required distribution for 2025 from all qualified plans for which you received a distribution of the full amount of the excess accumulation during the correction window"),
    ("52b", "Minimum required distribution for 2025 from all other plans"),
    ("53a", "Amount distributed to you during 2025 from all qualified plans for which you received a distribution of the full amount of the excess accumulation during the correction window"),
    ("53b", "Amount distributed to you during 2025 from all other plans"),
    ("54a", "Subtract line 53a from line 52a and multiply the result by 10% (0.10). If zero or less, enter -0-"),
    ("54b", "Subtract line 53b from line 52b and multiply the result by 25% (0.25). If zero or less, enter -0-"),
    ("55", "Add lines 54a and 54b. Include the total on Schedule 2 (Form 1040), line 8, or Form 1041, Schedule G, line 8"),
)


class UnknownLineError(DiagnosticError):
    pass


class MissingAmountError(DiagnosticError):
    pass


class PrintLine(tuple):
    __slots__ = ()

    def __new__(cls, line, caption, amount_text):
        return tuple.__new__(cls, (line, caption, amount_text))

    line = property(lambda self: self[0])
    caption = property(lambda self: self[1])
    amount = property(lambda self: self[2])


def _refused(error, line, message, fix):
    raise error(make("blocker", "Form 5329", line, message, fix))


def render_lines(values, captions=LINE_CAPTIONS):
    """Return PrintLine rows for the supplied lines, in printed order.

    `values` maps printed line ids (for example "4", "54a") to money strings or ints.
    """
    table = dict(captions)
    for line in values:
        if line not in table:
            _refused(UnknownLineError, line, f"Line {line!r} is not a printed Form 5329 line.",
                     "Use a line from the verified 2025 Form 5329 caption table.")
    rows = []
    for line, _ in captions:
        if line not in values:
            continue
        raw = values[line]
        if raw is None:
            _refused(MissingAmountError, line, f"Line {line} has no amount; refusing to print zero.",
                     "Enter a reviewed amount explicitly, including zero when applicable.")
        rows.append(PrintLine(line, table[line], amount(money(raw))))
    return rows


def render(values):
    """Return printable text for the supplied Form 5329 lines (review copy, not for filing)."""
    out = [f"Form 5329 ({TAX_YEAR}) - printed line summary",
           f"{TITLE}",
           f"Attach to Form 1040, 1040-SR, 1040-NR, or 1041. Attachment Sequence No. {SEQUENCE_NO}",
           "DRAFT - review copy; the caller decides whether this form is required.",
           "-" * 78]
    for row in render_lines(values):
        out.append(f"{row.line:>4}  {row.caption:<60} {row.amount:>14}")
    return "\n".join(out) + "\n"
