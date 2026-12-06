"""Tie-out between Schedule M-3 (Form 1120) Parts I and II, Schedule M-1 line 1, and Form 1120 page 1 line 28.

Sources and licence:
- The three equality rules are printed notes: Schedule M-3 (Form 1120), Rev. 12-2019, Part I line 11 and Part II
  line 30 notes (references/federal/irs/2025/f1120sm3--rev-2019-12.pdf), and the 2025 Form 1120 instructions
  (i1120--2025.pdf): "the amount on Schedule M-1, line 1, must equal the amount on Schedule M-3, Part I, line 11"
  when a corporation completes Schedule M-1 instead of Parts II and III. U.S. government work.
- OpenTaxSolver has no Schedule M-3 or Form 1120 code; nothing is copied from it.

Rules (all equalities, never recomputed or overwritten):
1. Part I, line 11 == Part II, line 30, column (a).
2. Part II, line 30, column (d) == Form 1120, page 1, line 28.
3. Schedule M-1, line 1 == Part I, line 11 (printed 2025 Form 1120 instruction).
A missing side is reported as not checked, not as a pass.
"""
from taxora.money import money


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def tie_out(*, part1_line_11=None, part2_line_30a=None, part2_line_30d=None, form1120_line_28=None,
            m1_line_1=None):
    """Return a list of (rule, status, detail); status is "PASS", "FAIL" or "NOT CHECKED"."""
    rules = [
        ("Part I line 11 = Part II line 30(a)", part1_line_11, part2_line_30a),
        ("Part II line 30(d) = Form 1120 page 1 line 28", part2_line_30d, form1120_line_28),
        ("Schedule M-1 line 1 = Part I line 11", m1_line_1, part1_line_11),
    ]
    results = []
    for name, left, right in rules:
        if left is None or right is None:
            results.append((name, "NOT CHECKED", "a side is missing"))
            continue
        if _m(left) == _m(right):
            results.append((name, "PASS", f"{_m(left)}"))
        else:
            results.append((name, "FAIL", f"{_m(left)} vs {_m(right)}"))
    return results


def render_tieout(**kwargs):
    lines = ["Schedule M-3 (Form 1120) tie-out"]
    for name, status, detail in tie_out(**kwargs):
        lines.append(f"  {status:<12} {name}  ({detail})")
    return "\n".join(lines) + "\n"
