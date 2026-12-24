"""Schedule K-2 (Form 1065) Part IX, Partners' Information for BEAT (section 59A), with each partner's
Schedule K-3 Part IX.

Sources (2025): Schedule K-2 (Form 1065) 2025 Part IX (f1065sk2--2025.pdf): Section 1 lines 1-4
gross receipts with columns (a) total, (b) total ECI gross receipts, (c) total non-ECI gross
receipts, and line 5; Section 2 lines 7-18 with columns (a) total, (b) total base erosion payments,
(c) total base erosion tax benefits; line 19 = lines 7-16 less lines 17 and 18; lines 6, 20-22
reserved. Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf,
pages 35-37:
  - column (c) of lines 1-4 is "the difference between column (a) and column (b)";
  - a partner's share of gross receipts is "in proportion to the partner's distributive share ... of
    items of gross income", so Section 1 is split by the partners' gross income shares;
  - columns (b) and (c) of Section 2 depend on each partner's own foreign related parties: "For
    Schedule K-2, Part IX, report the total allocated to all partners, and for Schedule K-3, Part
    IX, report the amount allocated to each individual partner", so each partner's (b) and (c) are
    entered and Schedule K-2 is their total; column (a) is the partnership's amount, split by share;
  - amounts of small partners (Regulations 1.59A-7(d)(2)) are left out of lines 7-16 columns (b) and
    (c); no Schedule K-3 Part IX for an individual or an S corporation partner; RICs and REITs get
    Section 1 only;
  - Worksheet B for line 18 column (c): column D = treaty rate / 30% rounded to 4 places, column E =
    benefit x D, line 18 = the total of column E.
Not built: Worksheet A (interest for foreign partners) and the line 16 statement.
"""
from decimal import ROUND_HALF_UP, Decimal

from .individual_payroll import guided
from .k2_part2 import _amount, _fractions, split

ZERO = Decimal("0.00")
S2_LINES = ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")
KINDS = {"corporation", "foreign_corporation", "ric_reit", "individual", "s_corporation", "small_partner",
         "partnership", "trust_or_estate"}
NO_K3 = {"individual", "s_corporation", "small_partner"}


def _fail(where, message, fix):
    raise guided("Schedule K-2 (Form 1065) Part IX", where, message, fix)


def _nonneg(v, what):
    d = _amount(v, what)
    if d < 0:
        _fail(what, f"{what} can't be negative.", "Enter zero or more.")
    return d


def worksheet_b(rows):
    """rows: [{"benefit": amount, "treaty_rate": percent string}] -> line 18 column (c)."""
    if type(rows) is not list:
        _fail("line 18", "Worksheet B rows must be a list.", "Give the rows as a list.")
    out, total = [], ZERO
    for r in rows:
        if type(r) is not dict or set(r) != {"benefit", "treaty_rate"}:
            _fail("line 18", "Each Worksheet B row needs benefit and treaty_rate.", "Give each row those keys.")
        b = _nonneg(r["benefit"], "Worksheet B benefit")
        rate = r["treaty_rate"]
        if type(rate) is not str or not rate.replace(".", "", 1).isdigit() or not Decimal(rate) < 30:
            _fail("line 18", "The treaty rate is a percent below 30, such as 5 or 15.", "Enter the reduced rate as a string.")
        d = (Decimal(rate) / 100 / Decimal("0.30")).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        e = (b * d).quantize(Decimal("0.01"), ROUND_HALF_UP)
        out.append({"B": b, "C": Decimal(rate), "D": d, "E": e})
        total += e
    return {"rows": out, "line18": total}


WS_A_ROWS = ("1", "2", "3")


def worksheet_a(rows):
    """Worksheet A, Interest Paid or Accrued by the Partnership, for a foreign partner's share: rows (1)
    liabilities under Regulations 1.882-5(a)(1)(ii)(A) or (B), (2) U.S.-booked liabilities under
    1.882-5(d)(2)(vii), (3) all other liabilities; columns (a) total interest, (b) to foreign related
    parties of the foreign partner, (c) the part of (b) allowed as a deduction this year. The totals go
    on the partner's Schedule K-3 line 11 columns (a), (b) and (c) (2025 i1065s23, line 11)."""
    if type(rows) is not dict or set(rows) != set(WS_A_ROWS):
        _fail("Worksheet A", "Worksheet A needs rows 1, 2 and 3.", "Give each row; zeros for a blank row.")
    out = {}
    for r in WS_A_ROWS:
        cols = rows[r]
        if type(cols) is not dict or set(cols) != {"a", "b", "c"}:
            _fail("Worksheet A", f"Worksheet A row {r} needs columns a, b and c.", "Give all three columns.")
        a, b, c = (_nonneg(cols[k], f"Worksheet A row {r} ({k})") for k in "abc")
        if b > a or c > b:
            _fail("Worksheet A", f"Worksheet A row {r}: column (b) is part of (a) and (c) is part of (b).",
                  "Check the three columns.")
        out[r] = {"a": a, "b": b, "c": c}
    out["total"] = {k: sum((out[r][k] for r in WS_A_ROWS), ZERO) for k in "abc"}
    return out


