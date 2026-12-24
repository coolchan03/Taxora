"""Schedule K-2 (Form 1065) Part VII Section 2, Additional Information on PFIC or QEF: the amounts, with
each partner's Schedule K-3 Part VII share.

Sources (2025): Schedule K-2 (Form 1065) 2025 Part VII (f1065sk2--2025.pdf, pages 12-14) and the
Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf, pages 28-30:
columns (c) and (d) the partnership's share of the QEF's ordinary earnings and net capital gain;
(e) and (f) the FMV of the PFIC shares at the beginning and end of the year; (h) cash and FMV of
property distributed; (j) creditable foreign taxes attributable to a distribution; (k) total
distributions in the preceding 3 years; (m) amount realized on a disposition; (n) the tax basis of
the shares disposed of, where for Schedule K-3 "The partner's share of the basis in the PFIC shares
should include any applicable adjustments specific to the partner, such as section 743(b)
adjustments"; (o) gain (loss) "equals column (m) minus column (n)". A second distribution or
disposition goes on a statement in the Table 7 format, so each one is its own row here. Dates and
the Section 1 general information are carried as given; Schedule K-3 Part VII reports "the partner's
share" of each amount.
"""
from decimal import Decimal

from .individual_payroll import guided
from .k2_part2 import _amount, _fractions, split

ZERO = Decimal("0.00")
AMOUNTS = ("c", "d", "e", "f", "h", "j", "k", "m", "n")
ROW = {"pfic", "ein", "c", "d", "e", "f", "h", "j", "k", "m", "n"}


def _fail(where, message, fix):
    raise guided("Schedule K-2 (Form 1065) Part VII", where, message, fix)


def build(rows):
    if type(rows) is not list or not rows:
        _fail("Section 2", "Part VII Section 2 needs at least one PFIC row.", "Give a row for each PFIC.")
    out = []
    for r in rows:
        if type(r) is not dict or set(r) != ROW:
            _fail("Section 2", "Each row needs " + ", ".join(sorted(ROW)) + ".", "Give each row those keys.")
        if type(r["pfic"]) is not str or not r["pfic"].strip() or type(r["ein"]) is not str or not r["ein"].strip():
            _fail("Section 2", "Each row needs the PFIC's name and EIN or reference ID number.", "Name the PFIC.")
        cells = {c: _amount(r[c], f"column ({c})") for c in AMOUNTS}
        for c in ("e", "f", "h", "j", "k", "m", "n"):
            if cells[c] < 0:
                _fail(f"column ({c})", f"Column ({c}) can't be negative.", "Enter zero or more.")
        if cells["m"] == 0 and cells["n"] != 0:
            _fail("column (n)", "Column (n) basis goes only with a disposition in column (m).", "Enter column (m).")
        out.append(dict(cells, pfic=r["pfic"], ein=r["ein"], o=cells["m"] - cells["n"]))
    return {"rows": out, "source": "2025 Schedule K-2 (Form 1065) Part VII; i1065s23 (2025) pages 28-30"}


def schedules_k3(rows, shares, basis_adjustments=None):
    """basis_adjustments: {partner: {row index: signed amount}} for partner-specific adjustments to column (n),
    such as section 743(b) adjustments; column (o) is then the partner's (m) less its adjusted (n)."""
    base = _fractions(shares)
    k2 = build(rows)
    adj = basis_adjustments or {}
    if type(adj) is not dict or set(adj) - set(base):
        _fail("column (n)", "basis_adjustments must name partners in shares.", "Key the adjustments by partner.")
    k3 = {p: [] for p in base}
    for i, row in enumerate(k2["rows"]):
        parts = {c: split(row[c], base) for c in AMOUNTS}
        for p in base:
            cells = {c: parts[c][p] for c in AMOUNTS}
            given = adj.get(p) or {}
            extra = given.get(i, given.get(str(i)))   # JSON keys arrive as strings
            if extra is not None:
                if row["m"] == 0:
                    _fail("column (n)", "A basis adjustment goes only with a disposition.", "Remove the adjustment.")
                cells["n"] += _amount(extra, "basis adjustment")
            k3[p].append(dict(cells, pfic=row["pfic"], ein=row["ein"], o=cells["m"] - cells["n"]))
    return {"k2": k2, "k3": k3}
