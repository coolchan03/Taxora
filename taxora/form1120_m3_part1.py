"""Schedule M-3 (Form 1120), Part I: financial information and net income (loss) reconciliation.

Sources and licence:
- Captions: the printed Schedule M-3 (Form 1120), Rev. 12-2019, in references/federal/irs/2025/
  (f1120sm3--rev-2019-12.pdf). Its instructions (i1120sm3--rev.pdf, Rev. June 2025) say they are for use with
  the December 2019 revision, so that revision is the one for 2025 filing.
- OpenTaxSolver (GPL/BSD-style package) has no Schedule M-3 code; nothing is copied from it.

Rules enforced here:
- Only printed line keys are accepted; unknown keys are refused. No field IDs are invented.
- Yes/No questions take True (Yes) or False (No); a missing answer prints MISSING.
- Amounts are exact money strings; a missing amount prints MISSING, never 0.00.
- Line 11 is checked against the entries in lines 4 through 10 using the signs printed on the form
  (net income on lines 5a and 6a is subtracted; net losses on lines 5b and 6b, entered as positive, are added).
  A mismatch is reported; line 11 is never overwritten.
This module prints Part I only. Parts II and III are separate modules.
"""
from decimal import Decimal

from taxora.money import money

# Printed captions, dot leaders removed. Keys follow the printed line numbers.
YES_NO_LINES = (
    ("1a", "Did the corporation file SEC Form 10-K for its income statement period ending with or within this tax year?"),
    ("1b", "Did the corporation prepare a certified audited non-tax-basis income statement for that period?"),
    ("1c", "Did the corporation prepare a non-tax-basis income statement for that period?"),
    ("2b", "Has the corporation's income statement been restated for the income statement period on line 2a?"),
    ("2c", "Has the corporation's income statement been restated for any of the five income statement periods "
           "immediately preceding the period on line 2a?"),
    ("3a", "Is any of the corporation's voting common stock publicly traded?"),
)

TEXT_LINES = (
    ("2a", "Enter the income statement period: Beginning MM/DD/YYYY and Ending MM/DD/YYYY (two values)"),
    ("3b", "Enter the symbol of the corporation's primary U.S. publicly traded voting common stock"),
    ("3c", "Enter the nine-digit CUSIP number of the corporation's primary publicly traded voting common stock"),
)

AMOUNT_LINES = (
    ("4a", "Worldwide consolidated net income (loss) from income statement source identified in Part I, line 1"),
    ("5a", "Net income from nonincludible foreign entities (attach statement)"),
    ("5b", "Net loss from nonincludible foreign entities (attach statement and enter as a positive amount)"),
    ("6a", "Net income from nonincludible U.S. entities (attach statement)"),
    ("6b", "Net loss from nonincludible U.S. entities (attach statement and enter as a positive amount)"),
    ("7a", "Net income (loss) of other includible foreign disregarded entities (attach statement)"),
    ("7b", "Net income (loss) of other includible U.S. disregarded entities (attach statement)"),
    ("7c", "Net income (loss) of other includible entities (attach statement)"),
    ("8", "Adjustment to eliminations of transactions between includible entities and nonincludible entities "
          "(attach statement)"),
    ("9", "Adjustment to reconcile income statement period to tax year (attach statement)"),
    ("10a", "Intercompany dividend adjustments to reconcile to line 11 (attach statement)"),
    ("10b", "Other statutory accounting adjustments to reconcile to line 11 (attach statement)"),
    ("10c", "Other adjustments to reconcile to amount on line 11 (attach statement)"),
    ("11", "Net income (loss) per income statement of includible corporations. Combine lines 4 through 10"),
)

# Line 12: total amount of assets and liabilities of entities included or removed. Two columns each.
TABLE12_LINES = (
    ("12a", "Included on Part I, line 4"),
    ("12b", "Removed on Part I, line 5"),
    ("12c", "Removed on Part I, line 6"),
    ("12d", "Included on Part I, line 7"),
)
TABLE12_COLUMNS = ("Total Assets", "Total Liabilities")