def build(q, shares):
    """q = {"section1": {"1".."4": {"a", "b"}, "5": amount}, "section2_a": {line: amount},
            "partners": {pid: {"kind", "section2": {line: {"b", "c"}}, "line17": amount, "worksheet_b": rows}}}"""
    base = _fractions(shares)
    if type(q) is not dict or set(q) != {"section1", "section2_a", "partners"}:
        _fail("inputs", "Part IX needs section1, section2_a and partners.", "Give exactly those keys.")
    s1 = q["section1"]
    if type(s1) is not dict or set(s1) != {"1", "2", "3", "4", "5"}:
        _fail("Section 1", "Section 1 needs lines 1-5.", "Give lines 1 through 5.")
    k2_s1 = {}
    for line in ("1", "2", "3", "4"):
        row = s1[line]
        if type(row) is not dict or set(row) != {"a", "b"}:
            _fail(f"line {line}", f"Line {line} needs columns a and b.", "Give columns a and b.")
        a, b = _nonneg(row["a"], f"line {line} (a)"), _nonneg(row["b"], f"line {line} (b)")
        if b > a:
            _fail(f"line {line}", f"Line {line}: ECI gross receipts can't be more than the total.", "Check columns (a) and (b).")
        k2_s1[line] = {"a": a, "b": b, "c": a - b}
    k2_s1["5"] = {"a": _nonneg(s1["5"], "line 5 (a)")}
    s2a = q["section2_a"]
    if type(s2a) is not dict or set(s2a) - set(S2_LINES):
        _fail("Section 2", "section2_a takes lines " + ", ".join(S2_LINES) + ".", "Remove other lines.")
    col_a = {line: _nonneg(s2a.get(line, "0.00"), f"line {line} (a)") for line in S2_LINES}
    partners = q["partners"]
    if type(partners) is not dict or set(partners) != set(base):
        _fail("partners", "partners must list every partner in shares.", "Give each partner's kind and amounts.")
    k3, k2_b = {}, {line: ZERO for line in S2_LINES}
    k2_c = {line: ZERO for line in S2_LINES}
    k2_17 = k2_18 = ZERO
    split_a = {line: split(col_a[line], base) for line in S2_LINES}
    split_s1 = {line: {c: split(k2_s1[line][c], base) for c in k2_s1[line]} for line in k2_s1}
    for pid in sorted(partners):
        p = partners[pid]
        ws_a = None
        if type(p) is dict and "worksheet_a" in p:
            p = dict(p)
            ws_a = worksheet_a(p.pop("worksheet_a"))
            if "11" in (p.get("section2") or {}):
                _fail(f"partner {pid} line 11", "With Worksheet A, line 11 comes from its totals.",
                      "Leave line 11 out of the partner's section2.")
        if ws_a is not None and p.get("kind") != "foreign_corporation":
            _fail(f"partner {pid}", "Worksheet A is completed for a foreign partner's share.",
                  "Give worksheet_a only for a foreign corporation partner.")
        if type(p) is not dict or set(p) != {"kind", "section2", "line17", "worksheet_b"} or p["kind"] not in KINDS:
            _fail(f"partner {pid}", "Each partner needs kind (" + ", ".join(sorted(KINDS)) + "), section2, line17 and "
                  "worksheet_b.", "Give each partner those keys.")
        s2 = p["section2"]
        if type(s2) is not dict or set(s2) - set(S2_LINES):
            _fail(f"partner {pid}", "section2 takes lines " + ", ".join(S2_LINES) + ".", "Remove other lines.")
        bc = {}
        for line in S2_LINES:
            row = s2.get(line, {"b": "0.00", "c": "0.00"})
            if type(row) is not dict or set(row) != {"b", "c"}:
                _fail(f"partner {pid} line {line}", "Each Section 2 line needs columns b and c.", "Give b and c.")
            bc[line] = {c: _nonneg(row[c], f"partner {pid} line {line} ({c})") for c in ("b", "c")}
        l17 = _nonneg(p["line17"], f"partner {pid} line 17")
        wb = worksheet_b(p["worksheet_b"])
        small = p["kind"] == "small_partner"
        if small and (any(v != ZERO for row in bc.values() for v in row.values()) or l17 or wb["line18"]):
            _fail(f"partner {pid}", "A small partner's amounts are left out of lines 7-16 columns (b) and (c).",
                  "Enter zero for the small partner's Section 2 columns (b) and (c).")
        for line in S2_LINES:
            k2_b[line] += bc[line]["b"]
            k2_c[line] += bc[line]["c"]
        k2_17 += l17
        k2_18 += wb["line18"]
        if p["kind"] in NO_K3:
            continue
        sec1 = {line: {c: split_s1[line][c][pid] for c in k2_s1[line]} for line in k2_s1}
        if p["kind"] == "ric_reit":
            k3[pid] = {"section1": sec1}
            continue
        rows = {line: {"a": split_a[line][pid], **bc[line]} for line in S2_LINES}
        if ws_a is not None:
            rows["11"] = dict(ws_a["total"])
            k2_b["11"] += ws_a["total"]["b"]
            k2_c["11"] += ws_a["total"]["c"]
        l19 = sum((rows[line]["c"] for line in S2_LINES), ZERO) - (l17 + wb["line18"])
        k3[pid] = {"section1": sec1, "section2": rows, "17": l17, "18": wb["line18"], "worksheet_b": wb["rows"],
                   "19": l19, "worksheet_a": ws_a}
    k2_rows = {line: {"a": col_a[line], "b": k2_b[line], "c": k2_c[line]} for line in S2_LINES}
    k2 = {"section1": k2_s1, "section2": k2_rows, "17": k2_17, "18": k2_18,
          "19": sum(k2_c.values(), ZERO) - (k2_17 + k2_18)}
    review = ["The line 16 statement isn't built."]
    if any(k2_c[line] for line in ("10b", "14b")):
        review.append("Lines 10b and 14b are excepted payments; check that their column (c) belongs in line 19.")
    return {"k2": k2, "k3": k3, "no_part_ix": sorted(set(base) - set(k3)), "review": review,
            "source": "2025 Schedule K-2 (Form 1065) Part IX; i1065s23 (2025) pages 35-37"}
