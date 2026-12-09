"""2025 Form 4562 Part V listed property: vehicle mileage (Section B lines 30-33) and
Section A lines 25-29 routing (review-only).

Transcribed from the printed 2025 Form 4562,
https://www.irs.gov/pub/irs-prior/f4562--2025.pdf (sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a),
extracted with pdftotext. Exact decimal arithmetic. Review-only.

Not built: Section A cost and depreciation computation (columns b-i), Section C employer
exceptions, and the Part VI amortization. Refuses rather than guesses.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse

FORM = "Form 4562"


def _miles(v, label):
    try:
        d = Decimal(str(v))
    except Exception:
        raise refuse(FORM, label, f"{label} is not a number.", "Enter the miles as a whole number.")
    if d < 0:
        raise refuse(FORM, label, f"{label} is negative.", "Enter miles as zero or a positive number.")
    return d


def _amount(v, label):
    try:
        d = Decimal(str(v))
    except Exception:
        raise refuse(FORM, label, f"{label} is not a number.", "Enter a nonnegative dollar amount.")
    if d < 0:
        raise refuse(FORM, label, f"{label} is negative.", "Enter a nonnegative dollar amount.")
    return d


def vehicle_mileage(*, business, commuting, personal, evidence, written) -> dict:
    """Section B lines 30-33 and the 24a/24b evidence gate.

    evidence / written: "Yes" or "No" as printed on lines 24a and 24b.
    """
    b = _miles(business, "Part V line 30")
    c = _miles(commuting, "Part V line 31")
    p = _miles(personal, "Part V line 32")
    if evidence != "Yes":
        raise refuse(FORM, "Part V line 24a",
                     "No evidence of business or investment use is recorded for this listed property.",
                     "Obtain adequate records or other sufficient evidence for the vehicle use, then answer Yes on line 24a.")
    if written != "Yes":
        raise refuse(FORM, "Part V line 24b",
                     "Evidence is not written.",
                     "Keep written evidence for the vehicle use, then answer Yes on line 24b.")
    total = b + c + p                              # line 33 = 30 + 31 + 32
    if total == 0:
        raise refuse(FORM, "Part V line 33",
                     "Total miles driven during the year is zero.",
                     "Enter business, commuting and personal miles for the vehicle.")
    pct = (b / total * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"line33": str(total), "business_pct": f"{pct:.2f}"}


def part_v_totals(rows) -> dict:
    """Lines 25-29 routing. rows: dicts with pct (percent of qualified business use),
    h (column h depreciation) and i (column i Section 179 cost; line 26 only)."""
    line28 = Decimal(0)
    line29 = Decimal(0)
    line26_h = Decimal(0)
    line27_h = Decimal(0)
    line26_basis = Decimal(0)
    line27_basis = Decimal(0)
    classified = []
    for r in rows:
        pct = Decimal(str(r["pct"]))
        if pct < 0 or pct > 100:
            raise refuse(FORM, "Part V Section A column (c)",
                         "Business/investment percentage must be between 0 and 100.",
                         "Enter the business/investment use percentage as printed.")
        basis = _amount(r.get("basis", "0.00"), "Part V column (e)")
        h = _amount(r["h"], "Part V column (h)")
        i = _amount(r["i"], "Part V column (i)")
        line28 += h
        if pct > 50:
            classified.append("26")
            line26_h += h
            line26_basis += basis
            line29 += i
        else:
            classified.append("27")
            line27_h += h
            line27_basis += basis
    return {
        "line28": f"{line28:.2f}",
        "line29": f"{line29:.2f}",
        "line26_h": f"{line26_h:.2f}",
        "line27_h": f"{line27_h:.2f}",
        "line26_i": f"{line29:.2f}",
        "line26_basis": f"{line26_basis:.2f}",
        "line27_basis": f"{line27_basis:.2f}",
        "basis_total": f"{line26_basis + line27_basis:.2f}",
        "classified": classified,
    }

def review_record(record):
    """Validate and calculate a reviewed Form 4562 Part V record."""
    if not isinstance(record, dict) or set(record) != {"vehicle", "rows"}:
        raise ValueError("Form 4562 listed-property review requires vehicle and rows fields.")
    vehicle, rows = record["vehicle"], record["rows"]
    if not isinstance(vehicle, dict) or not isinstance(rows, list):
        raise ValueError("Form 4562 listed-property review fields have invalid types.")
    return {"vehicle": vehicle_mileage(**vehicle), "part_v_totals": part_v_totals(rows)}
