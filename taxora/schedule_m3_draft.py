"""Schedule M-3 Part I (net income reconciliation) tie draft. ROUGH DRAFT, GAP NOTED.

GAP: the 2025 Schedule M-3 form PDF (f1120sm3 / f1065 M-3 for 2025) is not in references/. The
references folder has only the 2025 instructions (i1120sm3--2025.pdf) and 2019 form revisions.
Line numbers and captions below are taken from the 2025 instructions text where stated:
  - Part I line 9: adjustment to reconcile income statement period to tax year.
  - Part I lines 10a, 10b, 10c: other adjustments to reconcile lines 4a through 9 to line 11.
  - Part I line 11: net income (loss) per income statement of includible corporations.
Not drafted: Part I lines 1-8 sign conventions, Parts II and III columns, and the 1065 variant.
Those need the 2025 form PDF before any line is trusted.

Only the identity the instructions state is checked here:
  line 11 = (net of lines 4a through 9 as reported) + (line 10a + line 10b + line 10c).
Blank input is refused, never zeroed.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money

FORM = "Schedule M-3 (draft)"


def _amt(label, value) -> Decimal:
    if value is None:
        raise ValueError(f"Missing Schedule M-3 input: {label}.")
    return money(value)


def tie_part1_line11(*, net_4a_through_9, line10a, line10b, line10c, line11) -> list:
    """Return diagnostics if Part I line 11 does not equal lines 4a-9 net plus lines 10a-10c."""
    net = _amt("net of Part I lines 4a through 9", net_4a_through_9)
    adj = (_amt("line 10a", line10a) + _amt("line 10b", line10b) + _amt("line 10c", line10c))
    l11 = _amt("line 11 net income per income statement", line11)
    if net + adj == l11:
        return []
    return [make(
        "blocker", FORM, "11",
        f"Part I line 11 {l11} does not equal lines 4a-9 net {net} plus lines 10a-10c {adj}.",
        "Correct the reconciling adjustments on lines 10a-10c or the line 4a-9 amounts.",
    )]
