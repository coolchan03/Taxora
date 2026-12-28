"""Schedule K-3 (Form 1065) 2025 Part VI Information on Partner's Section 951(a)(1) and Section 951A
Inclusions: line 1 partner's total (sum for all CFCs) of columns (d) through (n).

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf Part VI. Up to 11
CFC rows (A-K), each with name, EIN or reference ID, ending of CFC tax year, and the amount columns:
(d) partner's share of CFC items through its ownership in the partnership, (e) subpart F income,
(f) section 951(a)(1)(B) inclusion, (g) tested income, (h) tested loss, (i) share of tested income,
(j) share of tested loss, (k) share of QBAI, (l) share of the tested loss QBAI amount, (m) share of
tested interest income, (n) share of tested interest expense. Loss columns are entered as positive
magnitudes (the form prints them in parentheses). The separate category code (line a) is kept as given.

Refused (ValueError): a missing cell, a negative cell, more than 11 CFCs, a CFC without a name or a
four-digit-year-month tax year end (YYYY-MM-DD), a duplicate CFC name and reference ID pair, an unreviewed
input set.
Not built: any computation of the amounts themselves (sections 951, 951A, 960 detail from the CFC).
"""
import re
from datetime import date
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
COLUMNS = ("d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n")


def _amt(label, value):
    if value is None:
        raise refuse('K3 Part6', 'n/a', f"Missing K-3 Part VI entry: {label}; enter 0.00 if none.", f"Missing K-3 Part VI entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('K3 Part6', 'n/a', f"K-3 Part VI {label} can't be negative; losses are entered as magnitudes.", f"K-3 Part VI {label} can't be negative; losses are entered as magnitudes.")
    return amount


def part6(*, separate_category, cfcs, reviewed):
    if reviewed is not True:
        raise refuse('K3 Part6', 'n/a', "K-3 Part VI requires an explicitly reviewed input set.", "K-3 Part VI requires an explicitly reviewed input set.")
    if not separate_category:
        raise refuse('K3 Part6', 'n/a', "K-3 Part VI line a: enter the separate category code.", "K-3 Part VI line a: enter the separate category code.")
    if len(cfcs) > 11:
        raise refuse('K3 Part6', 'n/a', "K-3 Part VI has rows A through K (at most 11 CFCs); attach a statement.", "K-3 Part VI has rows A through K (at most 11 CFCs); attach a statement.")
    seen = set()
    totals = {c: ZERO for c in COLUMNS}
    rows = []
    for row in cfcs:
        name = row.get("name")
        if not name:
            raise refuse('K3 Part6', 'n/a', "K-3 Part VI each CFC needs a name.", "K-3 Part VI each CFC needs a name.")
        key = (name, row.get("ein"))
        if key in seen:
            raise refuse('K3 Part6', 'n/a', f"K-3 Part VI CFC {name} is listed twice.", f"K-3 Part VI CFC {name} is listed twice.")
        seen.add(key)
        if not isinstance(row.get("tax_year_end"), date):
            raise refuse('K3 Part6', 'n/a', f"K-3 Part VI CFC {name}: tax_year_end must be a date.", f"K-3 Part VI CFC {name}: tax_year_end must be a date.")
        cells = row.get("columns") or {}
        if set(cells) != set(COLUMNS):
            raise refuse('K3 Part6', 'n/a', f"K-3 Part VI CFC {name}: enter columns (d) through (n).", f"K-3 Part VI CFC {name}: enter columns (d) through (n).")
        vals = {c: _amt(f"CFC {name} ({c})", cells[c]) for c in COLUMNS}
        for c in COLUMNS:
            totals[c] += vals[c]
        rows.append({"name": name, **vals})
    return {"separate_category": separate_category, "cfcs": rows, "line1_total": totals}
