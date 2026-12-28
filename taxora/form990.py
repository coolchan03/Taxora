"""Form 990 (2025) core figures: Parts VIII, IX, X, XI and the Part I summary.

Sources: f990--2025.pdf (Part I lines 7a-22, Part VIII lines 1a-12, Part IX lines 1-26,
Part X lines 1-33, Part XI lines 1-10) and i990--2025.pdf:
- Part VIII line 1h adds lines 1a-1f; line 1g (noncash) is a memo amount inside 1a-1f.
- Line 6c = 6a - 6b for columns (i) and (ii); 6d adds 6c (i) and (ii). Line 7 the same.
- Line 12, column (A): lines 1h, 2g, 3-5, 6d, 7d, 8c, 9c, 10c and 11e. Columns (B)-(D): lines
  2a-2f, 3, 4, 5, 6d, 7d, 8c, 9c, 10c and 11a-11d; (B) + (C) + (D) + line 1h = (A).
- Part IX line 25: section 501(c)(3) and 501(c)(4) organizations total all four columns;
  others complete column (A) only. Lines 1-4 have no column (C) or (D) on the printed form.
  Line 26 (joint costs) is a memo line, not part of line 25.
- Part X: 10c = 10a - 10b; 16 adds 1-15 and must equal 33; 26 adds 17-25; 32 is 27 + 28 for
  organizations that follow FASB ASC 958, otherwise 29 + 30 + 31; 33 = 26 + 32.
- Part XI: 3 = 1 - 2; 10 combines 3 through 9 and must equal Part X line 32, column (B);
  line 4 must equal Part X line 32, column (A).
- Part I: lines 7a-22 as printed (each with the Part VIII, IX or X lines it names).
Each Part VIII revenue line other than line 1 is entered by column (B), (C) and (D) and
column (A) is their sum; lines 6d, 7d, 8c, 9c and 10c are figured from their parts and the
entered columns must add to that figure. Schedules (A-R), Parts III-VII and XII are not here.
"""
from __future__ import annotations

from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 990"
ZERO = Decimal("0.00")
COLS = ("B", "C", "D")
LINE1 = ("1a", "1b", "1c", "1d", "1e", "1f")
PROGRAM = ("2a", "2b", "2c", "2d", "2e", "2f")
SIMPLE_REVENUE = ("3", "4", "5")
MISC = ("11a", "11b", "11c", "11d")
EXPENSE_LINES = (
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
    "11a", "11b", "11c", "11d", "11e", "11f", "11g",
    "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23",
    "24a", "24b", "24c", "24d", "24e")
GRANT_LINES = ("1", "2", "3", "4")
ASSET_LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "11", "12", "13", "14", "15")
LIABILITY_LINES = ("17", "18", "19", "20", "21", "22", "23", "24", "25")
FASB_LINES = ("27", "28")
OTHER_NET_LINES = ("29", "30", "31")
PART11_ENTRIES = ("5", "6", "7", "8", "9")


def _amt(label, value, *, signed=True):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing {FORM} {label}; enter 0 if none.", f"Missing {FORM} {label}; enter 0 if none.")
    v = money(str(value))
    if v < 0 and not signed:
        raise refuse(FORM, 'n/a', f"{FORM} {label} can't be negative.", f"{FORM} {label} can't be negative.")
    return v


def _known(entries, allowed, label):
    extra = set(entries or {}) - set(allowed)
    if extra:
        raise refuse(FORM, 'n/a', f"Unknown {FORM} {label} lines: {sorted(extra)}.", f"Unknown {FORM} {label} lines: {sorted(extra)}.")


def _cols(row, label):
    row = dict(row or {})
    _known(row, COLS, f"{label} columns")
    vals = {c: _amt(f"{label} column ({c})", row.get(c, "0")) for c in COLS}
    vals["A"] = vals["B"] + vals["C"] + vals["D"]
    return vals


def _split(total, row, label):
    """Columns (B)-(D) for a line whose column (A) is figured from its parts."""
    if row is None:
        row = {"B": total}
    vals = _cols(row, label)
    if vals["A"] != total:
        raise refuse(FORM, 'n/a', f"{FORM} Part VIII {label}: columns (B)-(D) add to {vals['A']} but the "
                         f"line is {total}.", f"{FORM} Part VIII {label}: columns (B)-(D) add to {vals['A']} but the "
                         f"line is {total}.")
    return vals


