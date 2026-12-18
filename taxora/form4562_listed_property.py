"""2025 Form 4562 Part V listed property: vehicle mileage (Section B lines 30-33) and
Section A lines 25-29 routing (review-only).

Transcribed from the printed 2025 Form 4562,
https://www.irs.gov/pub/irs-prior/f4562--2025.pdf (sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a),
extracted with pdftotext. Exact decimal arithmetic. Review-only.

section_a() figures Section A columns (c)-(i) and lines 25-29 for listed property placed in
service in 2025 (see the notes above it). Not built: later recovery years, the passenger
automobile limit when section 179 or the special allowance is claimed and the limit binds,
Section C employer exceptions, and the Part VI amortization. Refuses rather than guesses.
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


def part_v_totals(rows, line25="0") -> dict:
    """Lines 25-29 routing. rows: dicts with pct (percent of qualified business use),
    h (column h depreciation) and i (column i Section 179 cost; line 26 only). Line 28 adds
    column (h) on lines 25 through 27, so the line 25 special allowance is included."""
    line28 = Decimal(str(line25))
    line29 = Decimal(0)
    classified = []
    for r in rows:
        pct = Decimal(str(r["pct"]))
        if pct < 0 or pct > 100:
            raise refuse(FORM, "Part V Section A column (c)",
                         "Business/investment percentage must be between 0 and 100.",
                         "Enter the business/investment use percentage as printed.")
        h = Decimal(str(r["h"]))
        i = Decimal(str(r["i"]))
        line28 += h
        if pct > 50:
            classified.append("26")
            line29 += i
        else:
            classified.append("27")
    return {
        "line28": f"{line28:.2f}",
        "line29": f"{line29:.2f}",
        "classified": classified,
    }


# Section A columns (c)-(i) for listed property placed in service in 2025.
# Sources (read 2026-12-14): Instructions for Form 4562 (2025), Part V: column (e) is column
# (d) times column (c) less the section 179 expense and the special depreciation allowance;
# line 25 is the special allowance; line 26 is more than 50% qualified business use (line 19
# rules), line 27 is 50% or less (straight line over the ADS period, 5 years for automobiles,
# column (e) divided by column (f) with the line 19 conventions); for a passenger automobile
# the total of columns (h) and (i) on line 26 or 27 plus line 25 for the same automobile cannot
# exceed the limit times the column (c) percentage. Rev. Proc. 2025-16 Tables 1 and 2: first-
# year limit $20,200 with the section 168(k) allowance and $12,200 without (2nd year $19,600,
# 3rd $11,800, later $7,060). Elected section 179 and the allowance are taken as entered; regular
# depreciation (column (h)) is cut back to what the limit leaves. If 179 plus the allowance alone
# exceed the limit, which of them gives way is not stated in the text read, so that is refused.
CAP_2025 = {True: Decimal("20200"), False: Decimal("12200")}
ADS_FRACTION = {"half_year": Decimal("0.5"), "mid_quarter_q1": Decimal("0.875"), "mid_quarter_q2": Decimal("0.625"),
                "mid_quarter_q3": Decimal("0.375"), "mid_quarter_q4": Decimal("0.125")}
SECTION_A = ("description", "placed_in_service", "business_investment_pct", "qualified_business_pct", "cost",
             "passenger_automobile", "recovery_years", "convention", "section_179", "special_allowance")
ALLOWANCE = ("acquired_after_jan19_2025", "long_production_or_aircraft", "elect_transitional")
CENTS = Decimal("0.01")


def _dec(v, label):
    try:
        d = Decimal(str(v)) if type(v) is str else None
    except Exception:
        d = None
    if d is None or not d.is_finite() or d < 0:
        raise refuse(FORM, label, f"{label} is not a non-negative amount.", "Enter it as a decimal string.")
    return d


def section_a(assets) -> dict:
    """Lines 25-29 for listed property placed in service in 2025 (first recovery year)."""
    from taxora import bonus_depreciation, macrs

    if type(assets) is not list or not assets:
        raise refuse(FORM, "Part V Section A", "No listed property was given.", "List each item of listed property.")
    line25 = line29 = Decimal(0)
    rows26, rows27 = [], []
    for a in assets:
        if type(a) is not dict or set(a) != set(SECTION_A):
            raise refuse(FORM, "Part V Section A", "A listed property row has missing or unknown fields.",
                         "Give exactly the Section A fields.")
        if type(a["placed_in_service"]) is not str or not a["placed_in_service"].startswith("2025-"):
            raise refuse(FORM, "Part V column (b)", "Only property placed in service in 2025 is built.",
                         "Figure later recovery years from the earlier return.")
        bi = _dec(a["business_investment_pct"], "Part V column (c)")
        q = _dec(a["qualified_business_pct"], "Part V qualified business use")
        if bi > 100 or q > bi:
            raise refuse(FORM, "Part V column (c)", "Use percentages are out of range.",
                         "Qualified business use is part of business/investment use, at most 100%.")
        if type(a["passenger_automobile"]) is not bool:
            raise refuse(FORM, "Part V column (a)", "Say whether this is a passenger automobile.",
                         "Answer true or false.")
        cost = _dec(a["cost"], "Part V column (d)")
        base = (cost * bi / 100).quantize(CENTS, rounding=ROUND_HALF_UP)
        s179 = _dec(a["section_179"], "Part V column (i)")
        conv = a["convention"]
        if conv not in ADS_FRACTION:
            raise refuse(FORM, "Part V column (g)", "Convention must be half_year or mid_quarter_q1-q4.",
                         "Use the line 19 convention that applies.")
        bonus = Decimal(0)
        if q > 50:
            if s179 > base:
                raise refuse(FORM, "Part V column (i)", "Section 179 exceeds the business/investment basis.",
                             "Reduce the elected section 179 cost.")
            allowance = a["special_allowance"]
            if allowance is not None:
                if type(allowance) is not dict or set(allowance) != set(ALLOWANCE):
                    raise refuse(FORM, "Part V line 25", "Special allowance facts are incomplete.",
                                 "Give the acquisition date, property class and transitional election flags.")
                bonus = bonus_depreciation.allowance(2025, str(base - s179), **allowance)
            e = base - s179 - bonus
            try:
                first = macrs.rates(a["recovery_years"], conv)[0]
            except macrs.MacrsError:
                raise refuse(FORM, "Part V column (f)", "Unsupported recovery period.",
                             "Use 3, 5, 7, 10, 15 or 20 years.") from None
            h = (e * first).quantize(CENTS, rounding=ROUND_HALF_UP)
            method = "200 DB" if a["recovery_years"] <= 10 else "150 DB"
        else:
            if s179 or a["special_allowance"] is not None:
                raise refuse(FORM, "Part V line 27", "Property used 50% or less in a qualified business use gets "
                             "no section 179 deduction or special allowance.", "Remove them.")
            if type(a["recovery_years"]) is not int or not 1 <= a["recovery_years"] <= 50:
                raise refuse(FORM, "Part V column (f)", "Give the ADS recovery period in years.",
                             "Automobiles and computers use 5 years.")
            e = base
            h = (e / a["recovery_years"] * ADS_FRACTION[conv]).quantize(CENTS, rounding=ROUND_HALF_UP)
            method = "S/L"
        if a["passenger_automobile"]:
            cap = (CAP_2025[bonus > 0] * bi / 100).quantize(CENTS, rounding=ROUND_HALF_UP)
            if s179 + bonus > cap:
                raise refuse(FORM, "Part V line 26", "Section 179 plus the special allowance already exceed the passenger "
                             "automobile limit; which of them gives way is not stated in the instructions read.",
                             "Reduce the elected section 179 cost or the allowance by hand (Publication 946, chapter 5).")
            if s179 + bonus + h > cap:
                h = cap - s179 - bonus   # column (h) plus column (i) plus line 25 cannot exceed the limit (Part V instructions)
        row = {"a": a["description"], "b": a["placed_in_service"], "c": f"{bi:.2f}%", "d": f"{cost:.2f}",
               "e": f"{e:.2f}", "f": f"{a['recovery_years']} yrs", "g": f"{method}-{'HY' if conv == 'half_year' else 'MQ'}",
               "h": f"{h:.2f}"}
        line25 += bonus
        if q > 50:
            row["i"] = f"{s179:.2f}"
            line29 += s179
            rows26.append(row)
        else:
            rows27.append(row)
    line28 = line25 + sum(Decimal(r["h"]) for r in rows26 + rows27)
    return {"line25": f"{line25:.2f}", "line26": rows26, "line27": rows27, "line28": f"{line28:.2f}",
            "line29": f"{line29:.2f}", "source": "Instructions for Form 4562 (2025) Part V; Rev. Proc. 2025-16"}
