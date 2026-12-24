"""Schedule K-2 (Form 1065) Part X, Foreign Partners' Character and Source of Income and Deductions,
with each foreign or pass-through partner's Schedule K-3 Part X.

Sources (2025):
- Schedule K-2 (Form 1065) 2025, Part X (f1065sk2--2025.pdf, pages 16-17): Section 1 gross income
  lines 1-20 (17 and 18 reserved; 15-16 other gain and 19-20 other income), line 21 = lines 1-20;
  Section 2 deductions lines 1-23 (15 other losses in rows (1) and (2); 17-18 "Other:"; 19-23
  reserved), line 24 = lines 1-23, line 25 = 21 - 24. Columns (a) total, (b) partner determination,
  (c) U.S. source ECI, (d) foreign source ECI, (e) U.S. source non-ECI (FDAP), (f) U.S. source
  non-ECI (other), (g) foreign source non-ECI.
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf
  (sha256 7136d3cc...a59af), pages 38-41: Part X goes to partners who are foreign persons and to
  pass-through partners, not to U.S. persons who aren't pass-through partners, while Schedule K-2
  carries all of the partnership's information; column (a) is "the total amount", and Example 18
  says an amount in column (f) "is also included in column (a) for the total", so column (a) is
  checked against columns (b)-(g) and a difference is flagged; Example 18's OID reconciliation is a
  negative amount in column (f), the only negative entry taken; lines 15-16 and 19-20 need a
  statement naming the other gain or income; U.S. source rental real estate income that isn't ECI
  goes in column (e) of Schedule K-2, but in column (c) of Schedule K-3 for a partner who elected to
  treat it as ECI (taken here for Section 1 line 2 and its Section 2 line 3 expenses).
Each partner's share of each cell is exact to the cent (largest remainders); the K-3s given to
recipients plus the shares of partners who get no Part X add up to Schedule K-2.
"""
from decimal import Decimal

from .individual_payroll import guided
from .k2_part2 import _amount, _fractions, split

ZERO = Decimal("0.00")
COLUMNS = ("b", "c", "d", "e", "f", "g")
SECTION_LINES = {"1": [str(i) for i in range(1, 21) if i not in (17, 18)],
                 "2": [str(i) for i in range(1, 19) if i != 15] + ["15(1)", "15(2)"]}
OTHER = {("1", "15"), ("1", "16"), ("1", "19"), ("1", "20"), ("2", "15(1)"), ("2", "15(2)"),
         ("2", "17"), ("2", "18")}
ITEM = {"section", "line", "a", "b", "c", "d", "e", "f", "g", "description"}


def _fail(where, message, fix):
    raise guided("Schedule K-2 (Form 1065) Part X", where, message, fix)


def build(items):
    """items: [{"section": "1"|"2", "line": "6", "a": total, "b".."g": amounts, "description": text or None}]."""
    if type(items) is not list:
        _fail("items", "Part X items must be a list.", "Give the items as a list.")
    rows, review = {}, []
    for it in items:
        if type(it) is not dict or set(it) != ITEM:
            _fail("items", "Each Part X item needs " + ", ".join(sorted(ITEM)) + ".", "Give each item exactly those keys.")
        sec, line = it["section"], it["line"]
        if sec not in SECTION_LINES or line not in SECTION_LINES[sec]:
            _fail(f"Section {sec} line {line}", f"Part X Section {sec} has no entry line {line} (reserved and total "
                  "lines are refused).", "Use an entry line of the section.")
        if (sec, line) in rows:
            _fail(f"Section {sec} line {line}", "A Part X line is given twice.", "Give each line once.")
        cells = {c: _amount(it[c], f"Part X Section {sec} line {line} column ({c})") for c in ("a",) + COLUMNS}
        for c, v in cells.items():
            if v < 0 and not (sec == "1" and c == "f"):
                _fail(f"Section {sec} line {line}", f"Column ({c}) can't be negative here; only a column (f) "
                      "reconciliation in Section 1 (Example 18) is entered as a negative amount.",
                      "Enter the amount as zero or more.")
        desc = it["description"]
        if (sec, line) in OTHER:
            if type(desc) is not str or not desc.strip():
                _fail(f"Section {sec} line {line}", "This 'other' line needs a description for its statement.",
                      "Describe the other gain, income or deduction.")
        elif desc is not None:
            _fail(f"Section {sec} line {line}", "Only the 'other' lines take a description.", "Set description to null.")
        if cells["a"] != sum((cells[c] for c in COLUMNS), ZERO):
            review.append(f"Section {sec} line {line}: column (a) {cells['a']:.2f} isn't the sum of columns (b)-(g) "
                          f"({sum((cells[c] for c in COLUMNS), ZERO):.2f}); the instructions' Example 18 treats column "
                          "(a) as the total.")
        if sec == "1" and cells["f"] < 0:
            review.append(f"Section 1 line {line}: the negative column (f) amount needs the reconciliation statement "
                          "(Example 18).")
        rows[(sec, line)] = dict(cells, description=desc)
    return _totals(rows, review)


