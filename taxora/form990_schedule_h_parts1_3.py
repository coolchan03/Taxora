"""Schedule H (Form 990) 2025 Part I line 7 (community benefit at cost), Part II (community building) and Part III
line 7 (Medicare surplus or shortfall).

Sources (pinned): f990sh--2025.pdf and i990sh--2025.pdf (2025 Instructions for Schedule H (Form 990)), Part I line 7
instructions and Worksheet 1 lines 5-11.
  column (e) net community benefit expense = (c) total community benefit expense - (d) direct offsetting revenue, and
    "Don't enter negative numbers. If the net community benefit expense is less than $0, enter 0";
  column (f) percent of total expense = column (e) / Form 990 Part IX line 25 column (A) total expense (excluding any
    bad debt expense included there), "don't enter a negative percent ... enter 0"; it is based on column (e), not (c);
  7d = 7a + 7b + 7c; 7j = 7e + 7f + 7g + 7h + 7i; 7k = 7d + 7j (each column);
  Part II line 10 totals lines 1-9 the same way; Part III line 7 = line 5 - line 6 (surplus or shortfall).
The pinned text doesn't state the number of decimals for column (f); this module returns the percent as
column (e) / total expense x 100 rounded half-up to two decimals (reporting only; it feeds no tax computation).
Refused (ValueError): a negative column (c) or (d) amount; total expense at or below zero; a missing row; an
unreviewed input set.
Not built: Worksheets 1-8 inputs (entered as columns (c) and (d)), Part III lines 1-4 and 8-9, Parts IV-VI.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
PART1_LINES = ("7a", "7b", "7c", "7e", "7f", "7g", "7h", "7i")
PART2_LINES = tuple(str(i) for i in range(1, 10))
HUNDRED = Decimal(100)
PCT = Decimal("0.01")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 990', 'n/a', f"Schedule H {label} cannot be negative.", f"Schedule H {label} cannot be negative.")
    return m


def _table(rows, lines, total_expense):
    out, totals = {}, {}
    for line in lines:
        if line not in rows:
            raise refuse('Form 990', 'see message', f"Schedule H line {line} is missing; enter 0 for c and d if none.", f"Schedule H line {line} is missing; enter 0 for c and d if none.")
        c, d = _a(f"line {line} column (c)", rows[line]["c"]), _a(f"line {line} column (d)", rows[line]["d"])
        out[line] = {"c": c, "d": d, "e": max(ZERO, c - d)}
    for name, group in totals_map(lines).items():
        c = sum((out[x]["c"] for x in group), ZERO)
        d = sum((out[x]["d"] for x in group), ZERO)
        e = sum((out[x]["e"] for x in group), ZERO)
        totals[name] = {"c": c, "d": d, "e": e}
    for rec in list(out.values()) + list(totals.values()):
        rec["f"] = (rec["e"] / total_expense * HUNDRED).quantize(PCT, rounding=ROUND_HALF_UP)
    return out, totals


def totals_map(lines):
    if lines == PART1_LINES:
        return {"7d": ("7a", "7b", "7c"), "7j": ("7e", "7f", "7g", "7h", "7i"), "7k": PART1_LINES}
    return {"10": PART2_LINES}


def part1_line7(*, rows, total_expense, reviewed):
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule H requires an explicitly reviewed input set.", "Schedule H requires an explicitly reviewed input set.")
    te = money(total_expense if isinstance(total_expense, str) else str(total_expense))
    if te <= 0:
        raise refuse('Form 990', '25', "Schedule H total expense (Form 990 Part IX line 25 column (A)) must be above zero.", "Schedule H total expense (Form 990 Part IX line 25 column (A)) must be above zero.")
    return _table(rows, PART1_LINES, te)


def part2(*, rows, total_expense, reviewed):
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule H requires an explicitly reviewed input set.", "Schedule H requires an explicitly reviewed input set.")
    te = money(total_expense if isinstance(total_expense, str) else str(total_expense))
    if te <= 0:
        raise refuse('Form 990', '25', "Schedule H total expense (Form 990 Part IX line 25 column (A)) must be above zero.", "Schedule H total expense (Form 990 Part IX line 25 column (A)) must be above zero.")
    return _table(rows, PART2_LINES, te)


def part3_line7(*, line5_medicare_revenue, line6_allowable_costs):
    """Surplus (positive) or shortfall (negative)."""
    return _a("line 5", line5_medicare_revenue) - _a("line 6", line6_allowable_costs)