# Lines that are subtracted when combining lines 4 through 10, per the printed parentheses on 5a and 6a.
SUBTRACTED = frozenset({"5a", "6a"})

MISSING = "MISSING"
_KNOWN = (
    {k for k, _ in YES_NO_LINES}
    | {k for k, _ in TEXT_LINES}
    | {k for k, _ in AMOUNT_LINES}
    | {k for k, _ in TABLE12_LINES}
)


class M3Part1Error(ValueError):
    """Raised for an unknown line, a wrong value type, or an invalid answer."""


def _check_known(values):
    for key in values:
        if key not in _KNOWN:
            raise M3Part1Error(f"Schedule M-3 Part I line {key!r} is not a printed line; refusing it.")


def _amount(value):
    if value is None:
        return MISSING
    return format(money(value) if isinstance(value, str) else money(str(value)), ".2f")


def combine_line_11(values):
    """Return the combination of lines 4a through 10c as printed: lines 5a and 6a subtracted, others added."""
    total = Decimal("0.00")
    for key, _ in AMOUNT_LINES:
        if key == "11":
            continue
        raw = values.get(key)
        if raw is None:
            continue
        value = money(raw) if isinstance(raw, str) else money(str(raw))
        if key in SUBTRACTED:
            total -= value
        else:
            total += value
    return total


def check_line_11(values):
    """Return (ok, computed, printed). ok is None when line 11 or any of its inputs is missing."""
    printed = values.get("11")
    inputs = [k for k, _ in AMOUNT_LINES if k != "11"]
    if printed is None or all(values.get(k) is None for k in inputs):
        return None, None, printed
    computed = combine_line_11(values)
    printed_value = money(printed) if isinstance(printed, str) else money(str(printed))
    return computed == printed_value, computed, printed_value


def render_part1(values, *, entity_name, ein):
    """Return printable text for Schedule M-3 (Form 1120), Part I. values maps printed keys to answers."""
    _check_known(values)
    lines = [
        "Schedule M-3 (Form 1120) (Rev. 12-2019) - Part I: Financial Information and Net Income (Loss) Reconciliation",
        f"Name of corporation: {entity_name}    Employer identification number: {ein}",
        "-" * 100,
    ]
    for key, caption in YES_NO_LINES:
        answer = values.get(key)
        state = MISSING if answer is None else ("Yes" if answer else "No")
        if answer is not None and not isinstance(answer, bool):
            raise M3Part1Error(f"Line {key} is a Yes/No question; give True or False.")
        lines.append(f"{key:>4}  {caption:<80} {state:>10}")
    for key, caption in TEXT_LINES:
        text = values.get(key)
        if key == "2a":
            state = MISSING if text is None else f"{text[0]} to {text[1]}"
        else:
            state = MISSING if text is None else str(text)
        lines.append(f"{key:>4}  {caption:<70} {state:>20}")
    for key, caption in AMOUNT_LINES:
        lines.append(f"{key:>4}  {caption:<80} {_amount(values.get(key)):>14}")
    ok, computed, printed = check_line_11(values)
    if ok is False:
        lines.append(f"CHECK: line 11 entered {printed} but lines 4a-10c combine to {format(computed, '.2f')}.")
    lines.append("-" * 100)
    lines.append(f"{'12':>4}  Assets and liabilities of entities included or removed on the following lines.")
    lines.append(f"{'':>6}{'':<70}{TABLE12_COLUMNS[0]:>16}{TABLE12_COLUMNS[1]:>18}")
    for key, caption in TABLE12_LINES:
        pair = values.get(key)
        if pair is None:
            cells = (MISSING, MISSING)
        else:
            assets, liabilities = pair
            cells = (_amount(assets), _amount(liabilities))
        lines.append(f"{key:>4}  {caption:<70}{cells[0]:>16}{cells[1]:>18}")
    return "\n".join(lines) + "\n"
