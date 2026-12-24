"""Form 4562 Part V listed property (2024 and 2025): vehicle mileage (Section B lines 30-33) and
Section A lines 25-29 routing (review-only).

Transcribed from the printed 2025 Form 4562,
https://www.irs.gov/pub/irs-prior/f4562--2025.pdf (sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a),
extracted with pdftotext. Exact decimal arithmetic. Review-only.

section_a() figures Section A columns (c)-(i) and lines 25-29 for listed property placed in
service in 2025 (see the notes above it). section_a_later() figures column (h) for listed property
placed in service in 2004-2024 from the 2025 Instructions for Form 4562, Part V, column (h) and Tables 2-4
(read from the rendered pages 15-16 of i4562--2025.pdf, sha256 below). Not built here: the passenger
automobile limit when section 179 and the special allowance already exceed it. Section C employer
exceptions and Part VI amortization are in `taxora/form4562_amortization.py`. Refuses rather than guesses.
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
# 3rd $11,800, later $7,060). Pub 946 (2025) chapter 5, Depreciation Worksheet for Passenger
# Automobiles: adjusted maximum = limit x business use (line 9); section 179 claimed cannot
# exceed line 9 (refused here if it does); the allowance is limited to line 9 minus section 179
# (lines 10-11 and 16), and regular depreciation is cut back to what the limit still leaves.
CAP_2025 = {True: Decimal("20200"), False: Decimal("12200")}
# 2024 first-year limit for a passenger automobile (Rev. Proc. 2024-13 Tables 1 and 2; also
# Instructions for Form 4562 (2024), Table 2 note): $20,400 with the special allowance,
# $12,400 without.
CAP_2024 = {True: Decimal("20400"), False: Decimal("12400")}
CAPS = {2024: CAP_2024, 2025: CAP_2025}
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


def section_a(assets, *, tax_year=2025) -> dict:
    """Lines 25-29 for listed property placed in service in tax_year (first recovery year).

    Supports 2024 and 2025.  The 2024 passenger automobile second-year limit is handled by
    ``section_a_later`` and the 2024 rules match the pinned 2024 Form 4562 instructions.
    """
    from taxora import bonus_depreciation, macrs

    if type(tax_year) is not int or tax_year not in CAPS:
        raise refuse(FORM, "Part V Section A", "Listed property first-year rules are built for 2024 and 2025 only.",
                     "Use the Form 4562 instructions for the other year.")
    if type(assets) is not list or not assets:
        raise refuse(FORM, "Part V Section A", "No listed property was given.", "List each item of listed property.")
    line25 = line29 = Decimal(0)
    rows26, rows27 = [], []
    for a in assets:
        if type(a) is not dict or set(a) != set(SECTION_A):
            raise refuse(FORM, "Part V Section A", "A listed property row has missing or unknown fields.",
                         "Give exactly the Section A fields.")
        if type(a["placed_in_service"]) is not str or not a["placed_in_service"].startswith(f"{tax_year}-"):
            raise refuse(FORM, "Part V column (b)", f"Only property placed in service in {tax_year} is built for this row.",
                         "Use section_a_later for earlier years, or the matching tax year.")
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
        cap = None
        if q > 50:
            if s179 > base:
                raise refuse(FORM, "Part V column (i)", "Section 179 exceeds the business/investment basis.",
                             "Reduce the elected section 179 cost.")
            allowance = a["special_allowance"]
            if allowance is not None:
                if type(allowance) is not dict or set(allowance) != set(ALLOWANCE):
                    raise refuse(FORM, "Part V line 25", "Special allowance facts are incomplete.",
                                 "Give the acquisition date, property class and transitional election flags.")
                bonus = bonus_depreciation.allowance(tax_year, str(base - s179), **allowance)
            if a["passenger_automobile"]:
                cap = (CAPS[tax_year][bonus > 0] * bi / 100).quantize(CENTS, rounding=ROUND_HALF_UP)
                if s179 > cap:
                    raise refuse(FORM, "Part V column (i)", "Section 179 exceeds the passenger automobile limit for the year.",
                                 f"Limit the section 179 deduction to {cap:.2f} (Publication 946, chapter 5, line 9).")
                bonus = min(bonus, cap - s179)   # Publication 946 lines 10-11 and 16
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
        if a["passenger_automobile"] and cap is not None:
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
            "line29": f"{line29:.2f}",
            "source": (f"Instructions for Form 4562 ({tax_year}) Part V; Rev. Proc. 2025-16" if tax_year == 2025
                       else "Instructions for Form 4562 (2024) Part V; Rev. Proc. 2024-13")}


# ---- later recovery years: listed property placed in service before 2025 ----
# Limit on depreciation (and section 179) for a passenger automobile in the 2025 tax year, by the year it was placed in service.
# Instructions for Form 4562 (2025), p.15-16, Tables 1-4, "4 or more" tax years in service unless noted. Read from the rendered pages
# (i4562--2025.pdf), not from the interleaved text extraction.
LIMIT_2025_TABLE2 = {2018: Decimal("5760"), 2019: Decimal("5760"), 2020: Decimal("5760"), 2021: Decimal("5860"),
                     2022: Decimal("6460"),
                     2023: Decimal("11700"),   # third tax year in service in 2025 (Table 2, "3")
                     2024: Decimal("19800")}   # second tax year in service in 2025 (Table 2, "2")
# 2024 tax year, passenger automobiles placed in service 2018-2023 (Instructions for Form 4562
# (2024), Table 2, read from i4562--2024.pdf page 14): second-or-later year limits by the year
# placed in service.  2023-placed autos are in their second tax year in 2024 ($19,500) and 2022-placed
# autos in their third ($10,800; Table 2 lists "3 $10,800" and "4 or more $6,460" for 2022, rechecked
# against i4562--2024.pdf page 14 on 2026-12-24).
LIMIT_2024_TABLE2 = {2018: Decimal("5760"), 2019: Decimal("5760"), 2020: Decimal("5760"), 2021: Decimal("5860"),
                     2022: Decimal("10800"), 2023: Decimal("19500")}
LIMIT_2025_TABLE3 = {**{y: Decimal("1675") for y in (2004, 2005)}, **{y: Decimal("1775") for y in range(2006, 2012)},
                     **{y: Decimal("1875") for y in range(2012, 2018)}}            # autos placed in service 2004-2017
LIMIT_2025_TABLE4 = {**{y: Decimal("1875") for y in (2004, 2005, 2006, 2007, 2008)}, 2009: Decimal("1775"),
                     **{y: Decimal("1875") for y in (2010, 2011, 2012)}, **{y: Decimal("1975") for y in (2013, 2014, 2015)},
                     2016: Decimal("2075"), 2017: Decimal("2075")}                   # trucks and vans placed in service 2004-2017
SECTION_A_LATER = ("description", "placed_in_service", "business_investment_pct", "original_business_pct",
                   "qualified_business_pct", "cost", "depreciable_basis", "prior_allowed", "passenger_automobile",
                   "truck_or_van", "recovery_years", "convention", "method")


def passenger_limit(tax_year, placed_year, truck_or_van):
    """The tax_year limit (100% business use) for a passenger automobile placed in service earlier.

    Table 3 and Table 4 limits are the same in the 2024 and 2025 instructions; Table 2 changes
    each year because it lists the limit for the number of years in service.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(FORM, "Part V column (h)", "Passenger automobile limits are built for 2024 and 2025 only.",
                     "Use the Form 4562 instructions for the other year.")
    if placed_year >= 2018:
        table = LIMIT_2025_TABLE2 if tax_year == 2025 else LIMIT_2024_TABLE2
    elif truck_or_van:
        table = LIMIT_2025_TABLE4
    else:
        table = LIMIT_2025_TABLE3
    if placed_year not in table:
        raise refuse(FORM, "Part V column (h)", f"No {tax_year} passenger automobile limit is built for property placed in service in {placed_year}.",
                     "Use the Table 1-4 limits in the instructions and Publication 463 by hand.")
    return table[placed_year]


