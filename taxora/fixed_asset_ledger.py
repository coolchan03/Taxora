"""Reviewed fixed-asset ledger workpaper for tax year 2025: Form 4562 and Form 4797 line candidates.

Scope: one reviewed asset inventory with dates, cost, business use, recovery period, convention,
section 179 and special allowance basis reductions, prior depreciation, book depreciation
entered by the reviewer, and dispositions. Tax depreciation uses the existing MACRS engine
(`taxora.macrs`, Publication 946 Tables A-1 to A-5). Disposition recapture uses the existing
Form 4797 Part III engine (`taxora.form4797_part3`).

Rules used:
- 2025 Instructions for Form 4562, Part III column (g), Step 3: for property disposed of during
  the tax year, multiply the recovery-year deduction by 0.5 (half-year convention) or by 0.125,
  0.375, 0.625 or 0.875 for a disposition in the 1st, 2nd, 3rd or 4th quarter (mid-quarter
  convention). Same-year placed-and-disposed property is refused here (no depreciation under
  the mid-quarter convention; the half-year treatment is not figured by this ledger).
- 2025 Instructions for Form 4797, line 22: depreciation allowed or allowable includes the
  section 179 deduction and the special depreciation allowance. `prior_depreciation` is the
  total allowed before the tax year, so enter those prior-year amounts there.
- Form 4797 Part III line 31 goes to line 13 (ordinary recapture) and line 32 goes to line 6
  (section 1231 gain other than casualty or theft), as in `taxora.form4797` and
  `taxora.form4797_part3`. Disposal losses and property held one year or less are computed
  for review but not routed to lines 6 or 13.

Not built and refused or left to the reviewer: other tax years, ADS, mid-month real property,
listed-property annual limits, section 179 Part I limitation and business-income limit, section
280F recapture, dispositions with less than 100% business use, and state schedules.
"""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora import macrs, provisional_2026
from taxora.diagnostics import refuse
from taxora.form4797_part3 import DETAIL as PART3_DETAIL
from taxora.form4797_part3 import calculate as part3_calculate
from taxora.individual_payroll import digest
from taxora.money import money

SCHEMA = "taxora/fixed-asset-ledger/1"
RESULT_SCHEMA = "taxora/fixed-asset-ledger-result/1"
TAX_YEARS = (2025, 2026)  # 2026 uses the 2025 Form 4562/4797 rules as a PROVISIONAL placeholder
CLASSES = (3, 5, 7, 10, 15, 20)
CENT = Decimal("0.01")
SOURCE = "2025 Form 4562 instructions (Part III column (g) Step 3); 2025 Form 4797 instructions; taxora.macrs (Pub. 946 Tables A-1 to A-5)"
_FORM = "Fixed-asset ledger"

_CONVENTIONS = {
    "HY": "half_year", "half_year": "half_year",
    "Q1": "mid_quarter_q1", "Q2": "mid_quarter_q2", "Q3": "mid_quarter_q3", "Q4": "mid_quarter_q4",
    "mid_quarter_q1": "mid_quarter_q1", "mid_quarter_q2": "mid_quarter_q2",
    "mid_quarter_q3": "mid_quarter_q3", "mid_quarter_q4": "mid_quarter_q4",
}
_DISPOSAL_FRACTION = {
    "half_year": Decimal("0.5"),
    "mid_quarter_q1": Decimal("0.125"),
    "mid_quarter_q2": Decimal("0.375"),
    "mid_quarter_q3": Decimal("0.625"),
    "mid_quarter_q4": Decimal("0.875"),
}
_KEYS = {
    "asset_id", "description", "activity", "placed_in_service", "cost", "business_use_percent",
    "recovery_years", "convention", "method", "section_179", "special_allowance",
    "prior_depreciation", "book_depreciation", "disposed", "proceeds", "expense_of_sale",
    "recapture_section", "detail", "reviewed",
}
_NOT_BUILT = (
    "ADS", "mid-month real property", "listed-property annual limits", "section 179 Part I limitation",
    "section 280F recapture", "dispositions with less than 100% business use", "state schedules",
)
_ASSET_ID = re.compile(r"[A-Za-z0-9_.:-]{1,160}")


def _fmt(value: Decimal) -> str:
    return f"{value.quantize(CENT):.2f}"


def _date(value, line, label):
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, str):
        try:
            return datetime.date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise refuse(_FORM, line, f"{label} must be a date like 2025-03-15.", f"Enter {label.lower()} as YYYY-MM-DD.")


