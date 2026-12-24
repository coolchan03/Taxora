"""Form 8916-A (Rev. November 2019), Supplemental Attachment to Schedule M-3, for 2025 Forms 1065 and 1120-S.

Sources: Form 8916-A (Rev. November 2019), https://www.irs.gov/pub/irs-prior/f8916a--2019.pdf (the revision the
IRS's 2025 MeF test returns use; a Rev. December 2026 is posted for later years), and the Schedule M-3
instructions for Form 1065 (i1065sm3) and Form 1120-S (i1120ss3, Rev. December 2019), read 2026-12-24:
  - Part I (cost of goods sold) lines 1, 2a-2n (2i reserved), 3-7; line 8 adds lines 1 through 7 in each
    column and goes to Schedule M-3 Part II line 15, whose columns (a) and (d) "are negative amounts";
  - Part II (interest income) lines 1, 2, 3, 4a, 4b, 5; line 6 adds them and goes to Part II line 11;
  - Part III (interest expense) lines 1, 2, 3a, 3b, 4; line 5 adds them and goes to Part III line 27 on the
    Form 1065 Schedule M-3 and to Part III line 26 ("Interest expense") on the Form 1120-S one (the 1120-S
    instructions' heading is Line 26 though their sentence says "line 27", which is the 1065 numbering);
  - each row: column (a) plus (b) plus (c) equals column (d);
  - a filer with total assets under $50 million, or one filing Schedule M-3 voluntarily, may leave the form
    out (the instructions say it "isn't required to file Form 8916-A but may voluntarily do so").
Calculations only; not a printable form.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 8916-A"
SOURCES = {"f8916a--2019.pdf": "b06c2257d62998ef5f9ddd7af1aae821d57e1f112d86eaeb226865e9032b69bf"}
ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c", "d")
PART1 = ("1",) + tuple("2" + c for c in "abcdefghijklmn") + ("3", "4", "5", "6", "7")
PART2 = ("1", "2", "3", "4a", "4b", "5")
PART3 = ("1", "2", "3a", "3b", "4")
M3_LINES = {"1065": {"cogs": ("part2", "15"), "interest_income": ("part2", "11"), "interest_expense": ("part3", "27")},
            "1120-S": {"cogs": ("part2", "15"), "interest_income": ("part2", "11"),
                       "interest_expense": ("part3", "26")}}


def _fail(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amt(where, value):
    if isinstance(value, bool) or value is None:
        _fail(where, f"{where} needs an amount.", "Enter the amount, 0.00 for blank.")
    try:
        return money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(where, f"{where} must be an amount in dollars and cents.", "Enter it as an amount.")


def _part(name, rows, keys):
    if type(rows) is not dict or set(rows) != set(keys):
        _fail(name, f"{name} needs lines " + ", ".join(keys) + ".", "Give every line with columns a-d (0.00 for blank).")
    out = {}
    for key in keys:
        cols = rows[key]
        if type(cols) is not dict or set(cols) != set(COLUMNS):
            _fail(f"{name} line {key}", f"{name} line {key} needs columns a, b, c and d.", "Give all four columns.")
        cols = {c: _amt(f"{name} line {key}({c})", cols[c]) for c in COLUMNS}
        if cols["a"] + cols["b"] + cols["c"] != cols["d"]:
            _fail(f"{name} line {key}", f"{name} line {key}: (a) + (b) + (c) doesn't equal (d) {cols['d']}.",
                  "Split the difference into its temporary and permanent parts.")
        out[key] = cols
    return out


def _total(rows):
    return {c: sum((r[c] for r in rows.values()), ZERO) for c in COLUMNS}


def build(*, part1, part2, part3):
    """Parts I-III and their totals (Part I line 8, Part II line 6, Part III line 5)."""
    p1 = _part("Part I", part1, PART1)
    if p1["2i"] != {c: ZERO for c in COLUMNS}:
        _fail("Part I line 2i", "Part I line 2i is reserved.", "Enter zero on line 2i.")
    p2 = _part("Part II", part2, PART2)
    p3 = _part("Part III", part3, PART3)
    return {"part1": dict(p1, **{"8": _total(p1)}), "part2": dict(p2, **{"6": _total(p2)}),
            "part3": dict(p3, **{"5": _total(p3)}), "form": FORM}


def tie_to_schedule_m3(form8916a, *, return_form, m3_part2, m3_part3):
    """Check the three totals against the Schedule M-3 lines the instructions name (each column)."""
    if return_form not in M3_LINES:
        _fail("Schedule M-3", "Form 8916-A is tied here for Forms 1065 and 1120-S.", "Use 1065 or 1120-S.")
    totals = {"cogs": form8916a["part1"]["8"], "interest_income": form8916a["part2"]["6"],
              "interest_expense": form8916a["part3"]["5"]}
    parts = {"part2": m3_part2, "part3": m3_part3}
    for item, (part, line) in M3_LINES[return_form].items():
        row = (parts[part] or {}).get(line) if type(parts[part]) is dict else None
        if type(row) is not dict or set(row) != set(COLUMNS):
            _fail(f"Schedule M-3 {part[-1]}-{line}", f"Schedule M-3 Part {'II' if part == 'part2' else 'III'} line "
                  f"{line} is needed with columns a-d for the Form 8916-A tie.", "Give that Schedule M-3 line.")
        for c in COLUMNS:
            if money(str(row[c])) != totals[item][c]:
                _fail(f"Schedule M-3 {part[-1]}-{line}",
                      f"Schedule M-3 Part {'II' if part == 'part2' else 'III'} line {line} column ({c}) "
                      f"{money(str(row[c]))} doesn't equal the Form 8916-A total {totals[item][c]}.",
                      "Enter the Form 8916-A total on that Schedule M-3 line.")
    if totals["cogs"]["a"] > 0 or totals["cogs"]["d"] > 0:
        _fail("Part I line 8", "Cost of goods sold goes on Schedule M-3 line 15 as negative amounts in columns (a) "
              "and (d).", "Enter the cost of goods sold items as negative amounts.")
    return True


FIFTY_MILLION = Decimal("50000000.00")


def join(q, return_form, m3, total_assets, open_items):
    """Form 8916-A in a Form 1065 or 1120-S return: with Schedule M-3 Parts II and III it is required at $50
    million or more of total assets and optional below; `q["form_8916a"]` gives part1, part2 and part3."""
    full = m3 is not None and m3.get("part2") is not None
    if "form_8916a" not in q:
        if full and money(str(total_assets)) >= FIFTY_MILLION:
            open_items.append("Schedule M-3 Parts II and III need Form 8916-A (cost of goods sold, interest income "
                              "and interest expense detail) at $50 million or more of total assets: give form_8916a.")
        return None
    if not full:
        _fail("Parts I-III", "Form 8916-A goes with Schedule M-3 Parts II and III.",
              "Give schedule_m3 with Parts II and III, or remove form_8916a.")
    g = q["form_8916a"]
    if type(g) is not dict or set(g) != {"part1", "part2", "part3"}:
        _fail("Parts I-III", "form_8916a needs part1, part2 and part3.", "Give all three parts.")
    out = build(**g)
    tie_to_schedule_m3(out, return_form=return_form, m3_part2=m3["part2"], m3_part3=m3["part3"])
    return out

