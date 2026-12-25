"""Schedule D (Form 990) Parts V, VI, XI and XII: endowment roll-forward, land/buildings/equipment totals and the
audited-financial-statement reconciliations, with their ties to Form 990.

Source: Schedule D (Form 990) and its instructions, Rev. 12-2024, https://www.irs.gov/pub/irs-pdf/f990sd.pdf and
i990sd.pdf (hashes in data/irs-990-schedules-pdf-sha256.json). No file named for 2025 is posted for this schedule, so
the latest posting is used; confirm against the 2025 revision when the IRS posts it.
  Part V line 1g = 1a + 1b + 1c (earnings, or minus losses) - 1d - 1e - 1f, per column; lines 2a-2c percentages
    "should equal 100%" (refused otherwise);
  Part VI column (d) = (a) + (b) - (c) per line, total = sum of lines 1a-1e; column (d) must equal Form 990 Part X
    line 10c column (B), the sum of (a) and (b) must equal Part X line 10a, and (c) must equal line 10b; no amount in
    column (c) for 1a Land;
  Part XI 2e = 2a+2b+2c+2d; 3 = 1 - 2e; 4c = 4a + 4b; 5 = 3 + 4c, which "must equal Form 990, Part I, line 12";
  Part XII 2e = 2a+2b+2c+2d; 3 = 1 - 2e; 4c = 4a + 4b; 5 = 3 + 4c, which "must equal Form 990, Part I, line 18".
Refused (ValueError): a percentage total other than 100; a break in any tie above; accumulated depreciation on land;
a negative amount where the form takes magnitudes; an unreviewed input set.
Not built: Parts I-IV, VII-X and XIII (information and listing parts).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v, allow_negative=False):
    if v is None:
        raise refuse('Form 990', 'n/a', f"Schedule D {label} is missing; enter 0 if none.", f"Schedule D {label} is missing; enter 0 if none.")
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not allow_negative:
        raise refuse('Form 990', 'n/a', f"Schedule D {label} cannot be negative.", f"Schedule D {label} cannot be negative.")
    return m


def part5(*, columns, percentages, reviewed):
    """columns: five dicts (current year first) with a, b, c (may be negative), d, e, f; percentages: {"a","b","c"}."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule D requires an explicitly reviewed input set.", "Schedule D requires an explicitly reviewed input set.")
    if len(columns) != 5:
        raise refuse('Form 990', 'n/a', "Schedule D Part V takes five year columns (current, prior, two, three, four years back).", "Schedule D Part V takes five year columns (current, prior, two, three, four years back).")
    ends = []
    for i, col in enumerate(columns):
        a, b, c = _a(f"1a col {i}", col["a"]), _a(f"1b col {i}", col["b"]), _a(f"1c col {i}", col["c"], True)
        d, e, f = _a(f"1d col {i}", col["d"]), _a(f"1e col {i}", col["e"]), _a(f"1f col {i}", col["f"])
        ends.append(a + b + c - d - e - f)
    pct = [Decimal(percentages[k]) for k in ("a", "b", "c")]
    if any(p < 0 for p in pct) or sum(pct) != 100:
        raise refuse('Form 990', '2a', "Schedule D Part V lines 2a-2c percentages must be zero or more and total 100.", "Schedule D Part V lines 2a-2c percentages must be zero or more and total 100.")
    return {"1g": tuple(ends)}


def part6(*, rows, form990_10a, form990_10b, form990_10c_b, reviewed):
    """rows: {"1a": {"a","b","c"}, ... "1e"} -> column (d) and totals, tied to Form 990 Part X lines 10a-10c."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule D requires an explicitly reviewed input set.", "Schedule D requires an explicitly reviewed input set.")
    keys = ("1a", "1b", "1c", "1d", "1e")
    out, ta, tb, tc = {}, ZERO, ZERO, ZERO
    for k in keys:
        if k not in rows:
            raise refuse('Form 990', 'see message', f"Schedule D Part VI line {k} is missing; enter 0 if none.", f"Schedule D Part VI line {k} is missing; enter 0 if none.")
        a, b, c = _a(f"{k}(a)", rows[k]["a"]), _a(f"{k}(b)", rows[k]["b"]), _a(f"{k}(c)", rows[k]["c"])
        if k == "1a" and c != 0:
            raise refuse('Form 990', 'n/a', "Schedule D Part VI: no accumulated depreciation on 1a Land.", "Schedule D Part VI: no accumulated depreciation on 1a Land.")
        out[k] = a + b - c
        ta, tb, tc = ta + a, tb + b, tc + c
    total_d = ta + tb - tc
    if ta + tb != _a("Form 990 line 10a", form990_10a):
        raise refuse('Form 990', '10a', "Schedule D Part VI columns (a)+(b) must equal Form 990 Part X line 10a.", "Schedule D Part VI columns (a)+(b) must equal Form 990 Part X line 10a.")
    if tc != _a("Form 990 line 10b", form990_10b):
        raise refuse('Form 990', '10b', "Schedule D Part VI column (c) must equal Form 990 Part X line 10b.", "Schedule D Part VI column (c) must equal Form 990 Part X line 10b.")
    if total_d != _a("Form 990 line 10c col (B)", form990_10c_b):
        raise refuse('Form 990', '10c', "Schedule D Part VI column (d) must equal Form 990 Part X line 10c column (B).", "Schedule D Part VI column (d) must equal Form 990 Part X line 10c column (B).")
    return {"column_d": out, "total_d": total_d}


def _reconcile(label, line1, adds2, adds4, form990_total):
    one = _a(f"{label} line 1", line1)
    two = sum((_a(f"{label} line 2{k}", v) for k, v in adds2.items()), ZERO)
    four = sum((_a(f"{label} line 4{k}", v) for k, v in adds4.items()), ZERO)
    three = one - two
    five = three + four
    if five != _a(f"{label} Form 990 total", form990_total):
        raise refuse('Form 990', '5', f"Schedule D {label} line 5 must equal the Form 990 total ({five} vs {form990_total}).", f"Schedule D {label} line 5 must equal the Form 990 total ({five} vs {form990_total}).")
    return {"2e": two, "3": three, "4c": four, "5": five}


def part11(*, line1, lines2, lines4, form990_part1_line12, reviewed):
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule D requires an explicitly reviewed input set.", "Schedule D requires an explicitly reviewed input set.")
    return _reconcile("Part XI", line1, lines2, lines4, form990_part1_line12)


def part12(*, line1, lines2, lines4, form990_part1_line18, reviewed):
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule D requires an explicitly reviewed input set.", "Schedule D requires an explicitly reviewed input set.")
    return _reconcile("Part XII", line1, lines2, lines4, form990_part1_line18)
