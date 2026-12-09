"""2025 Form 4562 Part V listed-property use and depreciation workpaper.

Transcribed from the printed 2025 Form 4562,
https://www.irs.gov/pub/irs-prior/f4562--2025.pdf (sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a),
extracted with pdftotext. Exact decimal arithmetic. Review-only.

Column (h) is computed for post-1986 property with reviewed GDS half-year inputs.
Reviewer-calculated bonus and Section 179 amounts reduce basis and route to their
printed Form 4562 lines. Passenger-automobile limits, listed-property recapture,
Section C exceptions, and Part VI amortization remain explicitly unsupported.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make, refuse
from taxora import macrs
from taxora.money import money
from taxora.source_registry import require_verified

FORM = "Form 4562"
_FORM_SOURCE = require_verified("f4562", 2025)
_INSTRUCTIONS = require_verified("i4562", 2025)
SOURCE_EVIDENCE = {
    "form4562": {"url": _FORM_SOURCE.url, "sha256": _FORM_SOURCE.sha256},
    "instructions": {"url": _INSTRUCTIONS.url, "sha256": _INSTRUCTIONS.sha256},
    **macrs.SOURCE_EVIDENCE,
}
CENT = Decimal("0.01")


def _block(line, message, fix):
    raise DiagnosticError(make("blocker", FORM, line, message, fix))


def _calculated_row(r, position):
    required = {"business_use_pct", "qualified_business_use_pct", "cost_basis",
                "section_179", "bonus", "recovery_years", "convention",
                "recovery_year", "property_kind", "passenger_automobile",
                "no_recapture_required", "placed_in_service_date",
                "half_year_convention_confirmed"}
    if not isinstance(r, dict) or set(r) != required:
        _block(f"Part V row {position}", "Calculated listed-property rows require the exact reviewed property and depreciation fields.",
               "Provide use percentages, basis, elections, recovery period/year, convention and property classification.")
    try:
        pct = _percent(r["qualified_business_use_pct"], f"Part V row {position} qualified business use")
        business_pct = _percent(r["business_use_pct"], f"Part V row {position} business use")
        basis = money(r["cost_basis"])
        section179 = money(r["section_179"])
        bonus = money(r["bonus"])
    except (ValueError, TypeError, ArithmeticError):
        _block(f"Part V row {position}", "Invalid listed-property amount or percentage.",
               "Enter finite percentages and dollar amounts with at most two decimal places.")
    if basis < 0 or section179 < 0 or bonus < 0:
        _block(f"Part V row {position} column (e)", "Listed-property basis and elections are inconsistent.",
               "Reconcile cost, Section 179 and bonus amounts to the reviewed basis.")
    if type(r["recovery_years"]) is not int or type(r["recovery_year"]) is not int:
        _block(f"Part V row {position} column (f)", "Recovery period and recovery year must be whole numbers.",
               "Enter the reviewed MACRS class and current recovery year.")
    if r["convention"] != "half_year":
        _block(f"Part V row {position} column (g)", "Only the reviewed half-year GDS convention is supported for calculated listed property.",
               "Use an independently reviewed half-year asset or complete the required convention workpaper.")
    if type(r["half_year_convention_confirmed"]) is not bool or not r["half_year_convention_confirmed"]:
        _block(f"Part V row {position} column (g)", "A reviewed determination that the half-year convention applies is required.",
               "Complete the applicable mid-quarter convention test before computing depreciation.")
    if r["property_kind"] not in ("vehicle", "computer", "other") or type(r["passenger_automobile"]) is not bool:
        _block(f"Part V row {position}", "Listed-property classification is invalid.",
               "Select vehicle, computer, or other property and explicitly identify passenger automobiles.")
    if r["passenger_automobile"]:
        _block(f"Part V row {position}", "Passenger-automobile depreciation limits are not computed.",
               "Complete the applicable Form 4562 automobile limitation table before using this calculation.")
    if type(r["no_recapture_required"]) is not bool:
        _block(f"Part V row {position}", "Listed-property recapture review must be an explicit yes/no value.",
               "Complete the prior-use recapture review before computing Form 4562 Part V depreciation.")
    try:
        placed_in_service = date.fromisoformat(r["placed_in_service_date"])
    except (TypeError, ValueError):
        _block(f"Part V row {position} column (b)", "Placed-in-service date is invalid.",
               "Enter the reviewed date in YYYY-MM-DD form.")
    if placed_in_service > date(2025, 12, 31):
        _block(f"Part V row {position} column (b)", "Placed-in-service date is after the 2025 tax year.",
               "Enter the date the property was ready and available for use during or before 2025.")
    if placed_in_service.year < 1987:
        _block(f"Part V row {position} column (f)", "Pre-1987 listed-property depreciation methods are not supported.",
               "Provide the applicable ACRS depreciation workpaper.")
    expected_recovery_year = 2025 - placed_in_service.year + 1
    if r["recovery_year"] != expected_recovery_year:
        _block(f"Part V row {position} column (h)", "Recovery year does not match the placed-in-service year and 2025 tax year.",
               "Reconcile the asset's placed-in-service date and depreciation history.")
    if expected_recovery_year > 1 and not r["no_recapture_required"]:
        _block(f"Part V row {position}", "A reviewed determination that listed-property recapture is not required is needed.",
               "Complete the prior-use recapture review before computing Form 4562 Part V depreciation.")
    if (section179 or bonus) and placed_in_service.year != 2025:
        _block(f"Part V row {position}", "Current-year Section 179 and special depreciation amounts require property placed in service during 2025.",
               "Reconcile line 25 and column (i) to property placed in service in 2025.")
    if r["property_kind"] == "computer" and placed_in_service.year >= 2018:
        _block(f"Part V row {position} column (a)", "Computers placed in service after 2017 are not listed property for this Form 4562 Part V calculation.",
               "Report post-2017 computer depreciation through the applicable Form 4562 section instead.")
    if section179 + bonus > (basis * business_pct / Decimal(100)):
        _block(f"Part V row {position} column (e)", "Section 179 and bonus exceed business-use basis.",
               "Reconcile the reviewed elections to the business-use basis.")
    if pct <= 50 and (section179 or bonus):
        _block(f"Part V row {position}", "Listed property used 50% or less in qualified business use cannot claim Section 179 or special depreciation allowance.",
               "Reconcile the use classification and remove disallowed Section 179/bonus amounts.")
    if r["recovery_years"] not in (3, 5, 7, 10, 15, 20):
        _block(f"Part V row {position} column (f)", "Unsupported GDS recovery period.",
               "Use a supported 3, 5, 7, 10, 15 or 20-year recovery period.")
    if r["recovery_year"] < 1:
        _block(f"Part V row {position} column (h)", "Recovery year must be positive.",
               "Enter the current recovery year from the asset's depreciation history.")
    depreciable_basis = (basis * business_pct / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP) - section179 - bonus
    if pct <= 50:
        if r["property_kind"] not in ("computer", "vehicle"):
            _block(f"Part V row {position} column (f)", "ADS recovery periods for this listed-property class are not supported.",
                   "Provide a reviewed ADS computation for this property class.")
        if r["recovery_years"] != 5:
            _block(f"Part V row {position} column (f)", "The supported listed-property ADS class is five-year property only.",
                   "Provide the reviewed five-year ADS schedule for this property.")
        ads_first = (depreciable_basis * Decimal("0.10")).quantize(CENT, rounding=ROUND_HALF_UP)
        ads_regular = (depreciable_basis * Decimal("0.20")).quantize(CENT, rounding=ROUND_HALF_UP)
        if r["recovery_year"] > 6:
            amount = Decimal("0.00")
        elif r["recovery_year"] == 1:
            amount = ads_first
        elif r["recovery_year"] == 6:
            amount = depreciable_basis - ads_first - ads_regular * 4
        else:
            amount = ads_regular
        method = "ADS straight-line"
        classification = "27"
    else:
        try:
            schedule = macrs.schedule(depreciable_basis, r["recovery_years"], r["convention"])
        except DiagnosticError:
            _block(f"Part V row {position} column (h)", "Unable to compute the reviewed MACRS schedule.",
                   "Correct the recovery period or convention using the current Form 4562 instructions.")
        amount = next((row["amount"] for row in schedule
                       if row["recovery_year"] == r["recovery_year"]), Decimal("0.00"))
        method = "GDS MACRS"
        classification = "26"
    return {"classification": classification, "basis": basis, "business_use_pct": business_pct,
            "qualified_business_use_pct": pct, "line_h": amount, "line_i": section179,
            "line25_bonus": bonus, "method": method, "recovery_year": r["recovery_year"]}


def _miles(v, label):
    try:
        d = Decimal(str(v))
    except Exception:
        raise refuse(FORM, label, f"{label} is not a number.", "Enter the miles as a whole number.")
    if not d.is_finite() or d != d.to_integral_value():
        raise refuse(FORM, label, f"{label} must be a finite whole-mile amount.",
                     "Enter the miles as a finite whole number.")
    if d < 0:
        raise refuse(FORM, label, f"{label} is negative.", "Enter miles as zero or a positive number.")
    return d


def _amount(v, label):
    try:
        d = money(v)
    except (TypeError, ValueError):
        raise refuse(FORM, label, f"{label} is not a valid dollar amount.",
                     "Enter a finite dollar amount with no more than two decimal places.")
    if d < 0:
        raise refuse(FORM, label, f"{label} is negative.", "Enter a nonnegative dollar amount.")
    return d


def _percent(value, label):
    try:
        result = Decimal(str(value))
    except Exception:
        _block(label, "Listed-property percentage is invalid.",
               "Enter a finite percentage from zero through 100.")
    if not result.is_finite() or result < 0 or result > 100:
        _block(label, "Listed-property percentage must be between zero and 100.",
               "Enter a finite percentage from zero through 100.")
    return result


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
    """Compute listed-property rows or retain the explicitly legacy reviewed totals."""
    if not isinstance(rows, list):
        _block("Part V rows", "Listed-property rows must be provided as a list.",
               "Provide a list of reviewed listed-property records.")
    line28 = Decimal(0)
    line29 = Decimal(0)
    line25 = Decimal(0)
    line26_h = Decimal(0)
    line27_h = Decimal(0)
    line26_basis = Decimal(0)
    line27_basis = Decimal(0)
    classified = []
    calculated_assets = []
    for position, r in enumerate(rows, start=1):
        if isinstance(r, dict) and "business_use_pct" in r:
            asset = _calculated_row(r, position)
            pct = asset["qualified_business_use_pct"]
            basis = asset["basis"]
            h = asset["line_h"]
            i = asset["line_i"]
            bonus = asset["line25_bonus"]
            line25 += bonus
            calculated_assets.append({
                "classification": asset["classification"], "line_h": f"{h:.2f}",
                f"line{asset['classification']}_h": f"{h:.2f}",
                "line25_bonus": f"{bonus:.2f}", "line_i": f"{i:.2f}", "method": asset["method"],
                "recovery_year": asset["recovery_year"],
            })
        else:
            if isinstance(r, dict) and set(r) not in (
                    {"pct", "h", "i"}, {"pct", "h", "i", "basis"}):
                _block(f"Part V row {position}", "Legacy listed-property row contains missing or unsupported fields.",
                       "Use the calculated row inputs or the exact legacy reviewed row fields pct, h, i, and basis.")
            pct = _percent(r["pct"], f"Part V row {position} column (c)")
            basis = _amount(r.get("basis", "0.00"), "Part V column (e)")
            h = _amount(r["h"], "Part V column (h)")
            i = _amount(r["i"], "Part V column (i)")
            bonus = Decimal(0)
            calculated_assets.append({"classification": "26" if pct > 50 else "27",
                                      "line_h": f"{h:.2f}", "line25_bonus": "0.00", "line_i": f"{i:.2f}",
                                      "method": "reviewer-supplied legacy amount"})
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
        "line25": f"{line25:.2f}",
        "line28": f"{line28 + line25:.2f}",
        "line29": f"{line29:.2f}",
        "line26_h": f"{line26_h:.2f}",
        "line27_h": f"{line27_h:.2f}",
        "line26_i": f"{line29:.2f}",
        "line26_basis": f"{line26_basis:.2f}",
        "line27_basis": f"{line27_basis:.2f}",
        "basis_total": f"{line26_basis + line27_basis:.2f}",
        "classified": classified,
        "assets": calculated_assets,
        "source_evidence": SOURCE_EVIDENCE,
    }

def review_record(record):
    """Validate and calculate a reviewed Form 4562 Part V record."""
    if not isinstance(record, dict) or set(record) not in (
            {"vehicle", "rows"}, {"vehicle", "rows", "tax_year"}):
        raise ValueError("Form 4562 listed-property review requires vehicle and rows fields.")
    if record.get("tax_year", 2025) != 2025:
        _block("tax year", "Only 2025 listed-property rules are supported.",
               "Select tax year 2025 or complete a source review for the requested year.")
    vehicle, rows = record["vehicle"], record["rows"]
    if not isinstance(vehicle, dict) or not isinstance(rows, list):
        raise ValueError("Form 4562 listed-property review fields have invalid types.")
    return {"tax_year": 2025, "vehicle": vehicle_mileage(**vehicle),
            "part_v_totals": part_v_totals(rows), "source_evidence": SOURCE_EVIDENCE}