def _amount(value, line, label, *, required=False):
    if value is None or value == "":
        if required:
            raise refuse(_FORM, line, f"{label} is required.", f"Enter {label.lower()}.")
        return Decimal("0.00")
    if isinstance(value, Decimal):
        value = str(value)
    try:
        amount = money(value)
    except ValueError:
        raise refuse(_FORM, line, f"{label} must be an amount with at most two decimals.",
                     f"Enter {label.lower()} as a number such as 1200.50.") from None
    if amount < 0:
        raise refuse(_FORM, line, f"{label} cannot be negative.", f"Enter {label.lower()} as zero or a positive amount.")
    return amount


def calculate_asset(raw, *, tax_year=2025, index=1):
    """One fixed-asset ledger row: tax depreciation, basis records and any Form 4797 route."""
    if type(tax_year) is not int or tax_year not in TAX_YEARS:
        raise refuse(_FORM, "Tax year", "The fixed-asset ledger is built for 2025; 2026 is provisional with the 2025 rules.",
                     "Use tax_year 2025 or 2026.")
    if type(raw) is not dict:
        raise refuse(_FORM, "Row", "Each ledger asset must be a mapping of fields.",
                     "Pass each asset as a dictionary with the ledger field names.")
    unknown = sorted(set(raw) - _KEYS)
    if unknown:
        raise refuse(_FORM, "Fields", f"Unknown field {unknown[0]!r}.",
                     "Remove the field or use one of the ledger field names.")
    asset_id = raw.get("asset_id") or f"ASSET-{index}"
    if type(asset_id) is not str or not _ASSET_ID.fullmatch(asset_id):
        raise refuse(_FORM, "Asset ID", "Use 1 to 160 letters, digits, underscore, period, colon or hyphen.",
                     "Enter an asset identifier such as ASSET-1.")
    description = raw.get("description")
    if type(description) is not str or not 0 < len(description.strip()) <= 200:
        raise refuse(_FORM, "Description", "Enter a description of 1 to 200 characters.",
                     "Enter a short description of the asset.")
    description = description.strip()
    activity = raw.get("activity") or ""
    if type(activity) is not str or len(activity) > 120:
        raise refuse(_FORM, "Activity", "Enter an activity name of 120 characters or fewer.",
                     "Shorten the business or activity name.")
    activity = activity.strip()

    if raw.get("placed_in_service") in (None, ""):
        raise refuse(_FORM, "Date placed in service", "Enter the date the asset was placed in service.",
                     "Enter the placed-in-service date as YYYY-MM-DD.")
    placed = _date(raw["placed_in_service"], "Date placed in service", "Date placed in service")
    if placed.year < 1987:
        raise refuse("Form 4562", "Line 16", "MACRS tables start with 1987.",
                     "Enter property placed in service before 1987 on Form 4562 line 16.")
    cost = _amount(raw.get("cost"), "Cost", "Cost", required=True)
    if cost <= 0:
        raise refuse(_FORM, "Cost", "Cost must be more than zero.", "Enter the cost or other basis of the asset.")

    percent = raw.get("business_use_percent", 100)
    if type(percent) is not int or not 1 <= percent <= 100:
        raise refuse(_FORM, "Business use", "Business-use percent must be a whole number from 1 to 100.",
                     "Enter the business-use percentage from 1 to 100.")
    years = raw.get("recovery_years")
    if type(years) is not int or years not in CLASSES:
        raise refuse(_FORM, "Recovery period", "Use a recovery period of 3, 5, 7, 10, 15 or 20 years.",
                     "Choose one of the supported MACRS recovery periods.")
    convention = raw.get("convention")
    if convention not in _CONVENTIONS:
        raise refuse(_FORM, "Convention", "Use HY (half-year) or Q1, Q2, Q3 or Q4 (mid-quarter).",
                     "Choose the convention that applies to the property.")
    convention = _CONVENTIONS[convention]
    method = raw.get("method") or "GDS"
    if method == "ADS":
        raise refuse("Form 4562", "Line 20", "ADS is not built in this ledger.",
                     "Use the GDS MACRS tables, or complete Form 4562 line 20 on its screen.")
    if method != "GDS":
        raise refuse(_FORM, "Method", "Use GDS (MACRS) for this ledger.", "Set method to GDS or leave it blank.")

    section_179 = _amount(raw.get("section_179"), "Section 179", "Section 179 elected cost")
    special = _amount(raw.get("special_allowance"), "Special allowance", "Special depreciation allowance")
    prior_given = raw.get("prior_depreciation") not in (None, "")
    prior = _amount(raw.get("prior_depreciation"), "Prior depreciation", "Prior depreciation")
    book = None
    if raw.get("book_depreciation") not in (None, ""):
        book = _amount(raw.get("book_depreciation"), "Book depreciation", "Book depreciation")

    disposed = None
    if raw.get("disposed") not in (None, ""):
        disposed = _date(raw["disposed"], "Date disposed of", "Date disposed of")

    if disposed is None:
        if raw.get("proceeds") not in (None, "") or raw.get("expense_of_sale") not in (None, ""):
            raise refuse(_FORM, "Disposal", "Enter a sales price or expense of sale only with a disposal date.",
                         "Add the disposal date, or remove the sales price and expense of sale.")
        if raw.get("recapture_section") not in (None, ""):
            raise refuse(_FORM, "Recapture section", "Enter the recapture section only with a disposal date.",
                         "Add the disposal date, or remove the recapture section.")
        if raw.get("detail") not in (None, {}):
            raise refuse(_FORM, "Detail", "Sec. 1250 detail applies only to a disposal.",
                         "Remove detail for an asset that was not disposed of.")
        if raw.get("reviewed") not in (None, False):
            raise refuse(_FORM, "Disposal review", "The review flag applies only to a disposal.",
                         "Remove reviewed for an asset that was not disposed of.")
        if placed.year > tax_year:
            if prior or section_179 or special:
                raise refuse(_FORM, "Placed in service", "An asset placed in service after the tax year cannot have prior depreciation or basis reductions yet.",
                             "Clear the prior depreciation, section 179 and special allowance.")
        if placed.year < tax_year and prior_given and prior:
            pass
        if placed.year == tax_year and prior:
            raise refuse(_FORM, "Prior depreciation", "Prior-year depreciation does not apply to an asset placed in service this year.",
                         "Clear the prior depreciation, or correct the placed-in-service date.")

    business_cost = (cost * Decimal(percent) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
    if section_179 + special > business_cost:
        raise refuse("Form 4562", "Line 19 column (c)",
                     "Section 179 and the special allowance cannot be more than the business cost.",
                     "Lower the section 179 or special allowance, or correct the cost and business use.")
    basis = business_cost - section_179 - special
    if prior > business_cost:
        raise refuse(_FORM, "Prior depreciation", "Prior depreciation cannot be more than the business cost.",
                     "Correct the prior depreciation or the cost.")

    if disposed is not None:
        if placed.year == tax_year:
            raise refuse("Form 4562", "Line 17",
                         "A same-year placed-and-disposed asset is not figured in this ledger.",
                         "Complete Form 4562 line 17 and Form 4797 for this asset on their screens.")
        if disposed.year != tax_year:
            raise refuse("Form 4797", "Line 19(c)", f"The ledger figures disposals in {tax_year} only.",
                         f"Move this asset to the return for the year it was sold ({disposed.year}).")
        if disposed < placed:
            raise refuse(_FORM, "Date disposed of", "The disposal date cannot be before the placed-in-service date.",
                         "Correct the two dates.")
        if percent != 100:
            raise refuse("Form 4797", "Part III",
                         "A disposal with less than 100% business use is not figured here.",
                         "Allocate the business part of the sale on Form 4797 and enter it there.")
        if raw.get("proceeds") in (None, ""):
            raise refuse("Form 4797", "Line 20", "Enter the sales price for a disposed asset.",
                         "Enter the amount realized on the sale or exchange.")
        proceeds = _amount(raw.get("proceeds"), "Sales price", "Sales price", required=True)
        expense = _amount(raw.get("expense_of_sale"), "Expense of sale", "Expense of sale")
        recapture_section = raw.get("recapture_section")
        if recapture_section not in ("1245", "1250"):
            raise refuse("Form 4797", "Part III", "Choose recapture section 1245 or 1250 for a disposed asset.",
                         "Set recapture_section to 1245 or 1250.")
        detail = raw.get("detail") or {}
        if type(detail) is not dict:
            raise refuse("Form 4797", "Part III", "Section detail must be a mapping.",
                         "Pass the reviewed section 1250 detail fields.")
        if recapture_section == "1245" and detail:
            raise refuse("Form 4797", "Part III", "Section 1245 property has no Part III detail fields.",
                         "Remove detail for section 1245 property.")
        if recapture_section == "1250" and set(detail) != set(PART3_DETAIL["1250"]):
            raise refuse("Form 4797", "Line 26",
                         "Section 1250 detail needs straight_line, residential_rental, line_26a, applicable_percentage and line_26d.",
                         "Complete the reviewed section 1250 detail on Form 4797 Part III.")
        if raw.get("reviewed") is not True:
            raise refuse("Form 4797", "Review", "Review the disposal facts and mark the disposal reviewed.",
                         "Check the dates, cost, prior depreciation, sales price and section, then set reviewed to true.")
        if not prior_given:
            raise refuse("Form 4797", "Line 22",
                         "Enter the depreciation allowed in prior years to figure the disposal.",
                         "Enter prior_depreciation for the years before this tax year.")
    else:
        proceeds = expense = Decimal("0.00")
        recapture_section = ""
        detail = {}

    placed_year = placed.year
    current = Decimal("0.00")
    full = Decimal("0.00")
    if placed_year <= tax_year:
        recovery_year = tax_year - placed_year + 1
        rows = macrs.schedule(basis, years, convention)
        if 1 <= recovery_year <= len(rows):
            full = rows[recovery_year - 1]["amount"]
        if disposed is None:
            current = full
        else:
            fraction = _DISPOSAL_FRACTION[convention] if convention == "half_year" else \
                _DISPOSAL_FRACTION[f"mid_quarter_q{(disposed.month - 1) // 3 + 1}"]
            current = (full * fraction).quantize(CENT, rounding=ROUND_HALF_UP)

    if disposed is not None:
        accumulated = prior + current
        total_allowed = accumulated
    elif placed_year == tax_year:
        accumulated = prior + current + section_179 + special
        total_allowed = prior + current
    else:
        accumulated = prior + current
        total_allowed = prior + current
    adjusted_basis = business_cost - accumulated
    if adjusted_basis < 0:
        raise refuse(_FORM, "Accumulated depreciation",
                     "Accumulated depreciation is more than the business cost.",
                     "Check the prior depreciation, section 179 and special allowance.")

    disposition = None
    if disposed is not None:
        line20 = proceeds
        line21 = business_cost + expense
        line22 = total_allowed
        if line22 > line21:
            raise refuse("Form 4797", "Line 22",
                         "Depreciation allowed is more than the cost or other basis plus expense of sale.",
                         "Correct the prior depreciation, cost or expense of sale.")
        line23 = line21 - line22
        line24 = line20 - line23
        long_term = (disposed - placed).days > 365
        routed = False
        ordinary = section1231 = Decimal("0.00")
        reason = ""
        lines = {}
        if line24 > 0 and long_term:
            prop = {
                "property_id": asset_id, "description": description,
                "date_acquired": placed.isoformat(), "date_sold": disposed.isoformat(),
                "section": recapture_section, "casualty_or_theft": False,
                "line_20": _fmt(line20), "line_21": _fmt(line21), "line_22": _fmt(line22),
                "detail": dict(detail),
            }
            q = {"tax_year": tax_year, "filer": "individual", "properties": [prop], "part_iv": [],
                 "source_id": "fixed-asset-ledger", "reviewed": True}
            try:
                made = part3_calculate(q, digest(q))
            except ValueError as exc:
                raise refuse("Form 4797", "Part III", str(exc),
                             "Correct the disposal facts and try again.") from None
            ordinary = Decimal(made["form_4797_line_13"])
            section1231 = Decimal(made["form_4797_line_6"])
            lines = dict(made["properties"][0]["lines"])
            routed = True
        elif line24 <= 0:
            reason = "loss"
        else:
            reason = "held one year or less"
        disposition = {
            "date_sold": disposed.isoformat(), "proceeds": _fmt(line20), "expense_of_sale": _fmt(expense),
            "cost_plus_expense": _fmt(line21), "depreciation_allowed": _fmt(line22),
            "adjusted_basis": _fmt(line23), "gain_or_loss": _fmt(line24), "long_term": long_term,
            "recapture_section": recapture_section, "ordinary_recapture": _fmt(ordinary),
            "section_1231_gain": _fmt(section1231),
            "form_4797_line_13": _fmt(ordinary) if routed else None,
            "form_4797_line_6": _fmt(section1231) if routed else None,
            "routed": routed, "reason": reason, "lines": lines,
            "review_note": (("Report this gain on Form 4797." + (
                            " Section 1250 gain may also need the unrecaptured section 1250 amount on Schedule D line 19; that line is not routed here."
                            if recapture_section == "1250" else "")) if routed else
                            "Compute the loss or short-term gain on Form 4797 Part I or II; it is not put on lines 6 or 13 here."),
        }

    status = "disposed" if disposed is not None else ("not_placed" if placed_year > tax_year else "active")
    out = {
        "schema": SCHEMA, "tax_year": tax_year, "asset_id": asset_id, "description": description,
        "activity": activity, "placed_in_service": placed.isoformat(), "recovery_years": years,
        "convention": convention, "method": "GDS", "business_use_percent": percent,
        "cost": _fmt(cost), "business_cost": _fmt(business_cost), "section_179": _fmt(section_179),
        "special_allowance": _fmt(special), "macrs_basis": _fmt(basis), "prior_depreciation": _fmt(prior),
        "current_macrs": _fmt(current), "accumulated_depreciation": _fmt(accumulated),
        "adjusted_basis": _fmt(adjusted_basis), "book_depreciation": None if book is None else _fmt(book),
        "status": status, "disposition": disposition,
        "form_4562_candidates": {
            "line_14": _fmt(special) if placed_year == tax_year else "0.00",
            "line_17": _fmt(current) if placed_year < tax_year else "0.00",
        },
        "source": SOURCE,
    }
    if tax_year == 2026:
        out = provisional_2026.mark(out, "f4562", "f4797")
        out["rules_tax_year"] = 2025
    return out


def build_ledger(assets, *, tax_year=2025):
    """Build the ledger for an asset list and sum the Form 4562 line 14/17 and Form 4797 line 6/13 candidates."""
    if type(tax_year) is not int or tax_year not in TAX_YEARS:
        raise refuse(_FORM, "Tax year", "The fixed-asset ledger is built for 2025; 2026 is provisional with the 2025 rules.",
                     "Use tax_year 2025 or 2026.")
    if type(assets) not in (list, tuple) or not assets:
        raise refuse(_FORM, "Assets", "Add at least one asset to the ledger.",
                     "Enter at least one reviewed asset.")
    entries = [calculate_asset(a, tax_year=tax_year, index=i + 1) for i, a in enumerate(assets)]
    line6 = line13 = Decimal("0.00")
    totals = {k: Decimal("0.00") for k in (
        "current_macrs", "section_179", "special_allowance", "prior_depreciation",
        "accumulated_depreciation", "adjusted_basis")}
    proceeds = gain = ordinary = section1231 = Decimal("0.00")
    book = Decimal("0.00")
    book_seen = False
    for e in entries:
        for k in totals:
            totals[k] += Decimal(e[k])
        if e["book_depreciation"] is not None:
            book_seen = True
            book += Decimal(e["book_depreciation"])
        if e["disposition"]:
            d = e["disposition"]
            proceeds += Decimal(d["proceeds"])
            gain += Decimal(d["gain_or_loss"])
            ordinary += Decimal(d["ordinary_recapture"])
            section1231 += Decimal(d["section_1231_gain"])
            if d["routed"]:
                line13 += Decimal(d["form_4797_line_13"])
                line6 += Decimal(d["form_4797_line_6"])
    line14 = sum((Decimal(e["form_4562_candidates"]["line_14"]) for e in entries), Decimal("0.00"))
    line17 = sum((Decimal(e["form_4562_candidates"]["line_17"]) for e in entries), Decimal("0.00"))
    out_totals = {k: _fmt(v) for k, v in totals.items()}
    out_totals.update({
        "proceeds": _fmt(proceeds), "gain_or_loss": _fmt(gain), "ordinary_recapture": _fmt(ordinary),
        "section_1231_gain": _fmt(section1231),
        "book_depreciation": _fmt(book) if book_seen else None,
    })
    out = {
        "schema": RESULT_SCHEMA, "tax_year": tax_year, "assets": entries,
        "form_4562": {"line_14": _fmt(line14), "line_17": _fmt(line17)},
        "form_4797": {"line_6": _fmt(line6), "line_13": _fmt(line13)},
        "totals": out_totals, "not_built": list(_NOT_BUILT), "source": SOURCE,
    }
    if tax_year == 2026:
        out = provisional_2026.mark(out, "f4562", "f4797")
        out["rules_tax_year"] = 2025
    return out


__all__ = ["SCHEMA", "RESULT_SCHEMA", "TAX_YEARS", "CLASSES", "SOURCE", "build_ledger", "calculate_asset"]
