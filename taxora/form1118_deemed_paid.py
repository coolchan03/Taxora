"""Form 1118 (Rev. 12-2025) Schedule C (taxes deemed paid on section 951(a)(1) inclusions, section 960(a))
and Schedule D (taxes deemed paid on section 951A inclusions, section 960(d)).

Sources: f1118--2025.pdf Schedules C and D; i1118--2025.pdf Schedule C columns 6-10 (Example 1: 50,000 and
200,000 of taxes at 800,000u / 1,000,000u = 0.800 give 40,000 and 160,000; 240,000 at 1,920,000u /
2,400,000u gives 192,000) and Schedule D columns 5-9 and Part II columns 1-4.
  Schedule C: column 9 = column 8(a) / column 6 (both in functional currency); column 10 = column 7 x
  column 9 (U.S. dollars); the column 10 total goes in Schedule B, Part I, column 3 of the category's line.
  Schedule D Part I: column 7 = column 5 / column 6; column 9 = column 7 x column 8. Part II: column 2 (the
  inclusion percentage) = column 1 (GILTI) / Part I column 5 total; column 3 = Part I column 9 total x
  column 2; column 4 = column 3 x 80%, to Schedule B, Part I, column 3 on the "951A" line.
The forms print no rounding for columns 9 and 7 (the example shows 0.800); the products here use the
unrounded ratio and are rounded half-up to the cent, and the ratios are shown to six places.
Column 8(b) (the inclusion in dollars) is information and isn't used.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.money import CENT, money

ZERO = Decimal("0.00")
SHOW = Decimal("0.000001")


def _amt(label, value, *, positive=False):
    if value is None:
        raise ValueError(f"Missing Form 1118 {label}.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO or (positive and amount == ZERO):
        raise ValueError(f"Form 1118 {label} must be {'more than' if positive else 'at least'} zero.")
    return amount


def _ratio(n, d):
    with localcontext() as ctx:
        ctx.prec = 40
        return n / d


def schedule_c(rows):
    """rows: [{"reference_id", "column6", "column7", "column8a"}] by subpart F income group."""
    if type(rows) is not list or not rows:
        raise ValueError("Form 1118 Schedule C needs at least one subpart F income group line.")
    out, total = [], ZERO
    for i, r in enumerate(rows, 1):
        if type(r) is not dict or set(r) != {"reference_id", "column6", "column7", "column8a"}:
            raise ValueError(f"Form 1118 Schedule C line {i} needs reference_id, column6, column7 and column8a.")
        c6 = _amt(f"Schedule C line {i} column 6", r["column6"], positive=True)
        c7 = _amt(f"Schedule C line {i} column 7", r["column7"])
        c8 = _amt(f"Schedule C line {i} column 8(a)", r["column8a"])
        if c8 > c6:
            raise ValueError(f"Form 1118 Schedule C line {i}: the inclusion can't be more than the group's net income.")
        ratio = _ratio(c8, c6)
        c10 = (c7 * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
        out.append({"reference_id": r["reference_id"], "9": ratio.quantize(SHOW, rounding=ROUND_HALF_UP), "10": c10})
        total += c10
    return {"lines": out, "total": total}


def schedule_d(*, part1, gilti):
    """part1: [{"reference_id", "column5", "column6", "column8"}] per CFC; gilti: Part II column 1 (one line)."""
    if type(part1) is not list or not part1:
        raise ValueError("Form 1118 Schedule D Part I needs at least one CFC.")
    rows, c5_total, c9_total = [], ZERO, ZERO
    for i, r in enumerate(part1, 1):
        if type(r) is not dict or set(r) != {"reference_id", "column5", "column6", "column8"}:
            raise ValueError(f"Form 1118 Schedule D Part I line {i} needs reference_id, column5, column6 and column8.")
        c5 = _amt(f"Schedule D line {i} column 5", r["column5"])
        c6 = _amt(f"Schedule D line {i} column 6", r["column6"], positive=True)
        c8 = _amt(f"Schedule D line {i} column 8", r["column8"])
        if c5 > c6:
            raise ValueError(f"Form 1118 Schedule D line {i}: the pro rata share can't be more than the tested income.")
        ratio = _ratio(c5, c6)
        c9 = (ratio * c8).quantize(CENT, rounding=ROUND_HALF_UP)
        rows.append({"reference_id": r["reference_id"], "7": ratio.quantize(SHOW, rounding=ROUND_HALF_UP), "9": c9})
        c5_total += c5
        c9_total += c9
    g = _amt("Schedule D Part II column 1 (GILTI)", gilti)
    if c5_total == ZERO:
        raise ValueError("Form 1118 Schedule D Part I column 5 total must be more than zero.")
    pct = _ratio(g, c5_total)
    if pct > 1:
        raise ValueError("Form 1118 Schedule D: the inclusion percentage can't be more than 100%.")
    c3 = (c9_total * pct).quantize(CENT, rounding=ROUND_HALF_UP)
    c4 = (c3 * Decimal("0.80")).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"part1": rows, "column5_total": c5_total, "column9_total": c9_total,
            "part2": {"1": g, "2": pct.quantize(SHOW, rounding=ROUND_HALF_UP), "3": c3, "4": c4}}


def schedule_e(*, part1, part2=None):
    """Schedule E (PTEP). part1 rows: {"reference_id", "column7", "column8", "column9", "column12",
    "column13", "column14", "column15", "column16"}: column 10 = 9 / 7; column 11 = 8 x 10 (taxes deemed
    paid under section 960(b)(1)); totals of columns 11-16. Column 11 goes in Schedule B Part I column 3,
    column 14 in column 2(b)(1), columns 12 and 15 in Schedule G line F and 13 and 16 in line H.
    part2 rows (lower-tier, section 960(b)(2)): {"reference_id", "column10", "column11", "column12"}:
    column 13 = 12 / 10; column 14 = 11 x 13."""
    if type(part1) is not list or not part1:
        raise ValueError("Form 1118 Schedule E Part I needs at least one PTEP distribution line.")
    keys1 = {"reference_id", "column7", "column8", "column9", "column12", "column13", "column14", "column15",
             "column16"}
    lines, totals = [], {str(c): ZERO for c in range(11, 17)}
    for i, r in enumerate(part1, 1):
        if type(r) is not dict or set(r) != keys1:
            raise ValueError(f"Form 1118 Schedule E Part I line {i} needs " + ", ".join(sorted(keys1)) + ".")
        c7 = _amt(f"Schedule E line {i} column 7", r["column7"], positive=True)
        c8 = _amt(f"Schedule E line {i} column 8", r["column8"])
        c9 = _amt(f"Schedule E line {i} column 9", r["column9"])
        if c9 > c7:
            raise ValueError(f"Form 1118 Schedule E line {i}: the distribution can't be more than the PTEP in the group.")
        ratio = _ratio(c9, c7)
        row = {"reference_id": r["reference_id"], "10": ratio.quantize(SHOW, rounding=ROUND_HALF_UP),
               "11": (c8 * ratio).quantize(CENT, rounding=ROUND_HALF_UP)}
        for c in ("12", "13", "14", "15", "16"):
            row[c] = _amt(f"Schedule E line {i} column {c}", r["column" + c])
        if row["12"] + row["13"] > row["11"]:
            raise ValueError(f"Form 1118 Schedule E line {i}: columns 12 and 13 can't be more than column 11.")
        if row["15"] + row["16"] > row["14"]:
            raise ValueError(f"Form 1118 Schedule E line {i}: columns 15 and 16 can't be more than column 14.")
        for c in totals:
            totals[c] += row[c]
        lines.append(row)
    lower = []
    for i, r in enumerate(part2 or [], 1):
        if type(r) is not dict or set(r) != {"reference_id", "column10", "column11", "column12"}:
            raise ValueError(f"Form 1118 Schedule E Part II line {i} needs reference_id, column10, column11 and column12.")
        c10 = _amt(f"Schedule E Part II line {i} column 10", r["column10"], positive=True)
        c12 = _amt(f"Schedule E Part II line {i} column 12", r["column12"])
        if c12 > c10:
            raise ValueError(f"Form 1118 Schedule E Part II line {i}: the distribution can't be more than the PTEP.")
        ratio = _ratio(c12, c10)
        lower.append({"reference_id": r["reference_id"], "13": ratio.quantize(SHOW, rounding=ROUND_HALF_UP),
                      "14": (_amt(f"Schedule E Part II line {i} column 11", r["column11"]) * ratio)
                      .quantize(CENT, rounding=ROUND_HALF_UP)})
    return {"part1": lines, "totals": totals, "part2": lower}


G_LINES = ("A", "B", "C", "D", "E", "F", "G", "H", "I")


def schedule_g(lines, *, schedule_e_result=None):
    """Schedule G Part I lines A-I and their total (to Schedule B Part II line 3). Lines F and H add the
    Schedule E columns 12 + 15 and 13 + 16 when a Schedule E result is given."""
    if type(lines) is not dict or set(lines) - set(G_LINES):
        raise ValueError("Form 1118 Schedule G takes lines A through I.")
    out = {k: _amt(f"Schedule G line {k}", lines.get(k, "0")) for k in G_LINES}
    if schedule_e_result is not None:
        t = schedule_e_result["totals"]
        out["F"] += t["12"] + t["15"]
        out["H"] += t["13"] + t["16"]
    out["total"] = sum((out[k] for k in G_LINES), ZERO)
    return out
