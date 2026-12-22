"""Schedule P (Form 1040-NR) 2025 Foreign Partner's Interests in Certain Partnerships Transferred During
Tax Year: Part II lines 1-18 for each of up to four transferred interests, and the Part I totals.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1040nrp--2025.pdf and i1040nr--2025.pdf
(Schedule P instructions: lines 8 and 9 take "the smaller of" two amounts comparing them as positive numbers
and are -0- when the two amounts have opposite signs: "line 4 is zero or less and line 6 is greater than
zero", or "line 4 is greater than zero and line 6 is zero or less"; line 16 takes line 12 when line 9 came
from line 5 and line 15 when it came from line 7).
  3 = 1 - 2; 5 = 3 - 4; 8 = smaller (by absolute value) of lines 4 and 6, or 0 on opposite signs;
  9 = the same for lines 5 and 7; 12 = 10 + 11; 15 = 13 + 14; 16 = 12 or 15 as above; 17 = 9 - 16.
  Part I: the number of transfers and the total of line 1 across the interests.
Lines 10 to 17 apply only when the capital gain (loss) on line 5 is long term and Schedule K-3 Part XIII lines 4
or 5 were reported: they are skipped (and lines 16 and 17 left out) unless lines 10, 11, 13 and 14 are given.
Line 18 (a Schedule K-3 Part XIII line 7 amount, a deemed sale of only U.S. real property interests) needs lines
1-3 only and is entered. When the absolute values are equal, the line 5 (or 4) amount is taken.
Both amounts at or below zero: the one with the smaller magnitude is entered (a reading of "treat both
amounts as positive numbers" without a stated sign rule for two losses).

Part I (2025 form, columns (a)-(f), rows A-D): name of partnership (a), address (b), EIN (c), percentage
transferred (d)(1) or units transferred (d)(2) (enter -0- in the other column if the ownership is unchanged),
date acquired (e) and date transferred (f), mm/dd/yyyy. Each acquisition is its own row (instructions, Part I).
Part I row X pairs with Part II column X; a row can be Part I only (its Part II column is left blank).
Totals: number of transfers reported in Part I; Part II line 1 proceeds across the columns given.

Refused (ValueError): more than four interests; a missing entry; an unreviewed input set; lines 10-17 given
partly; line 18 given together with lines 4-9 entries; Part I name, address, EIN (must be NN-NNNNNNN; a
partnership with no EIN is refused because the instructions do not say how to report one), dates that are not
valid or where the transfer date is before the acquisition date, both (d)(1) and (d)(2) nonzero, no
(d)(1)/(d)(2) entry, a percentage outside 0-100, a Part I row missing its entry while a later row is given.
Not built: Form 8949, Form 4797 and Schedule D reporting of the results, treaty exceptions and the Form 8833
disclosure, and wiring of the Part II results into the Form 1040-NR lines.
"""
import datetime
import re
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
_EIN = re.compile(r"[0-9]{2}-[0-9]{7}\Z")
_DATE = re.compile(r"(0[1-9]|1[0-2])/(0[1-9]|[12][0-9]|3[01])/([0-9]{4})\Z")


def _date(label, value):
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise ValueError(f"Schedule P Part I {label} must be a date as mm/dd/yyyy.")
    m, d, y = (int(x) for x in value.split("/"))
    try:
        return datetime.date(y, m, d)
    except ValueError:
        raise ValueError(f"Schedule P Part I {label} is not a real calendar date: {value}.")


def part1_row(letter, row):
    """Validate one Part I row (columns a-f) and return its normalized entries."""
    if not isinstance(row, dict):
        raise ValueError(f"Schedule P Part I row {letter} must be a dict of columns (a)-(f).")
    name = row.get("a")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Schedule P Part I row {letter}: column (a) name of partnership is required.")
    address = row.get("b")
    if not isinstance(address, str) or not address.strip():
        raise ValueError(f"Schedule P Part I row {letter}: column (b) address is required.")
    ein = row.get("c")
    if not isinstance(ein, str) or not _EIN.fullmatch(ein):
        raise ValueError(f"Schedule P Part I row {letter}: column (c) EIN must be NN-NNNNNNN "
                         "(no EIN is refused: the instructions do not state how to report one).")
    pct, units = row.get("d1"), row.get("d2")
    if pct is None and units is None:
        raise ValueError(f"Schedule P Part I row {letter}: enter the percentage (d)(1) or the units (d)(2), "
                         "and -0- in the other column.")
    d1, d2 = ZERO, ZERO
    if pct is not None:
        pct_v = Decimal(pct) if isinstance(pct, str) else Decimal(str(pct))
        if not (Decimal("0") <= pct_v <= Decimal("100")):
            raise ValueError(f"Schedule P Part I row {letter}: column (d)(1) percentage must be 0 to 100.")
        d1 = pct_v
    if units is not None:
        d2 = money(units if isinstance(units, str) else str(units))
        if d2 < 0:
            raise ValueError(f"Schedule P Part I row {letter}: column (d)(2) units cannot be negative.")
    if d1 != 0 and d2 != 0:
        raise ValueError(f"Schedule P Part I row {letter}: both (d)(1) and (d)(2) are nonzero.")
    acquired = _date(f"row {letter} column (e) date acquired", row.get("e"))
    transferred = _date(f"row {letter} column (f) date transferred", row.get("f"))
    if transferred < acquired:
        raise ValueError(f"Schedule P Part I row {letter}: date transferred is before date acquired.")
    return {"a": name.strip(), "b": address.strip(), "c": ein, "d1": d1, "d2": d2,
            "e": row["e"], "f": row["f"]}


