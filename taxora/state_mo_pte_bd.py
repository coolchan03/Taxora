"""Missouri 2025 Schedule PTE-BD, Missouri Business Income Deduction for pass-through entities.

Built from the official 2025 Schedule PTE-BD (Revised 12-2025) and its page 2 instructions, pinned in
data/mo-2025-sources-sha256.json. Lines 1 through 7 match the federal Form 1065 or 1120-S Schedule K items.
  Column A: federal Schedule K amount.
  Column B: portion of column A reportable to individual owners (column B stays between zero and column A).
  Column C: portion of column B from Missouri sources (column C stays between zero and column B).
  Enter losses and deductions (lines 2, 3, 5, 6 and 7 when they reduce income) as negative amounts in each
  column, so line 8 can add them. Line 8 is the total of column C lines 1 through 7, not below zero.
  Line 9 is 20 percent of line 8 and goes on Form MO-PTE line 6. Whole dollars.
Refused: a column B or C amount outside its column range.
Not checked: whether an item is properly excluded or sourced to Missouri (the instructions leave that to the
preparer); lower-tier PTE amounts enter here through the lines 1 to 7 amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_LINES = (
    ("1", "federal ordinary business income or loss"),
    ("2", "net rental real estate income or loss"),
    ("3", "other net rental income or loss"),
    ("4", "partnerships only guaranteed payments total"),
    ("5", "other income or loss"),
    ("6", "section 179 deduction"),
    ("7", "other deductions"),
)
_BOXES = "; ".join(
    f"{n}a {words} column a; {n}b {words} column b; {n}c {words} column c" for n, words in _LINES
)


@sheet("MO", "Schedule PTE-BD", _BOXES, signed=" ".join(n + c for n, _ in _LINES for c in "abc"))
def compute_pte_bd(l):
    """Columns A, B and C lines 1 to 7, line 8 total and line 9 20 percent deduction."""
    require_state_package("MO")
    form = "Schedule PTE-BD"
    for n, _words in _LINES:
        a, b, c = l[n + "a"], l[n + "b"], l[n + "c"]
        if (a > 0 and not ZERO <= b <= a) or (a < 0 and not a <= b <= ZERO):
            message = f"{form} line {n}: column B has to be between zero and column A."
            raise refuse("State MO PTE BD", n, message, message)
        if (b > 0 and not ZERO <= c <= b) or (b < 0 and not b <= c <= ZERO):
            message = f"{form} line {n}: column C has to be between zero and column B."
            raise refuse("State MO PTE BD", n, message, message)
    l["8"] = whole(max(ZERO, sum((l[n + "c"] for n, _ in _LINES), ZERO)))
    l["9"] = whole(l["8"] * Decimal("0.20"))