def _pair(entries, line, label):
    e = dict(entries.get(line) or {})
    _known(e, ("a_i", "a_ii", "b_i", "b_ii"), f"Part VIII line {line}")
    v = {k: _amt(f"Part VIII line {line}{k[0]} ({k[2:]})", e.get(k, "0"),
                 signed=False) for k in ("a_i", "a_ii", "b_i", "b_ii")}
    v["c_i"] = v["a_i"] - v["b_i"]
    v["c_ii"] = v["a_ii"] - v["b_ii"]
    v["d"] = v["c_i"] + v["c_ii"]
    return v


def _net(entries, line):
    e = dict(entries.get(line) or {})
    _known(e, ("a", "b"), f"Part VIII line {line}")
    a = _amt(f"Part VIII line {line}a", e.get("a", "0"), signed=False)
    b = _amt(f"Part VIII line {line}b", e.get("b", "0"), signed=False)
    return {"a": a, "b": b, "c": a - b}


def part8(entries):
    """Part VIII. entries keys:
    1a-1f, 1g (amounts); 2a-2f, 3, 4, 5, 11a-11d ({"B","C","D"});
    6, 7 ({"a_i","a_ii","b_i","b_ii"}); 8, 9, 10 ({"a","b"}), with 8a not including
    contributions reported on line 1c; 6d, 7d, 8c, 9c, 10c ({"B","C","D"} split of the
    figured amount; all to column (B) when left out).
    """
    e = dict(entries or {})
    _known(e, LINE1 + ("1g",) + PROGRAM + SIMPLE_REVENUE + MISC
           + ("6", "7", "8", "9", "10", "6d", "7d", "8c", "9c", "10c"), "Part VIII")
    out = {k: _amt(f"Part VIII line {k}", e.get(k, "0"), signed=False) for k in LINE1}
    out["1g"] = _amt("Part VIII line 1g", e.get("1g", "0"), signed=False)
    out["1h"] = sum((out[k] for k in LINE1), ZERO)
    if out["1g"] > out["1h"]:
        raise refuse(FORM, '1g', "Part VIII line 1g (noncash) is included in lines 1a-1f and can't be "
                         "more than line 1h.", "Part VIII line 1g (noncash) is included in lines 1a-1f and can't be "
                         "more than line 1h.")
    for k in PROGRAM:
        out[k] = _cols(e.get(k), f"Part VIII line {k}")
    out["2g"] = {c: sum((out[k][c] for k in PROGRAM), ZERO) for c in ("A",) + COLS}
    for k in SIMPLE_REVENUE:
        out[k] = _cols(e.get(k), f"Part VIII line {k}")
    out["6"] = _pair(e, "6", "rents")
    out["7"] = _pair(e, "7", "sales of assets")
    out["6d"] = _split(out["6"]["d"], e.get("6d"), "line 6d")
    out["7d"] = _split(out["7"]["d"], e.get("7d"), "line 7d")
    for k in ("8", "9", "10"):
        out[k] = _net(e, k)
        out[k + "c"] = _split(out[k]["c"], e.get(k + "c"), f"line {k}c")
    for k in MISC:
        out[k] = _cols(e.get(k), f"Part VIII line {k}")
    out["11e"] = {c: sum((out[k][c] for k in MISC), ZERO) for c in ("A",) + COLS}
    rows = PROGRAM + SIMPLE_REVENUE + ("6d", "7d", "8c", "9c", "10c") + MISC
    line12 = {c: sum((out[k][c] for k in rows), ZERO) for c in COLS}
    line12["A"] = out["1h"] + sum((out[k]["A"] for k in ("2g",) + SIMPLE_REVENUE
                                   + ("6d", "7d", "8c", "9c", "10c", "11e")), ZERO)
    if line12["B"] + line12["C"] + line12["D"] + out["1h"] != line12["A"]:
        raise AssertionError("Part VIII line 12 columns don't tie")
    out["12"] = line12
    return out


