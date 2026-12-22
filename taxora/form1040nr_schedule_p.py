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
Return wiring (2025 i1040nr): routed Part II amounts (lines 8-18) feed Form 1040-NR lines 7a and 8 only through
Form 4797, Form 8949 and Schedule D, which are not built; return_lines() refuses any nonzero routed amount and
adds nothing when all are zero (see ROUTED_LINES). Not built: those forms, treaty exceptions and the Form 8833 disclosure.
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
            out.update({"10": l10, "11": l11, "12": l12, "13": l13, "14": l14, "15": l15})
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


# Return wiring (2025 i1040nr, Schedule P line instructions). Each routed Part II line sends its amount to a
# Form 1040-NR line only through forms that are not built here (Form 4797 and Schedule 1 line 4 for line 8;
# Form 8949 and Schedule D for lines 9, 17 and 18; the collectibles and unrecaptured 1250 income reporting for
# lines 10, 11, 13, 14 and 16, whose target the pinned text does not name). A routed amount is refused unless it
# is zero, so no Schedule P amount reaches Form 1040-NR lines 7a or 8 without those forms. Part I totals and
# Part II lines 1-7 and 12 and 15 have no Form 1040-NR line in the pinned text and are not carried.
ROUTED_LINES = {
    "8": "Form 1040-NR line 8 (Schedule 1 line 4 via Form 4797, Part II, line 10, column (g))",
    "9": "Form 1040-NR line 7a (Form 8949 then Schedule D)",
    "10": "income reporting for collectibles gain (line 16 path; target not in the pinned text)",
    "11": "income reporting for unrecaptured section 1250 gain (line 16 path; target not in the pinned text)",
    "13": "income reporting for collectibles gain (line 16 path; target not in the pinned text)",
    "14": "income reporting for unrecaptured section 1250 gain (line 16 path; target not in the pinned text)",
    "16": "income reporting for lines 10 and 11, or 13 and 14 (target not in the pinned text)",
    "17": "Form 1040-NR line 7a (Form 8949, Part II, check box (F), then Schedule D)",
    "18": "Form 1040-NR line 7a (Form 8949, Form 4797 and Schedule D, as appropriate)",
}


def return_refusals(result):
    """List the routed Part II amounts that are nonzero in a schedule_p() result (refused for now)."""
    if not isinstance(result, dict) or "part2" not in result or "interests" not in result["part2"]:
        raise ValueError("Schedule P return wiring needs a schedule_p() result.")
    out = []
    for i, col in enumerate(result["part2"]["interests"]):
        if col is None:
            continue
        for line, target in ROUTED_LINES.items():
            amount = col.get(line)
            if amount is not None and amount != ZERO:
                out.append({"column": "ABCD"[i], "line": line, "amount": amount, "target": target})
    return out


def return_lines(result):
    """Form 1040-NR entries from a schedule_p() result. Lines 7a and 8 are unchanged (zero) only when every
    routed amount is zero; otherwise this refuses and names the line and the unbuilt form."""
    refused = return_refusals(result)
    if refused:
        detail = "; ".join(f"column {r['column']} line {r['line']} = {r['amount']} -> {r['target']}"
                           for r in refused)
        raise ValueError("Schedule P amounts can't reach Form 1040-NR yet (Form 4797, Form 8949 and Schedule D "
                         f"are not built): {detail}.")
    return {"7a": ZERO, "8": ZERO}
