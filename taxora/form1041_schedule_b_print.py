"""Form 1041 (2025) Schedule B, Income Distribution Deduction, lines 1 through 15: printed captions and print model.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1041 Schedule B (references/federal/irs/2025/f1041--2025.pdf).
  U.S. government work. Captions were read from the extracted PDF text.
- OpenTaxSolver has no Form 1041 code; nothing is copied from it.
- The arithmetic is in taxora/form1041_chain.py (schedule_b). It was checked against the printed notes for lines
  6, 7, 11, 13, 14 and 15 (see the tests). This module prints; it does not compute.

Rules: only printed line keys are accepted; a line with no value prints MISSING, never 0.00.
"""
from taxora.money import money

SCHEDULE_B_LINES = (
    ("1", "Adjusted total income. See instructions"),
    ("2", "Adjusted tax-exempt interest"),
    ("3", "Total net gain from Schedule D (Form 1041), line 19, column (1). See instructions"),
    ("4", "Enter amount from Schedule A, line 4 (minus any allocable section 1202 exclusion)"),
    ("5", "Capital gains for the tax year included on Schedule A, line 1. See instructions"),
    ("6", "Enter any gain from page 1, line 4, as a negative number. If page 1, line 4, is a loss, enter the loss "
          "as a positive number"),
    ("7", "Distributable net income. Combine lines 1 through 6. If zero or less, enter -0-"),
    ("8", "If a complex trust, enter accounting income for the tax year as determined under the governing "
          "instrument and applicable local law"),
    ("9", "Income required to be distributed currently"),
    ("10", "Other amounts paid, credited, or otherwise required to be distributed"),
    ("11", "Total distributions. Add lines 9 and 10. If greater than line 8, see instructions"),
    ("12", "Enter the amount of tax-exempt income included on line 11"),
    ("13", "Tentative income distribution deduction. Subtract line 12 from line 11"),
    ("14", "Tentative income distribution deduction. Subtract line 2 from line 7. If zero or less, enter -0-"),
    ("15", "Income distribution deduction. Enter the smaller of line 13 or line 14 here and on page 1, line 18"),
)

_KEYS = {k for k, _ in SCHEDULE_B_LINES}


class ScheduleBPrintError(ValueError):
    """Raised for a key that is not a printed Schedule B line."""


def render_schedule_b(values, *, estate_or_trust_name, ein):
    """Return printable text for Form 1041 Schedule B, lines 1 through 15. values maps printed keys to money."""
    unknown = [k for k in values if k not in _KEYS]
    if unknown:
        raise ScheduleBPrintError(f"Schedule B line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Form 1041 (2025) - Schedule B, Income Distribution Deduction",
        f"Name of estate or trust: {estate_or_trust_name}    EIN: {ein}",
        "-" * 110,
    ]
    for key, caption in SCHEDULE_B_LINES:
        raw = values.get(key)
        shown = "MISSING" if raw is None else format(money(raw) if isinstance(raw, str) else money(str(raw)), ".2f")
        out.append(f"{key:>4}  {caption:<92} {shown:>12}")
    return "\n".join(out) + "\n"