def passenger_limit_2025(placed_year, truck_or_van):
    """The 2025 limit (100% business use) for a passenger automobile placed in service in 2004-2024."""
    return passenger_limit(2025, placed_year, truck_or_van)


def section_a_later(assets, *, tax_year=2025) -> dict:
    """Lines 26-29 column (h) for listed property placed in service in 2004 through tax_year-1
    (second or later recovery year).  Supports 2024 and 2025."""
    from taxora import macrs

    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(FORM, "Part V Section A", "Listed property later-year rules are built for 2024 and 2025 only.",
                     "Use the Form 4562 instructions for the other year.")
    if type(assets) is not list or not assets:
        raise refuse(FORM, "Part V Section A", "No listed property was given.", "List each item of listed property.")
    rows26, rows27 = [], []
    for a in assets:
        if type(a) is not dict or set(a) != set(SECTION_A_LATER):
            raise refuse(FORM, "Part V Section A", "A listed property row has missing or unknown fields.",
                         "Give exactly the later-year Section A fields.")
        date = a["placed_in_service"]
        if type(date) is not str or len(date) != 10 or not date[:4].isdigit() or not 2004 <= int(date[:4]) <= tax_year - 1:
            raise refuse(FORM, "Part V column (b)", f"Only property placed in service from 2004 through {tax_year - 1} is built here.",
                         f"Use section_a for {tax_year} property; figure older property by hand.")
        year = int(date[:4])
        n = tax_year - year + 1
        bi = _dec(a["business_investment_pct"], "Part V column (c)")
        orig = _dec(a["original_business_pct"], "Original business/investment use")
        q = _dec(a["qualified_business_pct"], "Part V qualified business use")
        if bi > 100 or q > bi:
            raise refuse(FORM, "Part V column (c)", "Use percentages are out of range.",
                         "Qualified business use is part of business/investment use, at most 100%.")
        if bi != orig:
            raise refuse(FORM, "Part V column (c)", "The business/investment use percentage changed since the year placed in service.",
                         "Figure the changed-use deduction by hand (Publication 946).")
        if type(a["passenger_automobile"]) is not bool or type(a["truck_or_van"]) is not bool:
            raise refuse(FORM, "Part V column (a)", "Say whether this is a passenger automobile and whether it is a truck or van.",
                         "Answer true or false.")
        method = a["method"]
        if method not in ("MACRS", "ADS"):
            raise refuse(FORM, "Part V column (g)", "Method must be MACRS (used more than 50% in a qualified business use in the "
                         "first year) or ADS (50% or less).", "Use the method from the year placed in service.")
        if method == "MACRS" and q <= 50:
            raise refuse(FORM, "Part V line 27", "Qualified business use fell to 50% or less after accelerated depreciation.",
                         "Recapture the excess depreciation (Form 4797) and recompute under ADS by hand.")
        conv, period = a["convention"], a["recovery_years"]
        if conv not in ADS_FRACTION or type(period) is not int:
            raise refuse(FORM, "Part V column (g)", "Convention must be half_year or mid_quarter_q1-q4, with a whole recovery period.",
                         "Use the line 19 convention that applied in the year placed in service.")
        cost = _dec(a["cost"], "Part V column (d)")
        base = (cost * bi / 100).quantize(CENTS, rounding=ROUND_HALF_UP)
        e = _dec(a["depreciable_basis"], "Part V column (e)")
        prior = _dec(a["prior_allowed"], "Depreciation allowed or allowable in earlier years")
        if e > base or prior > base:
            raise refuse(FORM, "Part V column (e)", "Basis or earlier depreciation exceeds the business/investment basis.",
                         "Check column (e) and the earlier years' deductions.")
        unrecovered = base - prior
        if method == "MACRS":
            try:
                table = macrs.rates(period, conv)
            except macrs.MacrsError:
                raise refuse(FORM, "Part V column (f)", "Unsupported recovery period.", "Use 3, 5, 7, 10, 15 or 20 years.") from None
            rate = table[n - 1] if n <= len(table) else Decimal(0)
            label = "200 DB" if period <= 10 else "150 DB"
        else:
            first = ADS_FRACTION[conv]
            parts = [first] + [Decimal(1)] * (period - 1) + [Decimal(1) - first]
            rate = (parts[n - 1] / period) if n <= len(parts) else Decimal(0)
            label = "S/L"
        h = (e * rate).quantize(CENTS, rounding=ROUND_HALF_UP)
        if a["passenger_automobile"]:
            cap = (passenger_limit(tax_year, year, a["truck_or_van"]) * bi / 100).quantize(CENTS, rounding=ROUND_HALF_UP)
            if rate == 0:                        # recovery period over: unrecovered basis continues at the limit
                h = min(unrecovered, cap)
            else:
                h = min(h, cap)
        h = min(h, unrecovered)
        row = {"a": a["description"], "b": date, "c": f"{bi:.2f}%", "d": f"{cost:.2f}", "e": f"{e:.2f}",
               "f": f"{period} yrs", "g": f"{label}-{'HY' if conv == 'half_year' else 'MQ'}", "h": f"{h:.2f}"}
        if q > 50:
            row["i"] = "0.00"
            rows26.append(row)
        else:
            rows27.append(row)
    line28 = sum(Decimal(r["h"]) for r in rows26 + rows27)
    return {"line25": "0.00", "line26": rows26, "line27": rows27, "line28": f"{line28:.2f}", "line29": "0.00",
            "source": (f"Instructions for Form 4562 ({tax_year}) Part V column (h) and Tables 1-4"
                       + (" (pages 15-16)" if tax_year == 2025 else " (page 14)"))}