def _totals(rows, review):
    cols = ("a",) + COLUMNS

    def total(sec):
        return {c: sum((r[c] for (s, _), r in rows.items() if s == sec), ZERO) for c in cols}

    l21, l24 = total("1"), total("2")
    out = {"section1": {k[1]: v for k, v in rows.items() if k[0] == "1"},
           "section2": {k[1]: v for k, v in rows.items() if k[0] == "2"},
           "21": l21, "24": l24, "25": {c: l21[c] - l24[c] for c in cols}, "review": review,
           "source": "2025 Schedule K-2 (Form 1065) Part X; i1065s23 (2025) pages 38-41"}
    return out


def schedules_k3(items, shares, recipients):
    """recipients: {partner_id: {"rental_ecie_election": bool}} for the foreign and pass-through partners
    who get Part X. Every partner's share is figured so the shares add up to Schedule K-2."""
    base = _fractions(shares)
    if type(recipients) is not dict or set(recipients) - set(base):
        _fail("recipients", "recipients must name partners in shares.", "List only partners that have a share.")
    for pid, r in recipients.items():
        if type(r) is not dict or set(r) != {"rental_ecie_election"} or type(r["rental_ecie_election"]) is not bool:
            _fail("recipients", f"Partner {pid} needs rental_ecie_election true or false.",
                  "Say whether the partner elected to treat its rental real estate income as ECI.")
    k2 = build(items)
    per = {p: [] for p in base}
    for it in items:
        parts = {c: split(Decimal(it[c]), base) for c in COLUMNS}
        ties = Decimal(it["a"]) == sum((Decimal(it[c]) for c in COLUMNS), ZERO)
        parts["a"] = ({p: sum((parts[c][p] for c in COLUMNS), ZERO) for p in base} if ties
                      else split(Decimal(it["a"]), base))
        for p in base:
            per[p].append(dict(it, **{c: f"{parts[c][p]:.2f}" for c in ("a",) + COLUMNS}))
    k3 = {}
    for pid, flags in sorted(recipients.items()):
        rows = per[pid]
        if flags["rental_ecie_election"]:
            moved = []
            for r in rows:
                if (r["section"], r["line"]) in (("1", "2"), ("2", "3")):
                    r = dict(r, c=f"{Decimal(r['c']) + Decimal(r['e']):.2f}", e="0.00")
                moved.append(r)
            rows = moved
        k3[pid] = build(rows)
    for c in ("a",) + COLUMNS:
        if sum((build(per[p])["25"][c] for p in base), ZERO) != k2["25"][c]:
            _fail("line 25", "The partners' shares don't add up to Schedule K-2 line 25.", "Check the shares.")
    return {"k2": k2, "k3": k3,
            "no_part_x": sorted(set(base) - set(recipients)),
            "review": ["Part X goes only to foreign and pass-through partners (i1065s23 2025, Part X)."]}
