"""Schedule M-3 (Form 1120-S) (Rev. December 2019), used for 2025: Parts I, II and III arithmetic and ties.

Sources: Schedule M-3 (Form 1120-S) (Rev. 12-2019), https://www.irs.gov/pub/irs-pdf/f1120ss3.pdf, and its
instructions (Rev. December 2019), https://www.irs.gov/pub/irs-pdf/i1120ss3.pdf, which say they "will no
longer be updated annually, unless necessary" (both read 2026-12-24, pinned in source_registry):
  - Part I line 11 combines lines 4 through 10; lines 5a and 6a (net income of nonincludible entities)
    print in parentheses and lines 5b and 6b are losses "enter[ed] as a positive amount", so line 11 =
    4a - 5a + 5b - 6a + 6b + 7a + 7b + 7c + 8 + 9 + 10;
  - Part II line 23 combines lines 1 through 22, line 24 is Part III line 32 "reporting positive amounts as
    negative and negative amounts as positive", and line 26 combines lines 23 through 25;
  - "Line 26, column (a), must equal Part I, line 11, and column (d) must equal Form 1120-S, Schedule K,
    line 18";
  - Part III line 32 combines lines 1 through 31; line 22 is reserved;
  - line 21a column (a) holds all income statement gains and losses on dispositions, reversed in column
    (b) or (c); the tax amounts go on lines 21b-21g (instructions, Line 21a);
  - each row: column (a) plus (b) plus (c) equals column (d); line 25 has no column (b) or (c).
A corporation with total assets under $50 million may complete Part I only and Schedule M-1 instead of
Parts II and III; then Schedule M-1 line 1 must equal Part I line 11 (instructions, Completing Schedule M-3).
Calculations only; not a printable form.
"""
from decimal import Decimal

from taxora.individual_payroll import guided
from taxora.money import money
from taxora.source_registry import require_verified

FORM = "Schedule M-3 (Form 1120-S)"
ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c", "d")
PART1_LINES = ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10")
PART2_INPUT = tuple(str(n) for n in range(1, 21)) + ("21a", "21b", "21c", "21d", "21e", "21f", "21g", "22", "25")
PART3_INPUT = tuple(str(n) for n in range(1, 23)) + ("23a", "23b") + tuple(str(n) for n in range(24, 32))
FIFTY_MILLION = Decimal("50000000.00")
TEN_MILLION = Decimal("10000000.00")


def _fail(line, message, fix):
    raise guided(FORM, line, message, fix)


def _amt(line, value):
    if isinstance(value, bool) or value is None:
        _fail(line, f"Line {line} needs an amount.", f"Enter line {line}; use 0.00 for a blank line.")
    try:
        return money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(line, f"Line {line} must be an amount in dollars and cents.", f"Enter line {line} as an amount.")


def part1(lines):
    if type(lines) is not dict or set(lines) != set(PART1_LINES):
        _fail("Part I", "Part I needs lines " + ", ".join(PART1_LINES) + ".", "Give every Part I line; 0.00 for blank.")
    v = {k: _amt(f"Part I {k}", lines[k]) for k in PART1_LINES}
    for k in ("5a", "5b", "6a", "6b"):
        if v[k] < 0:
            _fail(f"Part I {k}", f"Part I line {k} is entered as a positive amount.", "Enter the amount without a sign.")
    line11 = (v["4a"] - v["5a"] + v["5b"] - v["6a"] + v["6b"] + v["7a"] + v["7b"] + v["7c"]
              + v["8"] + v["9"] + v["10"])
    return dict(v, **{"11": line11})


def _rows(part, rows, required):
    if type(rows) is not dict or set(rows) != set(required):
        missing = sorted(set(required) - set(rows)) if type(rows) is dict else list(required)
        extra = sorted(set(rows) - set(required)) if type(rows) is dict else []
        _fail(part, f"{part} needs every input line (missing {missing[:3]}, unknown {extra[:3]}).",
              f"Give each {part} input line with columns a, b, c and d (0.00 for blank).")
    out = {}
    for key in required:
        cols = rows[key]
        if type(cols) is not dict or set(cols) != set(COLUMNS):
            _fail(f"{part} {key}", f"{part} line {key} needs exactly columns a, b, c and d.", "Give all four columns.")
        cols = {c: _amt(f"{part} {key}({c})", cols[c]) for c in COLUMNS}
        if cols["a"] + cols["b"] + cols["c"] != cols["d"]:
            _fail(f"{part} {key}", f"{part} line {key}: (a) + (b) + (c) doesn't equal (d) {cols['d']}.",
                  "Split the difference on this line into its temporary and permanent parts.")
        out[key] = cols
    return out


