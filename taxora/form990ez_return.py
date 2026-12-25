"""Form 990-EZ (2025) whole-return core: Part I, Part II both columns, Part III line 32 and
line L gross receipts with the filing-limit check.

Sources: f990ez--2025.pdf:
- Line L: add lines 5b, 6c and 7b to line 9 to get gross receipts. If gross receipts are
  $200,000 or more, or total assets (Part II, column (B)) are $500,000 or more, file Form 990
  instead of Form 990-EZ (refused here).
- Part I line 19 is net assets at the beginning of the year from line 27, column (A); line 21
  must agree with line 27, column (B).
- Part II: 25 = 22 + 23 + 24; 27 = 25 - 26, for column (A) (beginning) and (B) (end).
- Part III line 32: total program service expenses, lines 28a through 31a; it can't be more
  than Part I line 17 total expenses (the program expenses are part of that total).
Part I and the end-of-year balance sheet use taxora/form990ez_part1.py. Parts IV-VI and the
schedules are not built.
"""
from __future__ import annotations

from decimal import Decimal

from taxora.form990ez_part1 import part1, part2_balance
from taxora.money import money
from .diagnostics import refuse

FORM = "Form 990-EZ"
ZERO = Decimal("0.00")
RECEIPTS_LIMIT = Decimal("200000.00")
ASSETS_LIMIT = Decimal("500000.00")
PROGRAM_LINES = ("28a", "29a", "30a", "31a")


def _amt(label, value):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing {FORM} {label}; enter 0 if none.", f"Missing {FORM} {label}; enter 0 if none.")
    v = money(str(value))
    if v < 0:
        raise refuse(FORM, 'n/a', f"{FORM} {label} can't be negative.", f"{FORM} {label} can't be negative.")
    return v


def form990ez(*, part1_inputs, beginning, end, program_expenses=None):
    """part1_inputs: Part I lines 1-4, 5a, 5b, 6a-6c, 7a, 7b, 8, 10-16 and 20 (line 19 comes
    from Part II column (A)). beginning / end: Part II lines 22, 23, 24 and 26.
    program_expenses: Part III lines 28a, 29a, 30a, 31a."""
    p1_in = dict(part1_inputs or {})
    if "19" in p1_in:
        raise refuse(FORM, '19', "Part I line 19 comes from Part II line 27, column (A); don't enter it.", "Part I line 19 comes from Part II line 27, column (A); don't enter it.")
    col_a = part2_balance(beginning)
    col_b = part2_balance(end)
    p1_in["19"] = col_a["27"]
    p1 = part1(p1_in)
    if col_b["27"] != p1["21"]:
        raise refuse(FORM, '27', f"{FORM} Part II line 27, column (B) {col_b['27']} must agree with "
                         f"Part I line 21 {p1['21']}.", f"{FORM} Part II line 27, column (B) {col_b['27']} must agree with "
                         f"Part I line 21 {p1['21']}.")
    receipts = (p1["9"] + _amt("line 5b", p1_in.get("5b")) + _amt("line 6c", p1_in.get("6c"))
                + _amt("line 7b", p1_in.get("7b")))
    if receipts >= RECEIPTS_LIMIT or col_b["25"] >= ASSETS_LIMIT:
        raise refuse(FORM, 'n/a', f"Gross receipts {receipts} or total assets {col_b['25']} are at or "
                         "over the Form 990-EZ limits ($200,000 / $500,000); file Form 990.", f"Gross receipts {receipts} or total assets {col_b['25']} are at or "
                         "over the Form 990-EZ limits ($200,000 / $500,000); file Form 990.")
    prog = dict(program_expenses or {})
    extra = set(prog) - set(PROGRAM_LINES)
    if extra:
        raise refuse(FORM, 'n/a', f"Unknown {FORM} Part III lines: {sorted(extra)}.", f"Unknown {FORM} Part III lines: {sorted(extra)}.")
    p3 = {k: _amt(f"Part III line {k}", prog.get(k, "0")) for k in PROGRAM_LINES}
    p3["32"] = sum((p3[k] for k in PROGRAM_LINES), ZERO)
    if p3["32"] > p1["17"]:
        raise refuse(FORM, '32', f"{FORM} Part III line 32 {p3['32']} can't be more than Part I line 17 "
                         f"total expenses {p1['17']}.", f"{FORM} Part III line 32 {p3['32']} can't be more than Part I line 17 "
                         f"total expenses {p1['17']}.")
    return {"L": receipts, "part1": dict(p1, **{"19": col_a["27"]}),
            "part2": {"A": dict(col_a), "B": dict(col_b)}, "part3": p3}
