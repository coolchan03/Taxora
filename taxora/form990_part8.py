"""Form 990 (2025) Part VIII Statement of Revenue: net lines, column totals and the Part I lines
8-12 they feed.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf Part VIII and Part I
lines 8-12.
  1h = 1a-1f; 1g (noncash) is a memo amount included in 1a-1f and can't exceed 1h;
  2g = 2a-2f; 6c = 6a - 6b for each of (i) real and (ii) personal; 6d = 6c(i) + 6c(ii);
  7c = 7a - 7b for each of (i) securities and (ii) other; 7d = 7c(i) + 7c(ii);
  8c = 8a - 8b; 9c = 9a - 9b; 10c = 10a - 10b; 11e = 11a-11d;
  12 = 1h + 2g + 3 + 4 + 5 + 6d + 7d + 8c + 9c + 10c + 11e, for each of columns (A)-(D).
Part I (column A): line 8 = 1h; 9 = 2g; 10 = lines 3, 4 and 7d; 11 = lines 5, 6d, 8c, 9c, 10c, 11e.

Refused (ValueError): a negative amount where the form gives none (net lines 6d, 7d, 8c, 9c, 10c
may be a loss); a missing entry; 1g above 1h; an unreviewed input set.
Not built: the business codes, the line 8a memo, and the Part VIII column (B)-(D) classification
rules (what is related or exempt function revenue, unrelated business revenue, or excluded under
sections 512-514): those columns are entered and totaled, not decided.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
COLS = ("A", "B", "C", "D")
CONTRIB = ("1a", "1b", "1c", "1d", "1e", "1f")
PROGRAM = ("2a", "2b", "2c", "2d", "2e", "2f")
PLAIN = ("3", "4", "5")
NET = ("6d", "7d", "8c", "9c", "10c")  # may be a loss
MISC = ("11a", "11b", "11c", "11d")


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Form 990 Part VIII entry: {label}; enter 0.00 if none.", f"Missing Form 990 Part VIII entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0 and not signed:
        raise refuse('Form 990', 'n/a', f"Form 990 Part VIII {label} can't be negative.", f"Form 990 Part VIII {label} can't be negative.")
    return amount


def _sum(values):
    return sum(values, ZERO)


def net(label, gross, expenses):
    """A gross-less-expense line (6c, 7c, 8c, 9c or 10c); the result may be a loss."""
    return _amt(f"{label} gross", gross) - _amt(f"{label} expenses", expenses)


def net_rents(*, real_gross, real_expenses, personal_gross, personal_expenses):
    c1 = net("6a/6b real", real_gross, real_expenses)
    c2 = net("6a/6b personal", personal_gross, personal_expenses)
    return {"6c_real": c1, "6c_personal": c2, "6d": c1 + c2}


def net_sales(*, securities_gross, securities_basis, other_gross, other_basis):
    c1 = net("7a/7b securities", securities_gross, securities_basis)
    c2 = net("7a/7b other", other_gross, other_basis)
    return {"7c_securities": c1, "7c_other": c2, "7d": c1 + c2}


def column_total(col, entries, label):
    v = {}
    for k in CONTRIB + PROGRAM + PLAIN + MISC:
        v[k] = _amt(f"column ({label}) line {k}", entries.get(k))
    for k in NET:
        v[k] = _amt(f"column ({label}) line {k}", entries.get(k), signed=True)
    l1h = _sum(v[k] for k in CONTRIB)
    l2g = _sum(v[k] for k in PROGRAM)
    l11e = _sum(v[k] for k in MISC)
    l12 = l1h + l2g + v["3"] + v["4"] + v["5"] + v["6d"] + v["7d"] + v["8c"] + v["9c"] \
        + v["10c"] + l11e
    return {"1h": l1h, "2g": l2g, "11e": l11e, "12": l12, "lines": v}


def part8(*, columns, line1g, reviewed):
    """columns: {"A": {line: amount}, "B": ..., "C": ..., "D": ...} using the keys above.
    line1g: noncash contributions memo (column A)."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part VIII requires an explicitly reviewed input set.", "Form 990 Part VIII requires an explicitly reviewed input set.")
    if set(columns) != set(COLS):
        raise refuse('Form 990', 'n/a', "Form 990 Part VIII needs columns (A) through (D); enter 0.00 lines.", "Form 990 Part VIII needs columns (A) through (D); enter 0.00 lines.")
    out = {c: column_total(c, columns[c], c) for c in COLS}
    a = out["A"]
    g = _amt("line 1g", line1g)
    if g > a["1h"]:
        raise refuse('Form 990', '1g', "Form 990 Part VIII line 1g (noncash) can't be more than line 1h.", "Form 990 Part VIII line 1g (noncash) can't be more than line 1h.")
    v = a["lines"]
    part1 = {"8": a["1h"], "9": a["2g"], "10": v["3"] + v["4"] + v["7d"],
             "11": v["5"] + v["6d"] + v["8c"] + v["9c"] + v["10c"] + a["11e"]}
    if _sum(part1.values()) != a["12"]:
        raise refuse('Form 990', '8', "Form 990 Part I lines 8-11 don't add up to Part VIII line 12.", "Form 990 Part I lines 8-11 don't add up to Part VIII line 12.")
    return {"columns": {c: {k: out[c][k] for k in ("1h", "2g", "11e", "12")} for c in COLS},
            "part1_lines_8_to_11": part1, "part1_line_12": a["12"],
            "part1_line_7a": out["C"]["12"], "line_1g": g}