def _sum(rows, keys):
    return {c: sum((rows[k][c] for k in keys), ZERO) for c in COLUMNS}


def reconcile(*, part1_lines, part2_rows=None, part3_rows=None, schedule_k_line18=None,
              schedule_m1_line1=None, total_assets_end=None):
    """Part I always; Parts II and III unless the corporation, with total assets under $50 million, completes
    Schedule M-1 instead (give schedule_m1_line1 and no Parts II/III)."""
    require_verified("f1120ss3", 2025)
    require_verified("i1120ss3", 2025)
    p1 = part1(part1_lines)
    if part2_rows is None and part3_rows is None:
        assets = _amt("total assets", total_assets_end) if total_assets_end is not None else None
        if assets is None or assets >= FIFTY_MILLION:
            _fail("Parts II and III", "With total assets of $50 million or more at year end, Schedule M-3 is "
                  "completed entirely.", "Give Parts II and III, or total_assets_end under $50 million.")
        if schedule_m1_line1 is None or _amt("Schedule M-1 line 1", schedule_m1_line1) != p1["11"]:
            _fail("Part I 11", f"Schedule M-1 line 1 must equal Part I line 11 ({p1['11']}) when Schedule M-1 "
                  "is completed instead of Parts II and III.", "Make Schedule M-1 line 1 equal Part I line 11.")
        return {"part1": p1, "part2": None, "part3": None, "form": FORM}
    if part2_rows is None or part3_rows is None:
        _fail("Parts II and III", "Give both Parts II and III, or neither.", "Add the missing part.")
    p2 = _rows("Part II", part2_rows, PART2_INPUT)
    p3 = _rows("Part III", part3_rows, PART3_INPUT)
    if p2["25"]["b"] or p2["25"]["c"]:
        _fail("Part II 25", "Line 25 is for items with no differences; columns (b) and (c) must be zero.",
              "Move the differences to their own lines.")
    if p3["22"] != {c: ZERO for c in COLUMNS}:
        _fail("Part III 22", "Part III line 22 is reserved.", "Enter zero on line 22.")
    if p2["21a"]["d"]:
        _fail("Part II 21a", "Line 21a column (d) must be zero: the income statement amount is reversed in "
              "column (b) or (c) and the tax amounts go on lines 21b-21g.", "Move the tax amount to lines 21b-21g.")
    for key in ("21b", "21c", "21d", "21e", "21f", "21g"):
        if p2[key]["a"]:
            _fail(f"Part II {key}", f"Line {key} column (a) must be zero: income statement gains and losses on "
                  "dispositions all go on line 21a.", "Move the amount to line 21a column (a).")
    line32 = _sum(p3, PART3_INPUT)
    line23 = _sum(p2, [k for k in PART2_INPUT if k != "25"])
    line24 = {c: -line32[c] for c in COLUMNS}
    line26 = {c: line23[c] + line24[c] + p2["25"][c] for c in COLUMNS}
    if line26["a"] != p1["11"]:
        _fail("Part II 26(a)", f"Part II line 26 column (a) {line26['a']} doesn't equal Part I line 11 {p1['11']}.",
              "Correct the income statement amounts in column (a).")
    if schedule_k_line18 is not None and line26["d"] != _amt("Schedule K line 18", schedule_k_line18):
        _fail("Part II 26(d)", f"Part II line 26 column (d) {line26['d']} doesn't equal Schedule K line 18 "
              f"{schedule_k_line18}.", "Correct the tax return amounts in column (d).")
    return {"part1": p1, "part2": dict(p2, **{"23": line23, "24": line24, "26": line26}),
            "part3": dict(p3, **{"32": line32}), "form": FORM}
