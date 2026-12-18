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

Refused (ValueError): more than four interests; a missing entry; an unreviewed input set; lines 10-17 given
partly; line 18 given together with lines 4-9 entries.
Not built: Form 8949, Form 4797 and Schedule D reporting of the results, the partnership information
columns of Part I (name, EIN, dates), treaty exceptions and the Form 8833 disclosure.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")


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
    return {"interests": cols, "part1_number_of_transfers": len(cols),
            "part1_total_proceeds": sum((c["1"] for c in cols), ZERO)}