def part_v_for_return(listed, tax_year=2025):
    """Form 4562 Part V Section A for a return: line 28 goes to line 21 (2025
    Form 4562, line 21: "Listed property. Enter amount from line 28") and line 29 to line 7 (Part I). Line 2
    includes "the cost of ... Any listed property from Part V" (i4562 (2025), line 2), read here as the
    business-use cost (column (d) x column (c)) of the 2025 listed property used more than 50% in a
    qualified business use, the only listed property that can take section 179."""
    first_key = f"placed_{tax_year}"
    if type(listed) is not dict or not listed or set(listed) - {first_key, "placed_earlier"}:
        raise refuse("Form 4562", "Part V", f"listed_property takes {first_key} and/or placed_earlier rows.",
                     f"Give the Section A rows under {first_key} (first year) and placed_earlier.")
    out = {"21": Decimal("0.00"), "29": Decimal("0.00"), "section179_cost": Decimal("0.00")}
    if first_key in listed:
        first = section_a(listed[first_key], tax_year=tax_year)
        out[first_key] = first
        out["21"] += Decimal(first["line28"])
        out["29"] = Decimal(first["line29"])
        out["section179_cost"] = sum(
            ((Decimal(str(a["cost"])) * Decimal(str(a["business_investment_pct"])) / 100).quantize(Decimal("0.01"))
             for a in listed[first_key] if Decimal(str(a["qualified_business_pct"])) > 50), Decimal("0.00"))
    if "placed_earlier" in listed:
        later = section_a_later(listed["placed_earlier"], tax_year=tax_year)
        out["placed_earlier"] = later
        out["21"] += Decimal(later["line28"])
    return out
