"""Form 1041 (2025) Schedule I, Alternative Minimum Tax--Estates and Trusts: printed captions and print model.

Sources and licence:
- Line numbers and captions: the printed 2025 Schedule I (Form 1041), references/federal/irs/2025/f1041si--2025.pdf
  (Parts I to IV, lines 1 to 83). U.S. government work. Captions were read from the extracted PDF text, dot leaders
  removed. Long captions are wrapped onto continuation lines, never truncated.
- OpenTaxSolver has no Form 1041 Schedule I code; nothing is copied from it.

Rules enforced here:
- Only printed line numbers 1 to 83 are accepted; unknown keys are refused.
- Every line is an amount. A blank prints MISSING, never 0.00. Negative entries are allowed where the form
  prints parentheses (lines 4, 19, 22, 33).
- No line is computed here. The threshold amounts the form prints (for example $102,500 on line 45 and $3,250 on
  line 62) are not entered by this module; they are the caller's inputs when used in the chain.
- Lines 50 and 54 feed Form 1041, Schedule G, line 1c; the arithmetic is not built in this module.
"""
import textwrap

from taxora.money import money

SCHEDULE_I_LINES = (
    ("1", "Adjusted total income or (loss) (from Form 1041, line 17). ESBTs, see instructions"),
    ("2", "Interest"),
    ("3", "Taxes"),
    ("4", "Refund of taxes"),
    ("5", "Depletion (difference between regular tax and AMT)"),
    ("6", "Net operating loss deduction. Enter as a positive amount"),
    ("7", "Interest from specified private activity bonds exempt from the regular tax"),
    ("8", "Qualified small business stock (see instructions)"),
    ("9", "Exercise of incentive stock options (excess of AMT income over regular tax income)"),
    ("10", "Other estates and trusts (amount from Schedule K-1 (Form 1041), box 12, code A)"),
    ("11", "Disposition of property (difference between AMT and regular tax gain or loss)"),
    ("12", "Depreciation on assets placed in service after 1986 (difference between regular tax and AMT)"),
    ("13", "Passive activities (difference between AMT and regular tax income or loss)"),
    ("14", "Loss limitations (difference between AMT and regular tax income or loss)"),
    ("15", "Circulation costs (difference between regular tax and AMT)"),
    ("16", "Long-term contracts (difference between AMT and regular tax income)"),
    ("17", "Mining costs (difference between regular tax and AMT)"),
    ("18", "Research and experimental costs (difference between regular tax and AMT)"),
    ("19", "Income from certain installment sales before January 1, 1987"),
    ("20", "Intangible drilling costs preference"),
    ("21", "Other adjustments, including income-based related adjustments"),
    ("22", "Alternative tax net operating loss deduction (See the instructions for the limitation that applies.)"),
    ("23", "Adjusted alternative minimum taxable income. Combine lines 1 through 22"),
    ("24", "Income distribution deduction from Part II, line 42"),
    ("25", "Estate tax deduction (from Form 1041, line 19)"),
    ("26", "Add lines 24 and 25"),
    ("27", "Estate's or trust's share of alternative minimum taxable income. Subtract line 26 from line 23"),
    ("28", "Adjusted alternative minimum taxable income (see instructions)"),
    ("29", "Adjusted tax-exempt interest (other than amounts included on line 7)"),
    ("30", "Total net gain from Schedule D (Form 1041), line 19, column (1). If a loss, enter -0-"),
    ("31", "Capital gains for the tax year allocated to corpus and paid or permanently set aside for charitable "
           "purposes (from Form 1041, Schedule A, line 4)"),
    ("32", "Capital gains paid or permanently set aside for charitable purposes from gross income (see instructions)"),
    ("33", "Capital gains computed on a minimum tax basis included on line 23"),
    ("34", "Capital losses computed on a minimum tax basis included on line 23. Enter as a positive amount"),
    ("35", "Distributable net alternative minimum taxable income (DNAMTI). Combine lines 28 through 34. If zero or "
           "less, enter -0-"),
    ("36", "Income required to be distributed currently (from Form 1041, Schedule B, line 9)"),
    ("37", "Other amounts paid, credited, or otherwise required to be distributed (from Form 1041, Schedule B, line 10)"),
    ("38", "Total distributions. Add lines 36 and 37"),
    ("39", "Tax-exempt income included on line 38 (other than amounts included on line 7)"),
    ("40", "Tentative income distribution deduction on a minimum tax basis. Subtract line 39 from line 38"),
    ("41", "Tentative income distribution deduction on a minimum tax basis. Subtract line 29 from line 35. If zero "
           "or less, enter -0-"),
    ("42", "Income distribution deduction on a minimum tax basis. Enter the smaller of line 40 or line 41. Enter here "
           "and on line 24"),
    ("43", "Exemption amount"),
    ("44", "Enter the amount from line 27"),
    ("45", "Phase-out of exemption amount"),
    ("46", "Subtract line 45 from line 44. If zero or less, enter -0-"),
    ("47", "Multiply line 46 by 25% (0.25)"),
    ("48", "Subtract line 47 from line 43. If zero or less, enter -0-"),
    ("49", "Subtract line 48 from line 44"),
    ("50", "Go to Part IV of Schedule I to figure line 50 if the estate or trust has qualified dividends or has a gain "
           "on lines 18a and 19 of column (2) of Schedule D (Form 1041) (as refigured for the AMT, if necessary). "
           "Otherwise, if line 49 is: $239,100 or less, multiply line 49 by 26% (0.26). Over $239,100, multiply line "
           "49 by 28% (0.28) and subtract $4,782 from the result"),
    ("51", "Alternative minimum foreign tax credit (see instructions)"),
    ("52", "Tentative minimum tax. Subtract line 51 from line 50"),
    ("53", "Enter the tax from Form 1041, Schedule G, line 1a (minus any foreign tax credit from Schedule G, line 2a)"),
    ("54", "Alternative minimum tax. Subtract line 53 from line 52. If zero or less, enter -0-. Enter here and on "
           "Form 1041, Schedule G, line 1c"),
    ("55", "Enter the amount from line 49"),
    ("56", "Enter the amount from line 26 of Schedule D (Form 1041), line 13 of the Schedule D Tax Worksheet, or line 4 "
           "of the Qualified Dividends Tax Worksheet in the Instructions for Form 1041, whichever applies (as refigured "
           "for the AMT, if necessary)"),
    ("57", "Enter the amount from Schedule D (Form 1041), line 18b, column (2) (as refigured for the AMT, if "
           "necessary). If you didn't complete Schedule D for the regular tax or the AMT, enter -0-"),
    ("58", "If you didn't complete a Schedule D Tax Worksheet for the regular tax or the AMT, enter the amount from "
           "line 56. Otherwise, add lines 56 and 57 and enter the smaller of that result or the amount from line 10 of "
           "the Schedule D Tax Worksheet (as refigured for the AMT, if necessary)"),
    ("59", "Enter the smaller of line 55 or line 58"),
    ("60", "Subtract line 59 from line 55"),
    ("61", "If line 60 is $239,100 or less, multiply line 60 by 26% (0.26). Otherwise, multiply line 60 by 28% (0.28) "
           "and subtract $4,782 from the result"),
    ("62", "Maximum amount subject to the 0% rate"),
    ("63", "Enter the amount from line 27 of Schedule D (Form 1041), line 14 of the Schedule D Tax Worksheet, or line 5 "
           "of the Qualified Dividends Tax Worksheet in the Instructions for Form 1041, whichever applies (as figured for "
           "the regular tax). If you didn't complete Schedule D or either worksheet for the regular tax, enter the amount "
           "from Form 1041, line 23; if zero or less, enter -0-"),
    ("64", "Subtract line 63 from line 62. If zero or less, enter -0-"),
    ("65", "Enter the smaller of line 55 or line 56"),
    ("66", "Enter the smaller of line 64 or line 65. This amount is taxed at 0%"),
    ("67", "Subtract line 66 from line 65"),
    ("68", "Maximum amount subject to rates below 20%"),
    ("69", "Enter the amount from line 64"),
    ("70", "Enter the amount from line 27 of Schedule D (Form 1041), line 18 of the Schedule D Tax Worksheet, or line 5 "
           "of the Qualified Dividends Tax Worksheet, whichever applies (as figured for the regular tax). If you didn't "
           "complete Schedule D or either worksheet for the regular tax, enter the amount from Form 1041, line 23; if "
           "zero or less, enter -0-"),
    ("71", "Add line 69 and line 70"),
    ("72", "Subtract line 71 from line 68. If zero or less, enter -0-"),
    ("73", "Enter the smaller of line 67 or line 72"),
    ("74", "Multiply line 73 by 15% (0.15)"),
    ("75", "Add lines 66 and 73"),
    ("76", "Subtract line 75 from line 65"),
    ("77", "Multiply line 76 by 20% (0.20)"),
    ("78", "Add lines 60, 75, and 76"),
    ("79", "Subtract line 78 from line 55"),
    ("80", "Multiply line 79 by 25% (0.25)"),
    ("81", "Add lines 61, 74, 77, and 80"),
    ("82", "If line 55 is $239,100 or less, multiply line 55 by 26% (0.26). Otherwise, multiply line 55 by 28% (0.28) "
           "and subtract $4,782 from the result"),
    ("83", "Enter the smaller of line 81 or line 82 here and on line 50"),
)