def part9(entries, *, all_columns):
    """Part IX. entries: {line: {"A": ...}} or, with all_columns (501(c)(3) and (c)(4)),
    {line: {"B","C","D"}} where column (A) is the sum. Lines 1-4 take no (C) or (D)."""
    e = dict(entries or {})
    _known(e, EXPENSE_LINES + ("26",), "Part IX")
    out = {}
    for k in EXPENSE_LINES:
        row = dict(e.get(k) or {})
        if all_columns:
            if "A" in row:
                raise refuse(FORM, 'see message', f"Part IX line {k}: enter columns (B)-(D); (A) is their sum.", f"Part IX line {k}: enter columns (B)-(D); (A) is their sum.")
            vals = _cols(row, f"Part IX line {k}")
            if k in GRANT_LINES and (vals["C"] or vals["D"]):
                raise refuse(FORM, 'see message', f"Part IX line {k} has no column (C) or (D).", f"Part IX line {k} has no column (C) or (D).")
        else:
            _known(row, ("A",), f"Part IX line {k} columns")
            vals = {"A": _amt(f"Part IX line {k}", row.get("A", "0"))}
        out[k] = vals
    cols = ("A",) + COLS if all_columns else ("A",)
    out["25"] = {c: sum((out[k][c] for k in EXPENSE_LINES), ZERO) for c in cols}
    if "26" in e:
        if not all_columns:
            raise refuse(FORM, '26', "Part IX line 26 (joint costs) is for organizations completing "
                             "all columns.", "Part IX line 26 (joint costs) is for organizations completing "
                             "all columns.")
        out["26"] = _cols(e["26"], "Part IX line 26")
    return out


def _balance_column(values, *, net_assets_style, col):
    v = dict(values or {})
    allowed = ASSET_LINES + ("10a", "10b") + LIABILITY_LINES + FASB_LINES + OTHER_NET_LINES
    _known(v, allowed, f"Part X column ({col})")
    out = {k: _amt(f"Part X line {k} ({col})", v.get(k, "0")) for k in allowed}
    if out["10b"] > out["10a"]:
        raise refuse(FORM, '10b', f"Part X line 10b ({col}) can't be more than line 10a.", f"Part X line 10b ({col}) can't be more than line 10a.")
    out["10c"] = out["10a"] - out["10b"]
    out["16"] = sum((out[k] for k in ASSET_LINES), ZERO) + out["10c"]
    out["26"] = sum((out[k] for k in LIABILITY_LINES), ZERO)
    if net_assets_style == "fasb":
        if any(out[k] for k in OTHER_NET_LINES):
            raise refuse(FORM, '27', "FASB ASC 958 organizations complete lines 27 and 28, not 29-31.", "FASB ASC 958 organizations complete lines 27 and 28, not 29-31.")
        out["32"] = out["27"] + out["28"]
    else:
        if any(out[k] for k in FASB_LINES):
            raise refuse(FORM, '29', "Organizations not following FASB ASC 958 complete lines 29-31.", "Organizations not following FASB ASC 958 complete lines 29-31.")
        out["32"] = out["29"] + out["30"] + out["31"]
    out["33"] = out["26"] + out["32"]
    if out["16"] != out["33"]:
        raise refuse(FORM, '16', f"Part X column ({col}): line 16 total assets {out['16']} must equal "
                         f"line 33 {out['33']}.", f"Part X column ({col}): line 16 total assets {out['16']} must equal "
                         f"line 33 {out['33']}.")
    return out


def part10(*, beginning, end, net_assets_style):
    if net_assets_style not in ("fasb", "other"):
        raise refuse(FORM, 'n/a', "net_assets_style must be 'fasb' or 'other'.", "net_assets_style must be 'fasb' or 'other'.")
    return {"A": _balance_column(beginning, net_assets_style=net_assets_style, col="A"),
            "B": _balance_column(end, net_assets_style=net_assets_style, col="B")}


