"""Form 8949 (2025) print sheets: split transaction rows into official pages of 11 rows, with page totals and check boxes.

sheets(rows, name, ssn) takes the same rows as taxora.form8949.box_totals (box, description, proceeds, cost, adjustment, code, reviewed)
plus optional text "acquired" and "sold" dates, and returns a list of {(page, line): text} dictionaries for taxora.print_set.build_print_set
(one dictionary per physical Form 8949, which has page 1 for short-term and page 2 for long-term transactions).
Rules (2025 Form 8949 page 1-2 headers): one check box per page, so rows are grouped by box (A, B, C, G, H, I short-term; D, E, F, J, K, L
long-term) and each group is cut into pages of 11 rows. Line 2 totals are the sums of columns (d), (e), (g) and (h) of that page only;
column (h) = (d) - (e) + (g). A short-term page and a long-term page are printed together on one form so the fewest pages are used;
a leftover page prints with the other side blank. The Schedule D lines still come from form8949.schedule_d_totals over all rows.
Refused (WorkpaperError): an unknown box, a row that is not reviewed, an adjustment without a code, non-decimal amounts, text over 120 characters
or with a line break. Not built: the exceptions to reporting (aggregate reporting on Schedule D line 1a/8a), wash-sale code lookup.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd, guided

from taxora.form8949 import LONG, SHORT

PAGE_ROWS = 11
_SHORT_ORDER = ("A", "B", "C", "G", "H", "I")
_LONG_ORDER = ("D", "E", "F", "J", "K", "L")


def _text(value, what):
    if not isinstance(value, str) or len(value) > 120 or any(ord(c) < 32 for c in value):
        raise guided("Form 8949", what,
            f"{what} must be one line of at most 120 characters.",
            "Enter " + what + " as one line of at most 120 characters.")
    return value


def _page(rows, box, page):
    values = {(page, f"box.{box}"): "X"}
    d = e = g = h = 0
    for n, row in enumerate(rows, 1):
        proceeds, cost = cents(row["proceeds"]), cents(row["cost"])
        adj = cents(row["adjustment"], True)
        gain = proceeds - cost + adj
        d, e, g, h = d + proceeds, e + cost, g + adj, h + gain
        values[(page, f"r{n}.a")] = _text(row.get("description", ""), "Description")
        values[(page, f"r{n}.b")] = _text(row.get("acquired", ""), "Date acquired")
        values[(page, f"r{n}.c")] = _text(row.get("sold", ""), "Date sold")
        values[(page, f"r{n}.d")] = usd(proceeds)
        values[(page, f"r{n}.e")] = usd(cost)
        if adj or str(row.get("code") or "").strip():  # some codes go with no adjustment
            values[(page, f"r{n}.f")] = _text(row.get("code", ""), "Adjustment code")
        if adj:
            values[(page, f"r{n}.g")] = usd(adj)
        values[(page, f"r{n}.h")] = usd(gain)
    values.update({(page, "2.d"): usd(d), (page, "2.e"): usd(e), (page, "2.g"): usd(g), (page, "2.h"): usd(h)})
    return values


def sheets(rows, name, ssn):
    rows = list(rows)
    if not rows:
        raise guided("Form 8949", "Part I and Part II rows",
            "Form 8949 has no transactions to print.",
            "Add at least one transaction.")
    _text(name, "Name")
    _text(ssn, "Taxpayer identification number")
    for row in rows:
        if row.get("box") not in SHORT and row.get("box") not in LONG:
            raise guided("Form 8949", "Box",
                "Unknown Form 8949 box.",
                "Choose a Form 8949 box A to L that the package supports.")
        if row.get("reviewed") is not True:
            raise guided("Form 8949", "Transaction rows",
                "Every Form 8949 row must be reviewed before it is printed.",
                "Review every row and mark it reviewed.")
        if cents(row["adjustment"], True) != 0 and not str(row.get("code", "")).strip():
            raise guided("Form 8949", "Columns (f) and (g)",
                "Adjustment in column (g) requires a reviewed code in column (f).",
                "Enter the reviewed adjustment code in column (f).")

    def pages(order, page):
        out = []
        for box in order:
            group = [r for r in rows if r["box"] == box]
            for i in range(0, len(group), PAGE_ROWS):
                out.append(_page(group[i:i + PAGE_ROWS], box, page))
        return out

    short, long = pages(_SHORT_ORDER, 1), pages(_LONG_ORDER, 2)
    sheets_out = []
    for i in range(max(len(short), len(long))):
        sheet = {}
        for part in (short[i:i + 1], long[i:i + 1]):
            for p in part:
                sheet.update(p)
        sheet[(1, "name")] = name
        sheet[(1, "ssn")] = ssn
        if any(page == 2 for page, _ in sheet):
            sheet[(2, "name")] = name
            sheet[(2, "ssn")] = ssn
        sheets_out.append(sheet)
    return sheets_out
