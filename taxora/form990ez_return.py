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
Part I and the end-of-year balance sheet use taxora/form990ez_part1.py. Parts IV-VI come from taxora/form990ez_parts4_6.py when
``other_information`` is given; the schedules themselves are separate calls.
"""
from __future__ import annotations

from decimal import Decimal

from taxora.form990ez_part1 import part1, part2_balance
from taxora import form990ez_parts4_6 as parts4_6
from taxora.money import money

FORM = "Form 990-EZ"
ZERO = Decimal("0.00")
RECEIPTS_LIMIT = Decimal("200000.00")
ASSETS_LIMIT = Decimal("500000.00")
PROGRAM_LINES = ("28a", "29a", "30a", "31a")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing {FORM} {label}; enter 0 if none.")
    v = money(str(value))
    if v < 0:
        raise ValueError(f"{FORM} {label} can't be negative.")
    return v


def form990ez(*, part1_inputs, beginning, end, program_expenses=None, other_information=None):
    """part1_inputs: Part I lines 1-4, 5a, 5b, 6a-6c, 7a, 7b, 8, 10-16 and 20 (line 19 comes
    from Part II column (A)). beginning / end: Part II lines 22, 23, 24 and 26.
    program_expenses: Part III lines 28a, 29a, 30a, 31a."""
    p1_in = dict(part1_inputs or {})
    if "19" in p1_in:
        raise ValueError("Part I line 19 comes from Part II line 27, column (A); don't enter it.")
    col_a = part2_balance(beginning)
    col_b = part2_balance(end)
    p1_in["19"] = col_a["27"]
    p1 = part1(p1_in)
    if col_b["27"] != p1["21"]:
        raise ValueError(f"{FORM} Part II line 27, column (B) {col_b['27']} must agree with "
                         f"Part I line 21 {p1['21']}.")
    receipts = (p1["9"] + _amt("line 5b", p1_in.get("5b")) + _amt("line 6c", p1_in.get("6c"))
                + _amt("line 7b", p1_in.get("7b")))
    if receipts >= RECEIPTS_LIMIT or col_b["25"] >= ASSETS_LIMIT:
        raise ValueError(f"Gross receipts {receipts} or total assets {col_b['25']} are at or "
                         "over the Form 990-EZ limits ($200,000 / $500,000); file Form 990.")
    prog = dict(program_expenses or {})
    extra = set(prog) - set(PROGRAM_LINES)
    if extra:
        raise ValueError(f"Unknown {FORM} Part III lines: {sorted(extra)}.")
    p3 = {k: _amt(f"Part III line {k}", prog.get(k, "0")) for k in PROGRAM_LINES}
    p3["32"] = sum((p3[k] for k in PROGRAM_LINES), ZERO)
    if p3["32"] > p1["17"]:
        raise ValueError(f"{FORM} Part III line 32 {p3['32']} can't be more than Part I line 17 "
                         f"total expenses {p1['17']}.")
    other = None
    if other_information is not None:
        # Parts IV-VI (taxora.form990ez_parts4_6); line 39 is checked against Part I line 9.
        o = dict(other_information)
        if set(o) - {"part4", "part5", "part6"} or "part5" not in o or "part4" not in o:
            raise ValueError(f"{FORM} other_information takes part4, part5 and (section 501(c)(3)) part6.")
        p5_in = dict(o["part5"])
        if "line9" in p5_in:
            raise ValueError(f"{FORM} Part V line 39 is checked against Part I line 9 from the return; don't enter it.")
        p5 = parts4_6.part5(**p5_in, line9=str(p1["9"]))
        c3 = p5_in.get("section") in ("3", "4947(a)(1)")
        if c3 != ("part6" in o):
            raise ValueError(f"{FORM} Part VI is for section 501(c)(3) organizations only, and they must complete it.")
        other = {"part4": parts4_6.part4(o["part4"]), "part5": p5,
                 "part6": parts4_6.part6(**o["part6"]) if c3 else None}
        other["required"] = p5["required"] + (other["part6"]["required"] if c3 else [])
    return {"L": receipts, "part1": dict(p1, **{"19": col_a["27"]}),
            "part2": {"A": dict(col_a), "B": dict(col_b)}, "part3": p3, "other": other}
