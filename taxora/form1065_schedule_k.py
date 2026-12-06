"""Form 1065 (2025) Schedule K, Partners' Distributive Share Items, lines 1 through 13e.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1065, Schedule K (references/federal/irs/2025/f1065--2025.pdf).
  U.S. government work. The PDF text for lines 1 to 13 is clear; the line 13d and 13e type entries and the
  right-hand "Total amount" column are not transcribed here.
- OpenTaxSolver has no Form 1065 code; nothing is copied from it.

Built here:
- Line 1 must equal page 1, line 23 (printed: "Ordinary business income (loss) (page 1, line 23)").
- Line 3c = 3a - 3b ("Subtract line 3b from line 3a").
- Line 4c = 4a + 4b ("Add lines 4a and 4b").
Other lines are entered as printed. Blanks are never treated as zero.

Not built: Schedule K lines 14 onward (self-employment, credits, international, AMT, items affecting basis,
other information). Their captions are not yet checked against the PDF text; they are the next step.
"""
from decimal import Decimal

from taxora.money import money

SCHEDULE_K_LINES = (
    ("1", "Ordinary business income (loss) (page 1, line 23)"),
    ("2", "Net rental real estate income (loss) (attach Form 8825)"),
    ("3a", "Other gross rental income (loss)"),
    ("3b", "Expenses from other rental activities (attach statement)"),
    ("3c", "Other net rental income (loss). Subtract line 3b from line 3a"),
    ("4a", "Guaranteed payments: a Services"),
    ("4b", "Guaranteed payments: b Capital"),
    ("4c", "Guaranteed payments: c Total. Add lines 4a and 4b"),
    ("5", "Interest income"),
    ("6a", "Dividends and dividend equivalents: a Ordinary dividends"),
    ("6b", "Dividends and dividend equivalents: b Qualified dividends"),
    ("6c", "Dividends and dividend equivalents: c Dividend equivalents"),
    ("7", "Royalties"),
    ("8", "Net short-term capital gain (loss) (attach Schedule D (Form 1065))"),
    ("9a", "Net long-term capital gain (loss) (attach Schedule D (Form 1065))"),
    ("9b", "Collectibles (28%) gain (loss)"),
    ("9c", "Unrecaptured section 1250 gain (attach statement)"),
    ("10", "Net section 1231 gain (loss) (attach Form 4797)"),
    ("11", "Other income (loss) (see instructions)"),
    ("12", "Section 179 deduction (attach Form 4562)"),
    ("13a", "Cash contributions"),
    ("13b", "Noncash contributions"),
    ("13c", "Investment interest expense"),
    ("13d", "Section 59(e)(2) expenditures"),
    ("13e", "Other deductions (see instructions)"),
)

_KEYS = {k for k, _ in SCHEDULE_K_LINES}


class ScheduleKError(ValueError):
    """Raised for a key that is not a Schedule K line 1 through 13e."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def compute_schedule_k(values, *, page1_line_23=None):
    """Return (lines, incomplete, checks). lines holds the built totals; incomplete names missing entries."""
    for k in values:
        if k not in _KEYS:
            raise ScheduleKError(f"Schedule K line {k!r} is not a line 1 through 13e entry; refusing it.")
    computed_inputs = {"3c", "4c"}
    entry_keys = [k for k, _ in SCHEDULE_K_LINES if k not in computed_inputs]
    incomplete = [k for k in entry_keys if values.get(k) is None]
    out = {}
    out["3c"] = None if values.get("3a") is None or values.get("3b") is None \
        else _m(values["3a"]) - _m(values["3b"])
    out["4c"] = None if values.get("4a") is None or values.get("4b") is None \
        else _m(values["4a"]) + _m(values["4b"])
    checks = []
    if page1_line_23 is not None and values.get("1") is not None:
        if _m(values["1"]) != _m(page1_line_23):
            checks.append(f"Schedule K line 1 is {_m(values['1'])} but page 1 line 23 is {_m(page1_line_23)}.")
    return out, incomplete, checks