PART_HEADINGS = {
    "1": "Part I Estate's or Trust's Share of Alternative Minimum Taxable Income",
    "28": "Part II Income Distribution Deduction on a Minimum Tax Basis",
    "43": "Part III Alternative Minimum Tax",
    "55": "Part IV Line 50 Computation Using Maximum Capital Gains Rates",
}

_KEYS = {k for k, _ in SCHEDULE_I_LINES}
MISSING = "MISSING"


class ScheduleIPrintError(ValueError):
    """Raised for a line that is not printed on Schedule I or a value that is not an amount."""


def _amount(value):
    return MISSING if value is None else format(money(value) if isinstance(value, str) else money(str(value)), ".2f")


def render_schedule_i(values, *, estate_or_trust_name, ein):
    """Return printable text for Form 1041 Schedule I. values maps printed line numbers 1-83 to amounts."""
    unknown = [k for k in values if k not in _KEYS]
    if unknown:
        raise ScheduleIPrintError(f"Schedule I line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Schedule I (Form 1041) (2025) - Alternative Minimum Tax--Estates and Trusts",
        f"Name of estate or trust: {estate_or_trust_name}    Employer identification number: {ein}",
        "-" * 120,
    ]
    for key, caption in SCHEDULE_I_LINES:
        if key in PART_HEADINGS:
            out.append(PART_HEADINGS[key])
        wrapped = textwrap.wrap(caption, 92) or [""]
        out.extend(f"{key:>5}  {part}" if i == 0 else f"       {part}" for i, part in enumerate(wrapped[:-1]))
        last = wrapped[-1]
        prefix = f"{key:>5}  " if len(wrapped) == 1 else "       "
        out.append(f"{prefix}{last:<92} {_amount(values.get(key)):>20}")
    return "\n".join(out) + "\n"
