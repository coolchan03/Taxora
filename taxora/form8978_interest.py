"""Form 8978 Part III, line 17 interest and line 18 total, for each affected year.

Source: Instructions for Form 8978 (Including Schedule A) (Rev. December 2024),
irs.gov/pub/irs-pdf/i8978.pdf (sha256 bbc268cc011a1235021532a29ea8cf8a6ad71dc34cdb5941bb58d41e8f6e1816,
read 2026-12-24), Line 17 and Examples 2 and 3:
  - "Interest on any increase in income tax is figured from the original due date of your income tax
    return for each tax year to which an increase in tax is attributable" (section 6226(b)(3)), up to
    "the date the additional reporting year tax is paid".
  - The rate is the section 6621(a)(2) underpayment rate "substituting 'five percentage points' for
    'three percentage points'" (the federal short-term rate plus 5 points); "For additional reporting
    year tax reported as a result of a Form 8986 from an AAR, this substitution is not made" (plus 3).
  - "Interest should not be calculated on any decreases in tax on line 13 for a tax year."
  - "Interest on penalties is figured in the same manner as interest on tax, except it is figured
    from the due date of the partner's return including any valid extensions."
Interest is compounded daily (section 6622) by `taxora/irs_interest.py`; the federal short-term
rate for each quarter is a reviewed input with its revenue ruling. A deposit under section 6603
and the order of payments are not figured.
"""
import datetime
from decimal import Decimal

from . import irs_interest
from .individual_payroll import WorkpaperError, digest, guided

SOURCE = "Instructions for Form 8978 (Rev. December 2024), line 17; 26 U.S.C. 6226(b)(3), 6621, 6622"
YEAR = {"column", "tax_year", "due_date", "extended_due_date", "line13", "line15"}
ROOT = {"filing", "payment_date", "years", "short_term_rates", "source_id", "reviewed"}
POINTS = {"audit": Decimal(5), "aar": Decimal(3)}


def _fail(message, fix):
    raise guided("Form 8978", "Part III, line 17", message, fix)


def _money(v, what):
    if type(v) is not str:
        _fail(f"{what} must be a decimal string.", f"Enter {what} as a decimal string.")
    try:
        d = Decimal(v)
    except Exception:
        _fail(f"{what} must be a decimal string.", f"Enter {what} as a decimal string.")
    if not d.is_finite() or d != d.quantize(Decimal("0.01")):
        _fail(f"{what} must be given to the cent.", f"Round {what} to the cent.")
    return d


def _date(v, what):
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        _fail(f"{what} must be a date (YYYY-MM-DD).", f"Enter {what} as YYYY-MM-DD.")


def _interest(amount, start, end, rates, points, source_id):
    if amount <= 0 or end <= start:
        return Decimal("0.00"), []
    q = {"start_date": start.isoformat(), "end_date": end.isoformat(),
         "amounts": [{"date": start.isoformat(), "kind": "amount_due", "amount": f"{amount:.2f}",
                      "source_id": source_id}],
         "rates": [{"quarter_start": r["quarter_start"], "annual_percent": str(Decimal(r["percent"]) + points),
                    "ruling": r["ruling"]} for r in rates],
         "source_id": source_id, "reviewed": True}
    out = irs_interest.compute(q, digest(q))
    return Decimal(out["interest"]), out["segments"]


def compute(q):
    """q = {"filing": "audit"|"aar", "payment_date", "years": [{column a-d, tax_year, due_date,
    extended_due_date or None, line13 (increase or decrease in tax), line15 (penalties)}],
    "short_term_rates": [{quarter_start, percent, ruling}], source_id, reviewed}."""
    if type(q) is not dict or set(q) != ROOT:
        _fail("Line 17 interest needs " + ", ".join(sorted(ROOT)) + ".", "Give exactly those keys.")
    if q["reviewed"] is not True:
        _fail("The interest input must be reviewed.", "Review the input and set reviewed to true.")
    if q["filing"] not in POINTS:
        _fail("filing must be audit or aar.", "Set filing to audit (Form 8986 from an audit) or aar.")
    paid = _date(q["payment_date"], "payment_date")
    rates = q["short_term_rates"]
    if type(rates) is not list or not rates:
        _fail("short_term_rates needs each quarter's federal short-term rate.", "List the reviewed quarterly rates.")
    for r in rates:
        if type(r) is not dict or set(r) != {"quarter_start", "percent", "ruling"}:
            _fail("Each short-term rate needs quarter_start, percent and ruling.", "Give each rate those keys.")
        p = r["percent"]
        if type(p) is not str or not p.replace(".", "", 1).isdigit() or Decimal(p) > 20:
            _fail("Each short-term rate percent is a plain string such as 4.", "Enter percent as a string such as 4.")
    if type(q["years"]) is not list or not 1 <= len(q["years"]) <= 4:
        _fail("Form 8978 has columns (a) through (d): give one to four years.", "Give one to four affected years.")
    points = POINTS[q["filing"]]
    columns, seen = {}, set()
    for y in q["years"]:
        if type(y) is not dict or set(y) != YEAR:
            _fail("Each year needs " + ", ".join(sorted(YEAR)) + ".", "Give each year exactly those keys.")
        if y["column"] not in ("a", "b", "c", "d") or y["column"] in seen:
            _fail("Each year takes its own column a, b, c or d.", "Give each year a different column.")
        seen.add(y["column"])
        due = _date(y["due_date"], "due_date")
        ext = due if y["extended_due_date"] is None else _date(y["extended_due_date"], "extended_due_date")
        if ext < due:
            _fail("The extended due date can't be before the due date.", "Correct the extended due date.")
        line13 = _money(y["line13"], "line 13")
        line15 = _money(y["line15"], "line 15")
        if line15 < 0:
            _fail("Line 15 penalties can't be negative.", "Enter penalties as zero or more.")
        if max(due, ext) > paid and (line13 > 0 or line15 > 0):
            _fail("The payment date is before a due date.", "Check the payment date and the due dates.")
        try:
            tax_interest, tax_segments = _interest(line13, due, paid, rates, points, q["source_id"])
            pen_interest, pen_segments = _interest(line15, ext, paid, rates, points, q["source_id"])
        except WorkpaperError as exc:
            _fail(f"Line 17 interest for {y['tax_year']}: {exc}", "Add the missing quarterly rate or correct the dates.")
        columns[y["column"]] = {
            "tax_year": y["tax_year"], "line17": tax_interest + pen_interest,
            "interest_on_tax": tax_interest, "interest_on_penalties": pen_interest,
            "no_interest_on_decrease": line13 <= 0,
            "computation": {"tax": tax_segments, "penalties": pen_segments}}
    return {"columns": columns, "line18": sum((c["line17"] for c in columns.values()), Decimal("0.00")),
            "rate": f"federal short-term rate plus {points} points", "source": SOURCE,
            "review": ["Attach the interest computation (Form 8978 line 17). A section 6603 deposit and "
                       "the order payments apply to tax, penalties and interest aren't figured."]}