def part11(*, p8, p9, p10, entries=None):
    e = dict(entries or {})
    _known(e, PART11_ENTRIES, "Part XI")
    out = {"1": p8["12"]["A"], "2": p9["25"]["A"]}
    out["3"] = out["1"] - out["2"]
    out["4"] = p10["A"]["32"]
    for k in PART11_ENTRIES:
        out[k] = _amt(f"Part XI line {k}", e.get(k, "0"))
    out["10"] = out["3"] + out["4"] + sum((out[k] for k in PART11_ENTRIES), ZERO)
    if out["10"] != p10["B"]["32"]:
        raise refuse(FORM, '10', f"Part XI line 10 {out['10']} must equal Part X line 32, column (B), "
                         f"{p10['B']['32']}; enter the other changes on lines 5-9.", f"Part XI line 10 {out['10']} must equal Part X line 32, column (B), "
                         f"{p10['B']['32']}; enter the other changes on lines 5-9.")
    return out


def part1(*, p8, p9, p10, ubti_990t=ZERO, prior_year=None):
    """Part I lines 7a-22. prior_year: the prior-year column for lines 8-19, entered from the
    2024 return (not figured)."""
    a = lambda k: p8[k]["A"]  # noqa: E731
    out = {"7a": p8["12"]["C"], "7b": _amt("Part I line 7b (Form 990-T Part I line 11)",
                                           ubti_990t, signed=False)}
    out["8"] = p8["1h"]
    out["9"] = a("2g")
    out["10"] = a("3") + a("4") + a("7d")
    out["11"] = a("5") + a("6d") + a("8c") + a("9c") + a("10c") + a("11e")
    out["12"] = out["8"] + out["9"] + out["10"] + out["11"]
    if out["12"] != p8["12"]["A"]:
        raise AssertionError("Part I line 12 must equal Part VIII line 12, column (A)")
    x = lambda k: p9[k]["A"]  # noqa: E731
    out["13"] = x("1") + x("2") + x("3")
    out["14"] = x("4")
    out["15"] = sum((x(k) for k in ("5", "6", "7", "8", "9", "10")), ZERO)
    out["16a"] = x("11e")
    out["16b"] = p9["25"].get("D", ZERO)
    other = ("11a", "11b", "11c", "11d", "11f", "11g") + EXPENSE_LINES[17:]
    out["17"] = sum((x(k) for k in other), ZERO)
    out["18"] = out["13"] + out["14"] + out["15"] + out["16a"] + out["17"]
    if out["18"] != p9["25"]["A"]:
        raise AssertionError("Part I line 18 must equal Part IX line 25, column (A)")
    out["19"] = out["12"] - out["18"]
    for k, line in (("20", "16"), ("21", "26")):
        out[k] = {"beginning": p10["A"][line], "end": p10["B"][line]}
    out["22"] = {c: out["20"][c] - out["21"][c] for c in ("beginning", "end")}
    if prior_year is not None:
        py = dict(prior_year)
        _known(py, ("8", "9", "10", "11", "13", "14", "15", "16a", "17"), "Part I prior year")
        pv = {k: _amt(f"Part I line {k} prior year", py.get(k, "0")) for k in
              ("8", "9", "10", "11", "13", "14", "15", "16a", "17")}
        pv["12"] = pv["8"] + pv["9"] + pv["10"] + pv["11"]
        pv["18"] = pv["13"] + pv["14"] + pv["15"] + pv["16a"] + pv["17"]
        pv["19"] = pv["12"] - pv["18"]
        out["prior_year"] = pv
    return out


def form990(*, revenue, expenses, beginning, end, net_assets_style, all_columns,
            part11_entries=None, ubti_990t=ZERO, prior_year=None):
    """Parts VIII, IX, X, XI and I together. all_columns: True for section 501(c)(3) and
    501(c)(4) organizations (Part IX columns (B)-(D))."""
    p8 = part8(revenue)
    p9 = part9(expenses, all_columns=all_columns)
    p10 = part10(beginning=beginning, end=end, net_assets_style=net_assets_style)
    p11 = part11(p8=p8, p9=p9, p10=p10, entries=part11_entries)
    p1 = part1(p8=p8, p9=p9, p10=p10, ubti_990t=ubti_990t, prior_year=prior_year)
    return {"part1": p1, "part8": p8, "part9": p9, "part10": p10, "part11": p11}
