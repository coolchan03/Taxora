"""Form 990 (2025) Part IX Statement of Functional Expenses: line 25 totals, the (A)=(B)+(C)+(D)
tie, and the Part I lines 13-17 and 16b they feed.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf Part IX and
Part I lines 13-17, 16a-b.
  Line 25 = lines 1 through 24e in each column. Section 501(c)(3) and 501(c)(4) organizations
  complete columns (A)-(D) and each line must satisfy (A) = (B) + (C) + (D); other organizations
  complete column (A) only.
  Part I: 13 = lines 1-3; 14 = line 4; 15 = lines 5-10; 16a = line 11e (column A); 16b = line 25
  column (D); 17 = lines 11a-d, 11f, 11g, 12-24e (column A).
  Lines 11g and 24e over 10% of line 25 column (A) must be itemized on Schedule O: reported here as
  a flag, not computed.
Refused (ValueError): a missing line, negative amount, a column split that doesn't tie, a column
(B)-(D) entry for an organization that completes only column (A), an unreviewed input set.
Not built: the Part IV link checks (lines 15, 16, 17, 21, 22) and Part VII compensation tie to
lines 5-6; the line 26 joint-cost allocation (entered as a memo only).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
         "11a", "11b", "11c", "11d", "11e", "11f", "11g",
         "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23",
         "24a", "24b", "24c", "24d", "24e")
SPLIT = ("B", "C", "D")


def _amt(label, value):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Form 990 Part IX entry: {label}; enter 0.00 if none.", f"Missing Form 990 Part IX entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 990', 'n/a', f"Form 990 Part IX {label} can't be negative.", f"Form 990 Part IX {label} can't be negative.")
    return amount


def _sum(values):
    return sum(values, ZERO)


def part9(*, column_a, split=None, line26_joint_costs="0", reviewed):
    """column_a: {line: total expenses}; split: {"B": {...}, "C": {...}, "D": {...}} for
    501(c)(3) and 501(c)(4) organizations, or None for column (A) only."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part IX requires an explicitly reviewed input set.", "Form 990 Part IX requires an explicitly reviewed input set.")
    a = {k: _amt(f"column (A) line {k}", column_a.get(k)) for k in LINES}
    unknown = sorted(set(column_a) - set(LINES))
    if unknown:
        raise refuse('Form 990', 'n/a', f"Form 990 Part IX has no line(s) {', '.join(unknown)}.", f"Form 990 Part IX has no line(s) {', '.join(unknown)}.")
    line25 = _sum(a.values())
    cols = {"A": line25}
    if split is None:
        part1_16b = None
    else:
        if set(split) != set(SPLIT):
            raise refuse('Form 990', 'n/a', "Form 990 Part IX needs columns (B), (C) and (D) with column (A).", "Form 990 Part IX needs columns (B), (C) and (D) with column (A).")
        parts = {c: {k: _amt(f"column ({c}) line {k}", split[c].get(k)) for k in LINES}
                 for c in SPLIT}
        for k in LINES:
            if parts["B"][k] + parts["C"][k] + parts["D"][k] != a[k]:
                raise refuse('Form 990', 'see message', f"Form 990 Part IX line {k}: columns (B)+(C)+(D) must equal column (A).", f"Form 990 Part IX line {k}: columns (B)+(C)+(D) must equal column (A).")
        for c in SPLIT:
            cols[c] = _sum(parts[c].values())
        part1_16b = cols["D"]
    joint = _amt("line 26 joint costs", line26_joint_costs)
    l11g, l24e = a["11g"], a["24e"]
    over = (line25 > 0 and l11g * 10 > line25, line25 > 0 and l24e * 10 > line25)
    part1 = {
        "13": a["1"] + a["2"] + a["3"],
        "14": a["4"],
        "15": _sum(a[k] for k in ("5", "6", "7", "8", "9", "10")),
        "16a": a["11e"],
        "17": line25 - (a["1"] + a["2"] + a["3"] + a["4"]
                        + _sum(a[k] for k in ("5", "6", "7", "8", "9", "10")) + a["11e"]),
    }
    if _sum(part1[k] for k in ("13", "14", "15", "16a", "17")) != line25:
        raise refuse('Form 990', '13', "Form 990 Part I lines 13-17 don't add up to Part IX line 25.", "Form 990 Part I lines 13-17 don't add up to Part IX line 25.")
    return {"25": cols, "part1_lines_13_to_17": part1, "part1_line_16b": part1_16b,
            "line_26_joint_costs_memo": joint,
            "schedule_o_required": {"11g": over[0], "24e": over[1]}}
