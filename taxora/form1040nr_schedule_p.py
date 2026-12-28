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
Return wiring (pinned 2025 i1040nr, i8949, i1040sd, f4797, f1040sd, f1040s1, i1040gi):
  line 8 -> Form 4797 Part II line 10 column (g) -> line 18b -> Schedule 1 line 4 -> Form 1040-NR line 8;
  line 9 (or line 17 when lines 10-17 are completed) -> Form 8949 box C (short term) or F (long term), column (h),
  with columns (d), (e) from lines 1, 2, the difference in column (g) with code P -> Schedule D -> line 7a.
  Holding period from Part I columns (e), (f): long term is more than 1 year, counted from the day after
  acquisition. Schedule D applies the $3,000 ($1,500 mfs) loss limit.
Still refused: nonzero lines 10, 11, 13, 14 and 16 (the line 16 text names no line for that income) and line 18
("Form 8949, Form 4797, and Schedule D, as appropriate" does not say which); installment sales (Form 6252);
applicable partnership interests (3-year holding period); 28% rate or unrecaptured 1250 gain on Schedule D
(Schedule D Tax Worksheet); treaty exceptions and the Form 8833 disclosure. Loss limitations outside
Schedule D (basis, at-risk, passive, excess business loss) are the reviewer's and are not applied.
"""
import datetime
import re
from decimal import Decimal

from taxora.form4797 import form4797
from taxora.money import money
from taxora.schedule_d_1040 import schedule_d
from .diagnostics import refuse

ZERO = Decimal("0.00")
_EIN = re.compile(r"[0-9]{2}-[0-9]{7}\Z")
_DATE = re.compile(r"(0[1-9]|1[0-2])/(0[1-9]|[12][0-9]|3[01])/([0-9]{4})\Z")


def _date(label, value):
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I {label} must be a date as mm/dd/yyyy.", f"Schedule P Part I {label} must be a date as mm/dd/yyyy.")
    m, d, y = (int(x) for x in value.split("/"))
    try:
        return datetime.date(y, m, d)
    except ValueError:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I {label} is not a real calendar date: {value}.", f"Schedule P Part I {label} is not a real calendar date: {value}.")


def part1_row(letter, row):
    """Validate one Part I row (columns a-f) and return its normalized entries."""
    if not isinstance(row, dict):
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter} must be a dict of columns (a)-(f).", f"Schedule P Part I row {letter} must be a dict of columns (a)-(f).")
    name = row.get("a")
    if not isinstance(name, str) or not name.strip():
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: column (a) name of partnership is required.", f"Schedule P Part I row {letter}: column (a) name of partnership is required.")
    address = row.get("b")
    if not isinstance(address, str) or not address.strip():
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: column (b) address is required.", f"Schedule P Part I row {letter}: column (b) address is required.")
    ein = row.get("c")
    if not isinstance(ein, str) or not _EIN.fullmatch(ein):
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: column (c) EIN must be NN-NNNNNNN "
                         "(no EIN is refused: the instructions do not state how to report one).", f"Schedule P Part I row {letter}: column (c) EIN must be NN-NNNNNNN "
                         "(no EIN is refused: the instructions do not state how to report one).")
    pct, units = row.get("d1"), row.get("d2")
    if pct is None and units is None:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: enter the percentage (d)(1) or the units (d)(2), "
                         "and -0- in the other column.", f"Schedule P Part I row {letter}: enter the percentage (d)(1) or the units (d)(2), "
                         "and -0- in the other column.")
    d1, d2 = ZERO, ZERO
    if pct is not None:
        pct_v = Decimal(pct) if isinstance(pct, str) else Decimal(str(pct))
        if not (Decimal("0") <= pct_v <= Decimal("100")):
            raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: column (d)(1) percentage must be 0 to 100.", f"Schedule P Part I row {letter}: column (d)(1) percentage must be 0 to 100.")
        d1 = pct_v
    if units is not None:
        d2 = money(units if isinstance(units, str) else str(units))
        if d2 < 0:
            raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: column (d)(2) units cannot be negative.", f"Schedule P Part I row {letter}: column (d)(2) units cannot be negative.")
    if d1 != 0 and d2 != 0:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: both (d)(1) and (d)(2) are nonzero.", f"Schedule P Part I row {letter}: both (d)(1) and (d)(2) are nonzero.")
    acquired = _date(f"row {letter} column (e) date acquired", row.get("e"))
    transferred = _date(f"row {letter} column (f) date transferred", row.get("f"))
    if transferred < acquired:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: date transferred is before date acquired.", f"Schedule P Part I row {letter}: date transferred is before date acquired.")
    return {"a": name.strip(), "b": address.strip(), "c": ein, "d1": d1, "d2": d2,
            "e": row["e"], "f": row["f"]}


def part1(rows):
    """rows: list of up to four Part I dicts (None for an unused row). Rows must be used from A upward."""
    if not 1 <= len(rows) <= 4:
        raise refuse('Form 1040NR', 'n/a', "Schedule P Part I covers one to four transfers per schedule; attach more.", "Schedule P Part I covers one to four transfers per schedule; attach more.")
    out, seen_gap = [], False
    for i, row in enumerate(rows):
        letter = "ABCD"[i]
        if row is None:
            seen_gap = True
            out.append(None)
            continue
        if seen_gap:
            raise refuse('Form 1040NR', 'n/a', f"Schedule P Part I row {letter}: rows must be used from A without gaps.", f"Schedule P Part I row {letter}: rows must be used from A without gaps.")
        out.append(part1_row(letter, row))
    return out


def _amt(label, value):
    if value is None:
        raise refuse('Form 1040NR', 'n/a', f"Missing Schedule P entry: {label}; enter 0 if none.", f"Missing Schedule P entry: {label}; enter 0 if none.")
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
        raise refuse('Form 1040NR', 'n/a', "Schedule P requires an explicitly reviewed input set.", "Schedule P requires an explicitly reviewed input set.")
    if not 1 <= len(interests) <= 4:
        raise refuse('Form 1040NR', 'n/a', "Schedule P Part II covers one to four interests per schedule; attach more.", "Schedule P Part II covers one to four interests per schedule; attach more.")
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
                raise refuse('Form 1040NR', '18', f"Schedule P interest {name}: line 18 is used instead of lines 4-17 "
                                 "(Schedule K-3 Part XIII line 7 only).", f"Schedule P interest {name}: line 18 is used instead of lines 4-17 "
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
            raise refuse('Form 1040NR', '10', f"Schedule P interest {name}: give lines 10, 11, 13 and 14 together.", f"Schedule P interest {name}: give lines 10, 11, 13 and 14 together.")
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
        raise refuse('Form 1040NR', 'n/a', "Schedule P requires an explicitly reviewed input set.", "Schedule P requires an explicitly reviewed input set.")
    rows = part1(part1_rows)
    if part2_interests is None:
        part2_interests = [None] * len(rows)
    if len(part2_interests) != len(rows):
        raise refuse('Form 1040NR', 'n/a', "Schedule P: give one Part II entry (or None) per Part I row.", "Schedule P: give one Part II entry (or None) per Part I row.")
    for row, it in zip(rows, part2_interests):
        if it is not None and row is None:
            raise refuse('Form 1040NR', 'n/a', "Schedule P: a Part II column needs its Part I row.", "Schedule P: a Part II column needs its Part I row.")
    p2 = part2(interests=list(part2_interests), reviewed=True)
    used = [r for r in rows if r is not None]
    return {"part1": rows, "part2": p2,
            "part1_number_of_transfers": len(used),
            "part1_total_proceeds": p2["part1_total_proceeds"]}


# Return wiring (2025 i1040nr, Schedule P line instructions). Lines 8, 9 and 17 are wired; the others below are
# refused unless zero. Part I totals and Part II lines 1-7, 12 and 15 have no Form 1040-NR line of their own.
WIRED_LINES = ("8", "9", "17")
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
_INPUT_KEYS = {"filing_status", "installment_sale", "applicable_partnership_interest",
               "other_schedule1_line10", "schedule_d"}
_SCHEDULE_D_KEYS = {"rows", "line1a", "line4", "line5", "line8a", "line11", "line12", "line13", "carryover",
                    "prior_year", "qualified_dividends"}
NR_STATUSES = ("single", "mfs", "qss")


def return_refusals(result):
    """List the nonzero routed Part II amounts in a schedule_p() result."""
    if not isinstance(result, dict) or "part2" not in result or "interests" not in result["part2"]:
        raise refuse('Form 1040NR', 'n/a', "Schedule P return wiring needs a schedule_p() result.", "Schedule P return wiring needs a schedule_p() result.")
    out = []
    for i, col in enumerate(result["part2"]["interests"]):
        if col is None:
            continue
        for line, target in ROUTED_LINES.items():
            amount = col.get(line)
            # Line 9 is replaced by line 17 on Form 8949 when lines 10-17 are completed.
            if line == "9" and "17" in col:
                continue
            if amount is not None and amount != ZERO:
                out.append({"column": "ABCD"[i], "line": line, "amount": amount, "target": target})
    return out


def is_long_term(acquired, transferred):
    """More than 1 year, counting from the day after acquisition (i8949, holding period). mm/dd/yyyy."""
    a, t = _date("column (e)", acquired), _date("column (f)", transferred)
    try:
        anniversary = a.replace(year=a.year + 1)
    except ValueError:  # acquired February 29
        anniversary = datetime.date(a.year + 1, 2, 28)
    return t > anniversary


def return_lines(result, inputs=None):
    """Form 1040-NR lines 7a and 8 from a schedule_p() result.

    Without inputs, every routed amount must be zero and both entries are zero (nothing added). With inputs,
    "7a" is the whole line 7a from Schedule D (Schedule P rows plus inputs["schedule_d"]) and "8" is
    inputs["other_schedule1_line10"] (the rest of Schedule 1, line 10) plus the Form 4797 line 18b from line 8.
    """
    refused = return_refusals(result)
    unbuilt = [r for r in refused if r["line"] not in WIRED_LINES]
    if unbuilt:
        detail = "; ".join(f"column {r['column']} line {r['line']} = {r['amount']} -> {r['target']}"
                           for r in unbuilt)
        raise refuse('Form 1040NR', 'n/a', f"Schedule P amounts can't reach Form 1040-NR (rule not stated or not built): {detail}.", f"Schedule P amounts can't reach Form 1040-NR (rule not stated or not built): {detail}.")
    if inputs is None:
        if refused:
            detail = "; ".join(f"column {r['column']} line {r['line']} = {r['amount']} -> {r['target']}"
                               for r in refused)
            raise refuse('Form 1040NR', 'n/a', f"Schedule P needs return wiring inputs to reach Form 1040-NR: {detail}.", f"Schedule P needs return wiring inputs to reach Form 1040-NR: {detail}.")
        return {"7a": ZERO, "8": ZERO}
    if not isinstance(inputs, dict) or set(inputs) - _INPUT_KEYS:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P return inputs take only: {sorted(_INPUT_KEYS)}.", f"Schedule P return inputs take only: {sorted(_INPUT_KEYS)}.")
    status = inputs.get("filing_status")
    if status not in NR_STATUSES:
        raise refuse('Form 1040NR', 'n/a', "Schedule P return inputs: filing_status must be single, mfs or qss.", "Schedule P return inputs: filing_status must be single, mfs or qss.")
    if inputs.get("installment_sale") is not False:
        raise refuse('Form 1040NR', 'n/a', "Schedule P: confirm installment_sale is False; installment sales go to Form 6252 "
                         "and are not wired.", "Schedule P: confirm installment_sale is False; installment sales go to Form 6252 "
                         "and are not wired.")
    if inputs.get("applicable_partnership_interest") is not False:
        raise refuse('Form 1040NR', 'n/a', "Schedule P: confirm applicable_partnership_interest is False; its 3-year holding "
                         "period is not built.", "Schedule P: confirm applicable_partnership_interest is False; its 3-year holding "
                         "period is not built.")
    sd = dict(inputs.get("schedule_d") or {})
    if set(sd) - _SCHEDULE_D_KEYS:
        raise refuse('Form 1040NR', 'n/a', f"Schedule P return inputs: unsupported Schedule D keys {sorted(set(sd) - _SCHEDULE_D_KEYS)}.", f"Schedule P return inputs: unsupported Schedule D keys {sorted(set(sd) - _SCHEDULE_D_KEYS)}.")
    other8 = _amt("other Schedule 1 line 10 amount", inputs.get("other_schedule1_line10"))

    rows_8949, rows_4797, ordinary = [], [], ZERO
    for i, col in enumerate(result["part2"]["interests"]):
        if col is None or "9" not in col:
            continue
        row, letter = result["part1"][i], "ABCD"[i]
        long = is_long_term(row["e"], row["f"])
        if "17" in col and not long:
            raise refuse('Form 1040NR', '10', f"Schedule P column {letter}: lines 10-17 apply only to a long-term capital gain "
                             "or loss, but Part I dates show a holding period of 1 year or less.", f"Schedule P column {letter}: lines 10-17 apply only to a long-term capital gain "
                             "or loss, but Part I dates show a holding period of 1 year or less.")
        if col["8"] != ZERO:
            ordinary += col["8"]
            rows_4797.append({"a": f"{row['a']} {row['c']}", "b": row["e"], "c": row["f"], "g": col["8"]})
        gain = col["17"] if "17" in col else col["9"]
        adjustment = gain - (col["1"] - col["2"])
        rows_8949.append({"box": "F" if long else "C", "description": "From Schedule P (Form 1040-NR)",
                          "acquired": row["e"], "sold": row["f"], "proceeds": str(col["1"]),
                          "cost": str(col["2"]), "adjustment": str(adjustment),
                          "code": "P" if adjustment else "", "gain": str(gain), "reviewed": True})
    f4797 = form4797(part1=[], line10=str(ordinary))
    line4 = money(f4797["lines"]["18b"])
    all_rows = list(sd.pop("rows", ())) + rows_8949
    d = schedule_d(filing_status=status, rows=all_rows, **sd)
    if money(d["lines"].get("18", "0")) or money(d["lines"].get("19", "0")):
        raise refuse('Form 1040NR', '18', "Schedule P: Schedule D lines 18 or 19 need the Schedule D Tax Worksheet, not built "
                         "for Form 1040-NR.", "Schedule P: Schedule D lines 18 or 19 need the Schedule D Tax Worksheet, not built "
                         "for Form 1040-NR.")
    l15, l16 = money(d["lines"]["15"]), money(d["lines"]["16"])
    return {"7a": money(d["1040_line_candidates"]["7a"]), "8": other8 + line4,
            "schedule1_line4": line4, "other_schedule1_line10": other8,
            "form4797_line10": rows_4797, "form4797": f4797["lines"], "form8949_rows": rows_8949,
            "schedule_d": d["lines"], "net_capital_gain": max(ZERO, min(l15, l16))}