def part1(rows):
    """rows: list of up to four Part I dicts (None for an unused row). Rows must be used from A upward."""
    if not 1 <= len(rows) <= 4:
        raise ValueError("Schedule P Part I covers one to four transfers per schedule; attach more.")
    out, seen_gap = [], False
    for i, row in enumerate(rows):
        letter = "ABCD"[i]
        if row is None:
            seen_gap = True
            out.append(None)
            continue
        if seen_gap:
            raise ValueError(f"Schedule P Part I row {letter}: rows must be used from A without gaps.")
        out.append(part1_row(letter, row))
    return out


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Schedule P entry: {label}; enter 0 if none.")
    return money(value if isinstance(value, str) else str(value))


def _smaller(a, b):
    """Lines 8 and 9: smaller by absolute value; 0 on opposite signs. Returns (amount, source)."""
    if (a <= 0 < b) or (b <= 0 < a):
        return ZERO, None
    return (a, "first") if abs(a) <= abs(b) else (b, "second")


def part2(*, interests, reviewed):
    """interests: list of up to four dicts with keys 1, 2, 4, 6, 7 (and 10, 11, 13, 14 when the long-term
    look-through lines apply; and "18" for a K-3 Part XIII line 7 amount)."""
    if reviewed is not True:
        raise ValueError("Schedule P requires an explicitly reviewed input set.")
    if not 1 <= len(interests) <= 4:
        raise ValueError("Schedule P Part II covers one to four interests per schedule; attach more.")
    cols = []
    for i, it in enumerate(interests):
        name = "ABCD"[i]
        if it is None:
            cols.append(None)
            continue
        g = lambda k, it=it, name=name: _amt(f"interest {name} line {k}", it.get(str(k)))
        l1, l2 = g(1), g(2)
        out = {"1": l1, "2": l2, "3": l1 - l2}
        if "18" in it and it["18"] is not None:
            if any(it.get(k) is not None for k in ("4", "6", "7", "10", "11", "13", "14")):
                raise ValueError(f"Schedule P interest {name}: line 18 is used instead of lines 4-17 "
                                 "(Schedule K-3 Part XIII line 7 only).")
            out["18"] = g(18)
            cols.append(out)
            continue
        l4, l6, l7 = g(4), g(6), g(7)
        l5 = out["3"] - l4
        out.update({"4": l4, "5": l5, "6": l6, "7": l7})
        out["8"], _ = _smaller(l4, l6)
        out["9"], src = _smaller(l5, l7)
        lt_keys = ("10", "11", "13", "14")
        given = [it.get(k) is not None for k in lt_keys]
        if any(given) and not all(given):
            raise ValueError(f"Schedule P interest {name}: give lines 10, 11, 13 and 14 together.")
        if all(given):
            l10, l11, l13, l14 = (g(int(k)) for k in lt_keys)
            l12, l15 = l10 + l11, l13 + l14
            out.update({"12": l12, "15": l15})
            if src == "first":
                out["16"] = l12
            elif src == "second":
                out["16"] = l15
            else:
                out["16"] = ZERO
            out["17"] = out["9"] - out["16"]
        cols.append(out)
    used = [c for c in cols if c is not None]
    return {"interests": cols, "part1_number_of_transfers": len(used),
            "part1_total_proceeds": sum((c["1"] for c in used), ZERO)}


def schedule_p(*, part1_rows, part2_interests=None, reviewed):
    """Schedule P (Form 1040-NR) 2025: Part I rows (a)-(f) and Part II columns A-D, paired by letter.

    part1_rows: up to four Part I dicts (or None). part2_interests: list parallel to part1_rows, each a
    part2 interest dict or None (Part I only). A Part II column needs a Part I row."""
    if reviewed is not True:
        raise ValueError("Schedule P requires an explicitly reviewed input set.")
    rows = part1(part1_rows)
    if part2_interests is None:
        part2_interests = [None] * len(rows)
    if len(part2_interests) != len(rows):
        raise ValueError("Schedule P: give one Part II entry (or None) per Part I row.")
    for row, it in zip(rows, part2_interests):
        if it is not None and row is None:
            raise ValueError("Schedule P: a Part II column needs its Part I row.")
    p2 = part2(interests=list(part2_interests), reviewed=True)
    used = [r for r in rows if r is not None]
    return {"part1": rows, "part2": p2,
            "part1_number_of_transfers": len(used),
            "part1_total_proceeds": p2["part1_total_proceeds"]}
