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

Lines 14 through 21 are in SCHEDULE_K_LINES_14_21 and checked by schedule_k_rest_incomplete (entries, not totals).
Not built: the Analysis of Net Income block (self-employment, credits, international, AMT, items affecting basis,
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

# Schedule K lines 14 through 21, as printed in the 2025 PDF (references/federal/irs/2025/f1065--2025.pdf).
# Captions extracted cleanly from the PDF text; "Type:" entries are noted, not transcribed.
SCHEDULE_K_LINES_14_21 = (
    ("14a", "Net earnings (loss) from self-employment"),
    ("14b", "Gross farming or fishing income"),
    ("14c", "Gross nonfarm income"),
    ("15a", "Low-income housing credit (section 42(j)(5))"),
    ("15b", "Low-income housing credit (other)"),
    ("15c", "Qualified rehabilitation expenditures (rental real estate) (attach Form 3468, if applicable)"),
    ("15d", "Other rental real estate credits (see instructions). Type:"),
    ("15e", "Other rental credits (see instructions). Type:"),
    ("15f", "Other credits (see instructions). Type:"),
    ("16a", "Attach Schedule K-2 (Form 1065), Partners' Distributive Share Items--International, and check this box "
            "to indicate that you are reporting items of international tax relevance"),
    ("16b", "Check this box if you qualified for an exception to filing Schedule K-2 (Form 1065)"),
    ("17a", "Post-1986 depreciation adjustment"),
    ("17b", "Adjusted gain or loss"),
    ("17c", "Depletion (other than oil and gas)"),
    ("17d", "Oil, gas, and geothermal properties--gross income"),
    ("17e", "Oil, gas, and geothermal properties--deductions"),
    ("17f", "Other AMT items (attach statement)"),
    ("18a", "Tax-exempt interest income"),
    ("18b", "Other tax-exempt income"),
    ("18c", "Nondeductible expenses"),
    ("19a", "Distributions of cash and marketable securities"),
    ("19b", "Distributions of other property"),
    ("20a", "Investment income"),
    ("20b", "Investment expenses"),
    ("20c", "Other items and amounts (attach statement)"),
    ("21", "Total foreign taxes paid or accrued"),
)
CHECKBOX_KEYS = frozenset({"16a", "16b"})

_KEYS = {k for k, _ in SCHEDULE_K_LINES} | {k for k, _ in SCHEDULE_K_LINES_14_21}


class ScheduleKError(ValueError):
    """Raised for a key that is not a Schedule K line 1 through 13e."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def compute_schedule_k(values, *, page1_line_23=None):
    """Return (lines, incomplete, checks). lines holds the built totals; incomplete names missing entries."""
    for k in values:
        if k not in _KEYS:
            raise ScheduleKError(f"Schedule K line {k!r} is not a Schedule K entry; refusing it.")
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


def schedule_k_rest_incomplete(values):
    """Return the names of lines 14a through 21 that are not entered. Checkbox lines 16a and 16b take True or False."""
    rest_keys = {k for k, _ in SCHEDULE_K_LINES_14_21}
    for k, v in values.items():
        if k not in rest_keys:
            continue
        if k in CHECKBOX_KEYS and v is not None and not isinstance(v, bool):
            raise ScheduleKError(f"Schedule K line {k} is a checkbox; give True or False.")
    return [k for k, _ in SCHEDULE_K_LINES_14_21 if values.get(k) is None]
