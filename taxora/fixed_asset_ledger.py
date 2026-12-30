"""Reviewed fixed-asset ledger workpaper for tax year 2025: Form 4562 and Form 4797 line candidates.

Scope: one reviewed asset inventory with dates, cost, business use, recovery period, convention,
section 179 and special allowance basis reductions, prior depreciation, book depreciation
entered by the reviewer, and dispositions. Tax depreciation uses the existing MACRS engine
(`taxora.macrs`, Publication 946 Tables A-1 to A-5), the Publication 946 ADS straight-line
method (Tables A-8 to A-12 for personal property), or the Publication 946 mid-month tables
for real property (Tables A-6, A-7a, A-13 and A-13a). Disposition recapture uses the existing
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

Section 179 Part I lines 1-13 are figured in `build_ledger` when section 179 is elected or a
prior-year carryover is entered.  The reviewer gives the reviewed total cost of section 179
property placed in service (`total_cost`) and the reviewed business income limitation
(`business_income`) in `section_179_inputs`; year-specific limits come from `taxora.section179`.
The elected section 179 cost still reduces each asset's basis; the Part I result reports the
deduction allowed for the year and the carryover (line 12 and line 13).  The 2026 provisional
path uses 2026 section 179 limits.

Listed property placed in service in 2025 (first recovery year) and in 2004-2024 (later
recovery years) is computed with `taxora.form4562_listed_property.section_a` and
`section_a_later`.  The asset gets an optional reviewed `listed_property` mapping with the
facts those modules need.  Listed-property annual limits are built for 2025 only; the 2026
provisional path refuses listed-property facts because the module's limits are keyed to the
placed-in-service year.  A later-year listed property whose reviewed prior method is MACRS and whose qualified business
use fell to 50% or less triggers section 280F(b)(2) recapture (Publication 946 (2025)
chapter 5 pages 56-57; 2025 Instructions for Form 4797 Part IV column (b)): the reviewed
`ads_recovery_years` gives the ADS straight-line depreciation that would have been allowable
before this year, the excess is reported in `listed_property_recapture` and
`form_4797_part_iv` (lines 33-35), and the current-year deduction is recomputed under ADS.
The recapture is other income, not Form 4797 line 6 or line 13.

Listed-property disposals in 2025 are now figured from the pinned official sources:
Publication 463 (2025) pages 34-35 (`Disposition of a Car`; `Car Used 50% or Less for
Business` on pages 30-32), Publication 946 (2025) chapter 4 page 39 and chapter 5 pages
56-57, the 2025 Instructions for Form 4562 Part V columns (h) and Tables 1-4, and the 2025
Instructions for Form 4797 Part III line 22 and Part IV column (b).  A reviewed disposal
needs `listed_property['method']` (MACRS or ADS), the same business/investment use
percentage as the placed-in-service year (a changed-year percentage is refused), property
placed in service in 2004-2024, and the usual disposal facts (`disposed`, `proceeds`,
`recapture_section` 1245, `reviewed: true`, `prior_depreciation` including any section 179
deduction and special allowance).  The year-of-disposition deduction is the full-year
column (h) amount multiplied by 0.5 (half-year) or 0.125, 0.375, 0.625 or 0.875 for a
first, second, third or fourth quarter disposition, then capped by the passenger automobile
limit for that placed-in-service year (the limit reduces, and does not increase, the
prorated amount) and by the remaining basis.  For MACRS property whose qualified business
use is 50% or less in the disposal year, prior excess depreciation is recaptured in Part IV
column (b) and the current-year deduction is the ADS straight-line amount; otherwise the
reviewed method's current-year amount is used.  Form 4797 Part III line 22 is the
accumulated depreciation less any Part IV excess-depreciation recapture, so the basis
increase from that recapture is not counted twice.  `prior_section_179` is refused for
listed property: include section 179 in `prior_depreciation`, where Part III recaptures it.

ADS: give a personal-property asset `method: "ADS"` and a reviewed `ads_recovery_years`
from Publication 946 Tables A-8 to A-12 (for example 5 or 12).  The ledger uses the
Publication 946 straight-line method (annual rate 1 / recovery period, prorated by the
half-year or mid-quarter convention, final year takes the remaining basis) so cent amounts
can differ slightly from the rounded percentages printed in those tables.  The GDS
`recovery_years` field stays the GDS property class when both are given.  A special
depreciation allowance is refused with ADS.

Mid-month real property: give `property_kind: "residential_rental"` or
`"nonresidential_real"`.  GDS uses 27.5 years (residential rental) or 39 years
(nonresidential real) and ADS uses 30 years or 40 years.  The ledger uses the published
Publication 946 mid-month first-year percentages (Tables A-6, A-7a, A-13 and A-13a) and the
middle-year rate, with the final recovery year taking the remaining basis.  The convention
is mid-month (half a month in the month placed in service or disposed of).  The recovery
period is taken from the property kind and method; a supplied `recovery_years` must agree
with it.  Section 179 and the special allowance are refused for real property here.

Section 179 recapture (2025 Instructions for Form 4797 Part IV column (a); Publication
946 chapter 2): when a reviewed prior-year `prior_section_179` asset (not listed property)
falls to 50% or less business use in the current year, Form 4797 Part IV column (a) line
33 is the section 179 deduction claimed; line 34 is the MACRS/ADS depreciation that would
have been allowable on that amount from the placed-in-service year through the current
year (the current year multiplied by the current business-use percentage); line 35 is
the excess and is reported as other income. The asset's basis is increased by the
recapture amount. A disposal uses the normal section 1245/1250 recapture instead: the
prior section 179 deduction stays in line 22 depreciation allowed and is recaptured in
Part III, so it must be included in `prior_depreciation` (Publication 946 chapter 2 says
not to use the Part IV section 179 recapture rule on a sale, exchange or other
disposition). For a disposed asset the ledger accepts `prior_section_179` when
`prior_depreciation` includes it, requires the same business-use percentage in the
placed-in-service year and the disposal year, and reports the section 179 part of the
Part III ordinary recapture in `disposition.section_179_recapture`. The reviewer gives
`prior_section_179`, optional `prior_special_allowance`, and
`original_business_use_percent` (default 100).

Partial-use disposals (Publication 544, Property Used Partly for Business or Rental):
the business part is reported on Form 4797 and the personal part is not reported here.
The business-use percentage allocates the cost, prior depreciation and current-year
depreciation. By default it also allocates total proceeds and expense of sale; the
reviewer may give explicit `business_proceeds` and `business_expense_of_sale` from the
property's fair-market-value allocation instead. A business loss is figured but is not
routed to Form 4797 lines 6 or 13.

State fixed-asset schedules: Pennsylvania (PA) is built for 2025 in
`taxora.state_fixed_assets` from the pinned 2025 PA-40 IN and PA-40 Schedule C
instructions. Request it with `state_schedules=("PA",)` on `build_ledger`.
`build_ledger` always returns a `state_schedules` list. The PA schedule disallows
federal bonus depreciation, computes straight-line PA depreciation when the PA basis
differs from the federal basis, and returns add-back/subtraction workpapers for PA
Schedule C-2. Other states remain in `not_built`; prior-year assets, listed property
and dispositions are refused for the PA schedule because the federal ledger does not
carry the prior PA basis or PA depreciation.
"""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora import macrs, provisional_2026, section179
from taxora.diagnostics import refuse
from taxora.form4562_listed_property import section_a as listed_section_a
from taxora.form4562_listed_property import passenger_limit as listed_passenger_limit
from taxora.form4562_listed_property import section_a_later as listed_section_a_later
from taxora.form4797_part3 import DETAIL as PART3_DETAIL
from taxora.form4797_part3 import calculate as part3_calculate
from taxora.individual_payroll import digest
from taxora.money import money

SCHEMA = "taxora/fixed-asset-ledger/1"
RESULT_SCHEMA = "taxora/fixed-asset-ledger-result/1"
TAX_YEARS = (2025, 2026)  # 2026 uses the 2025 Form 4562/4797 rules as a PROVISIONAL placeholder
CLASSES = (3, 5, 7, 10, 15, 20)
CENT = Decimal("0.01")
SOURCE = ("2025 Form 4562 instructions (Part I lines 1-13; Part III column (g) Step 3; Part V listed property); "
          "2025 Form 4797 instructions (Part IV section 179 and section 280F(b)(2) recapture); taxora.section179; "
          "taxora.form4562_listed_property; taxora.macrs (Pub. 946 Tables A-1 to A-5); Publication 463 (2025) "
          "pages 30-35 (listed property business-use test, recapture and disposition of a car); Publication 946 (2025) "
          "chapter 2 section 179 recapture, chapter 4 page 39 disposition convention, chapter 5 recapture of excess depreciation, straight-line ADS method "
          "(Tables A-8 to A-12), mid-month real property (Tables A-6, A-7a, A-13 and A-13a), and Publication 544 "
          "(2025) property used partly for business or rental")
PROPERTY_KINDS = ("personal", "residential_rental", "nonresidential_real")
_REAL_KIND_ALIASES = {"personal": "personal", "residential": "residential_rental",
                      "residential_rental": "residential_rental", "nonresidential": "nonresidential_real",
                      "nonresidential_real": "nonresidential_real"}
_REAL_PERIODS = {
    "residential_rental": {"GDS": Decimal("27.5"), "ADS": Decimal("30")},
    "nonresidential_real": {"GDS": Decimal("39"), "ADS": Decimal("40")},
}
# Publication 946 Tables A-8 to A-12 ADS recovery periods.  These are the periods
# printed in the half-year and mid-quarter straight-line tables.
ADS_PERIODS = tuple(Decimal(s) for s in (
    "2.5", "3", "3.5", "4", "5", "6", "6.5", "7", "7.5", "8", "8.5", "9", "9.5", "10", "10.5",
    "11", "11.5", "12", "12.5", "13", "13.5", "14", "15", "16", "16.5", "17", "18", "19", "20",
    "22", "24", "25", "26.5", "28", "30", "35", "40", "45", "50",
))
# Mid-month real-property rules.  First-year percentages are the printed Publication 946
# rates for months 1-12; the middle rate is the printed annual rate.  The last recovery
# year takes the remaining basis so the schedule sums to the depreciable basis exactly.
_MID_MONTH_RULES = {
    ("residential_rental", "GDS"): (Decimal("27.5"), Decimal("0.03636"), (
        "0.03485", "0.03182", "0.02879", "0.02576", "0.02273", "0.01970",
        "0.01667", "0.01364", "0.01061", "0.00758", "0.00455", "0.00152")),
    ("nonresidential_real", "GDS"): (Decimal("39"), Decimal("0.02564"), (
        "0.02461", "0.02247", "0.02033", "0.01819", "0.01605", "0.01391",
        "0.01177", "0.00963", "0.00749", "0.00535", "0.00321", "0.00107")),
    ("residential_rental", "ADS"): (Decimal("30"), Decimal("0.03333"), (
        "0.03204", "0.02926", "0.02649", "0.02371", "0.02093", "0.01815",
        "0.01528", "0.01250", "0.00972", "0.00694", "0.00417", "0.00139")),
    ("nonresidential_real", "ADS"): (Decimal("40"), Decimal("0.02500"), (
        "0.02396", "0.02188", "0.01979", "0.01771", "0.01563", "0.01354",
        "0.01146", "0.00938", "0.00729", "0.00521", "0.00313", "0.00104")),
}
_FORM = "Fixed-asset ledger"

_CONVENTIONS = {
    "HY": "half_year", "half_year": "half_year",
    "Q1": "mid_quarter_q1", "Q2": "mid_quarter_q2", "Q3": "mid_quarter_q3", "Q4": "mid_quarter_q4",
    "mid_quarter_q1": "mid_quarter_q1", "mid_quarter_q2": "mid_quarter_q2",
    "mid_quarter_q3": "mid_quarter_q3", "mid_quarter_q4": "mid_quarter_q4",
    "MM": "mid_month", "mid_month": "mid_month", "mid-month": "mid_month",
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
    "recapture_section", "detail", "reviewed", "listed_property", "property_kind", "ads_recovery_years",
    "prior_section_179", "prior_special_allowance", "original_business_use_percent",
    "business_proceeds", "business_expense_of_sale",
}
_LISTED_FIRST_KEYS = {"passenger_automobile", "qualified_business_pct", "special_allowance_facts"}
_LISTED_LATER_KEYS = {"passenger_automobile", "qualified_business_pct", "truck_or_van",
                      "original_business_pct", "method", "depreciable_basis", "ads_recovery_years"}
_SECTION_179_INPUT_KEYS = {"total_cost", "business_income", "carryover_in"}
_NOT_BUILT = ("state schedules for states other than PA",)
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


def _period_number(value, line, label):
    """Read a positive decimal recovery period (for example 27.5 or 12)."""
    if isinstance(value, bool) or type(value) not in (int, float, Decimal, str):
        raise refuse(_FORM, line, f"{label} must be a number such as 5 or 12.",
                     f"Enter {label.lower()} as a number.")
    text = str(value).strip()
    try:
        period = Decimal(text)
    except Exception:
        raise refuse(_FORM, line, f"{label} must be a number such as 5 or 12.",
                     f"Enter {label.lower()} as a number.") from None
    if not period.is_finite() or period <= 0:
        raise refuse(_FORM, line, f"{label} must be more than zero.",
                     f"Enter a positive {label.lower()}.")
    return period


def _period_text(period):
    if period == period.to_integral_value():
        return int(period)
    return float(period)


def _ads_period(value):
    period = _period_number(value, "ADS recovery period", "ADS recovery period")
    if period not in ADS_PERIODS:
        supported = ", ".join(str(p) for p in ADS_PERIODS)
        raise refuse("Form 4562", "Part III Section C line 20",
                     f"ADS recovery period {period} is not in Publication 946 Tables A-8 to A-12.",
                     f"Use a supported ADS recovery period such as 5, 7, 12 or 20 ({supported}).")
    return period


def _ads_personal_schedule(basis, period, convention):
    """Straight-line ADS schedule for personal property using the half-year or mid-quarter convention.

    Publication 946 (2025), Straight line method: annual rate 1 / recovery period.  The
    convention prorates the first and last years; the last row takes the rounding remainder.
    """
    if convention == "half_year":
        first_fraction = Decimal("0.5")
    else:
        quarter = int(convention.rsplit("q", 1)[1])
        first_fraction = {1: Decimal("0.875"), 2: Decimal("0.625"),
                          3: Decimal("0.375"), 4: Decimal("0.125")}[quarter]
    annual = basis / period
    rows = [(annual * first_fraction).quantize(CENT, rounding=ROUND_HALF_UP)]
    remaining = period - first_fraction
    while remaining > 0:
        used = Decimal("1") if remaining >= 1 else remaining
        rows.append((annual * used).quantize(CENT, rounding=ROUND_HALF_UP))
        remaining -= used
    rows[-1] += basis - sum(rows)
    return rows


def _mid_month_schedule(basis, kind, method, month):
    """Publication 946 mid-month schedule for residential rental or nonresidential real property."""
    period, middle_rate, first_rates = _MID_MONTH_RULES[(kind, method)]
    first_months = Decimal("12.5") - Decimal(month)
    first = (basis * Decimal(first_rates[month - 1])).quantize(CENT, rounding=ROUND_HALF_UP)
    remaining_months = period * 12 - first_months
    full_years = int(remaining_months // 12)
    annual = (basis * middle_rate).quantize(CENT, rounding=ROUND_HALF_UP)
    rows = [first] + [annual] * full_years
    rows.append(basis - sum(rows))
    return rows


def _num_text(value, line, label):
    if type(value) is bool or type(value) not in (str, int, Decimal):
        raise refuse("Form 4562", line, f"{label} must be a number or numeric string.",
                     f"Enter {label.lower()} as reviewed text such as 80.")
    return str(value)


def _listed_facts(value, *, first_year):
    if type(value) is not dict:
        raise refuse("Form 4562", "Part V", "Listed-property facts must be a mapping.",
                     "Give passenger_automobile and qualified_business_pct.")
    allowed = _LISTED_FIRST_KEYS if first_year else _LISTED_LATER_KEYS
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise refuse("Form 4562", "Part V", f"Unknown listed-property field {unknown[0]!r}.",
                     "Use only the reviewed listed-property fields for this asset.")
    for key in ("passenger_automobile", "qualified_business_pct"):
        if key not in value:
            raise refuse("Form 4562", "Part V", f"Listed-property field {key} is required.",
                         f"Enter the reviewed {key.replace('_', ' ')}.")
    if type(value["passenger_automobile"]) is not bool:
        raise refuse("Form 4562", "Part V column (a)", "passenger_automobile must be true or false.",
                     "Answer true or false.")
    facts = dict(value)
    facts["qualified_business_pct"] = _num_text(value["qualified_business_pct"], "Part V qualified business use",
                                                "Qualified business use percent")
    if first_year:
        if facts.get("special_allowance_facts") is not None and type(facts["special_allowance_facts"]) is not dict:
            raise refuse("Form 4562", "Part V line 25", "special_allowance_facts must be a mapping.",
                         "Give the acquisition date, property class and transitional election flags.")
    else:
        if facts.get("truck_or_van") is not None and type(facts["truck_or_van"]) is not bool:
            raise refuse("Form 4562", "Part V column (a)", "truck_or_van must be true or false.",
                         "Answer true or false.")
        if facts.get("original_business_pct") is not None:
            facts["original_business_pct"] = _num_text(facts["original_business_pct"],
                                                       "Part V original business use",
                                                       "Original business/investment use percent")
        if facts.get("method") is not None and facts["method"] not in ("MACRS", "ADS"):
            raise refuse("Form 4562", "Part V column (g)", "Listed-property method must be MACRS or ADS.",
                         "Use the method from the year the property was placed in service.")
        if facts.get("ads_recovery_years") is not None:
            raw_ads = facts["ads_recovery_years"]
            if type(raw_ads) is not int or Decimal(raw_ads) not in ADS_PERIODS:
                raise refuse("Form 4562", "Part V column (f)",
                             "ads_recovery_years must be a whole ADS recovery period from Publication 946 Tables A-8 to A-12.",
                             "Set ads_recovery_years to a whole ADS recovery period such as 5 or 12.")
    return facts


def _listed_disposal_2025(*, tax_year, placed_year, placed, disposed, description, cost, percent, business_cost,
                          dep_basis, prior, facts, convention, years, q_pct):
    """Form 4562 Part V column (h) and Form 4797 line 22 for a 2025 listed-property disposal.

    Sources: Publication 463 (2025) pages 34-35 (disposition year deduction: divide the full-year
    amount by 2 for half-year, or multiply by 12.5%, 37.5%, 62.5% or 87.5% for a first through
    fourth quarter disposition; the passenger automobile limit reduces but does not increase the
    computed amount); Publication 946 (2025) page 39 (disposition convention) and pages 56-57
    (50% qualified-business-use test and excess depreciation recapture using ADS straight line);
    2025 Instructions for Form 4562 Part V column (h) and Tables 1-4; 2025 Instructions for Form
    4797 Part III line 22 and Part IV column (b) lines 33-35.
    """
    if not 2004 <= placed_year < tax_year:
        raise refuse("Form 4562", "Part V column (b)",
                     f"A listed-property disposal is built for property placed in service from 2004 through {tax_year - 1}.",
                     "Figure an older listed-property disposal by hand from Publication 463 and Form 4562.")
    method = facts.get("method")
    if method not in ("MACRS", "ADS"):
        raise refuse("Form 4562", "Part V column (g)",
                     "A listed-property disposal needs the reviewed prior method: MACRS or ADS.",
                     "Set listed_property method to MACRS (more than 50% qualified business use in the placed-in-service year) or ADS (50% or less).")
    try:
        original = Decimal(facts.get("original_business_pct", str(percent)))
    except Exception:
        raise refuse("Form 4562", "Part V column (c)",
                     "Original business/investment use percent must be a number.",
                     "Enter it as reviewed text such as 80.") from None
    if original != Decimal(percent):
        raise refuse("Form 4562", "Part V column (c)",
                     "The business/investment use percentage changed since the year placed in service.",
                     "Figure the changed-use listed-property disposal by hand (Publication 946).")
    if q_pct > Decimal(percent):
        raise refuse("Form 4562", "Part V column (c)",
                     "Qualified business use cannot be more than business/investment use.",
                     "Correct the percentages so qualified business use is at most 100% and no more than business/investment use.")
    if type(years) is not int or not 1 <= years <= 50:
        raise refuse("Form 4562", "Part V column (f)",
                     "Give a whole recovery period.",
                     "Use the recovery period that applied in the placed-in-service year.")
    if convention not in _DISPOSAL_FRACTION:
        raise refuse("Form 4562", "Part V column (g)",
                     "Convention must be half_year or mid_quarter_q1-q4 for listed property.",
                     "Use the line 19 convention that applied when the property was placed in service.")
    recovery_index = tax_year - placed_year + 1
    # Publication 463 (2025) page 35 and Publication 946 (2025) page 39: half-year uses 0.5;
    # mid-quarter uses the quarter of the disposition date (12.5%, 37.5%, 62.5%, 87.5%).
    if convention == "half_year":
        fraction = _DISPOSAL_FRACTION["half_year"]
    else:
        fraction = _DISPOSAL_FRACTION[f"mid_quarter_q{(disposed.month - 1) // 3 + 1}"]
    listed_recapture = None
    listed_recapture_amount = Decimal("0.00")
    if method == "MACRS" and q_pct <= 50:
        if facts.get("ads_recovery_years") is None:
            raise refuse("Form 4562", "Part V column (f)",
                         "Listed property whose qualified business use fell to 50% or less needs the reviewed ADS recovery period to figure the recapture and current ADS deduction.",
                         "Set ads_recovery_years to the ADS period from Publication 946 Tables A-8 to A-12.")
        ads_period = Decimal(facts["ads_recovery_years"])
        ads_schedule = _ads_personal_schedule(business_cost, ads_period, convention)
        ads_prior = sum(ads_schedule[:max(0, recovery_index - 1)], Decimal("0.00"))
        excess = max(prior - ads_prior, Decimal("0.00"))
        if excess > 0:
            listed_recapture_amount = excess
            listed_recapture = {
                "column": "section_280f_b_2", "prior_allowed": _fmt(prior),
                "recomputed_ads": _fmt(ads_prior), "excess_depreciation": _fmt(excess),
                "line_33": _fmt(prior), "line_34": _fmt(ads_prior), "line_35": _fmt(excess),
            }
        dep_basis = business_cost
        full = ads_schedule[recovery_index - 1] if 1 <= recovery_index <= len(ads_schedule) else Decimal("0.00")
        method_label, row_method = "ADS", "S/L"
        row_period, row_prior = facts["ads_recovery_years"], ads_prior
        remaining = business_cost - ads_prior
    elif method == "MACRS":
        try:
            table = macrs.rates(years, convention)
        except macrs.MacrsError:
            raise refuse("Form 4562", "Part V column (f)", "Unsupported recovery period.",
                         "Use 3, 5, 7, 10, 15 or 20 years.") from None
        rate = table[recovery_index - 1] if recovery_index <= len(table) else Decimal("0")
        full = (dep_basis * rate).quantize(CENT, rounding=ROUND_HALF_UP)
        method_label = "GDS"
        row_method = "200 DB" if years <= 10 else "150 DB"
        row_period, row_prior = years, prior
        remaining = business_cost - prior
    else:
        ads_schedule = _ads_personal_schedule(dep_basis, Decimal(years), convention)
        full = ads_schedule[recovery_index - 1] if 1 <= recovery_index <= len(ads_schedule) else Decimal("0.00")
        method_label, row_method = "ADS", "S/L"
        row_period, row_prior = years, prior
        remaining = business_cost - prior
    current = (full * fraction).quantize(CENT, rounding=ROUND_HALF_UP)
    cap_applied = None
    if facts["passenger_automobile"]:
        cap = (listed_passenger_limit(tax_year, placed_year, bool(facts.get("truck_or_van", False)))
               * Decimal(percent) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
        cap_applied = _fmt(cap)
        # Publication 463 page 35: the limit reduces, and does not increase, the computed amount.
        current = min(current, cap)
    current = min(current, max(Decimal("0.00"), remaining))
    row = {"a": description, "b": placed.isoformat(), "c": f"{percent:.2f}%", "d": _fmt(cost),
           "e": _fmt(dep_basis), "f": f"{row_period} yrs",
           "g": f"{row_method}-{'HY' if convention == 'half_year' else 'MQ'}", "h": _fmt(current)}
    if q_pct > 50:
        row["i"] = "0.00"
    listed_info = {
        "status": "disposed", "row": row, "line25": "0.00", "line28": _fmt(current), "line29": "0.00",
        "source": ("Instructions for Form 4562 (2025) Part V and Tables 1-4; Publication 463 (2025) pages 34-35; "
                   "Publication 946 (2025) pages 39 and 56-57; Instructions for Form 4797 (2025) Part III line 22 and Part IV column (b)"),
        "disposal": {
            "recovery_year": recovery_index, "full_year_depreciation": _fmt(full),
            "disposal_fraction": str(fraction), "passenger_limit": cap_applied,
            "prior_allowed_for_column_h": _fmt(row_prior),
        },
    }
    if listed_recapture is not None:
        listed_info["recapture"] = listed_recapture
    return dep_basis, current, method_label, listed_info, listed_recapture, listed_recapture_amount


def section_179_part_i(*, line6_elected, listed_property_line29="0.00", total_cost, business_income,
                       carryover_in="0.00", tax_year=2025):
    """Form 4562 Part I lines 1-13 for a reviewed section 179 election.

    ``total_cost`` is the reviewed total cost of section 179 property placed in service this
    year.  ``business_income`` is the reviewed business income limitation (not less than zero);
    it is not figured here.  Annual limits come from section179 for the requested tax year.
    """
    if type(tax_year) is not int or tax_year not in TAX_YEARS:
        raise refuse(_FORM, "Tax year", "Section 179 Part I is built for 2025; 2026 is provisional with the 2025 rules.",
                     "Use tax_year 2025 or 2026.")
    rule_year = tax_year
    line6 = _amount(line6_elected, "Part I line 6", "Elected cost of other section 179 property")
    listed = _amount(listed_property_line29, "Part I line 7", "Listed property from line 29")
    total = _amount(total_cost, "Part I line 2", "Total cost of section 179 property placed in service", required=True)
    business = _amount(business_income, "Part I line 11", "Business income limitation", required=True)
    carry = _amount(carryover_in, "Part I line 10", "Prior-year section 179 carryover")
    line8 = line6 + listed
    if total < line8:
        raise refuse("Form 4562", "Part I line 2",
                     "Total cost of section 179 property cannot be less than the elected cost on lines 6 and 7.",
                     "Enter the total cost of all section 179 property placed in service, including elected property.")
    maximum, threshold = section179.LIMITS[rule_year][0], section179.LIMITS[rule_year][1]
    line1 = maximum
    line3 = threshold
    line4 = max(Decimal("0.00"), total - line3)
    line5 = max(Decimal("0.00"), line1 - line4)
    line9 = min(line5, line8)
    line10 = carry
    line11 = min(business, line5)
    line12 = min(line9 + line10, line11)
    line13 = line9 + line10 - line12
    result = {
        "lines": {str(n): _fmt(v) for n, v in (
            (1, line1), (2, total), (3, line3), (4, line4), (5, line5), (7, listed), (8, line8),
            (9, line9), (10, line10), (11, line11), (12, line12), (13, line13))},
        "line6_elected": _fmt(line6), "listed_property_line29": _fmt(listed),
        "business_income": _fmt(business), "carryover_in": _fmt(carry),
        "rule_tax_year": rule_year,
        "source": ("2025 Form 4562 Part I lines 1-13; 2025 Instructions for Form 4562 section 179 limits; "
                   "taxora.section179"),
    }
    if tax_year == 2026:
        result["source"] = "2025 Form 4562 Part I layout; Rev. Proc. 2025-32 section 179 limits"
        result = provisional_2026.mark(result, "f4562")
    return result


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
    raw_years = raw.get("recovery_years")
    method = raw.get("method") or "GDS"
    if method not in ("GDS", "ADS"):
        raise refuse(_FORM, "Method", "Use GDS (MACRS) or ADS for this ledger.", "Set method to GDS or ADS.")
    raw_kind = raw.get("property_kind")
    if raw_kind in (None, ""):
        text_years = "" if raw_years is None else str(raw_years).strip()
        if method == "GDS" and text_years in ("27.5", "39"):
            kind = "residential_rental" if text_years == "27.5" else "nonresidential_real"
        elif method == "ADS" and text_years in ("30", "40") and raw.get("convention") in (
                None, "", "MM", "mid_month", "mid-month"):
            kind = "residential_rental" if text_years == "30" else "nonresidential_real"
        else:
            kind = "personal"
    else:
        if not isinstance(raw_kind, str) or raw_kind.strip().lower() not in _REAL_KIND_ALIASES:
            raise refuse(_FORM, "Property kind", "Use personal, residential_rental or nonresidential_real.",
                         "Set property_kind to personal, residential_rental or nonresidential_real.")
        kind = _REAL_KIND_ALIASES[raw_kind.strip().lower()]
    real_property = kind != "personal"
    ads_years = None
    if real_property:
        expected = _REAL_PERIODS[kind][method]
        if raw_years not in (None, ""):
            given = _period_number(raw_years, "Recovery period", "Recovery period")
            if given != expected:
                raise refuse(_FORM, "Recovery period",
                             f"{kind.replace('_', ' ')} property uses {expected} years under {method}.",
                             f"Set recovery_years to {expected}, or leave it blank to use the {method} period for this property kind.")
        if raw.get("ads_recovery_years") not in (None, ""):
            if method != "ADS":
                raise refuse("Form 4562", "Part III Section C",
                             "ads_recovery_years applies only with method ADS.",
                             "Set method to ADS or remove ads_recovery_years.")
            given_ads = _period_number(raw.get("ads_recovery_years"), "ADS recovery period",
                                       "ADS recovery period")
            if given_ads != expected:
                raise refuse("Form 4562", "Part III Section C",
                             f"{kind.replace('_', ' ')} property uses {expected} ADS years.",
                             f"Set ads_recovery_years to {expected}, or remove it.")
        if method == "ADS":
            ads_years = expected
        raw_conv = raw.get("convention")
        if raw_conv in (None, ""):
            convention = "mid_month"
        else:
            if raw_conv not in _CONVENTIONS:
                raise refuse(_FORM, "Convention", "Use MM (mid-month) for real property.",
                             "Set convention to MM or leave it blank for real property.")
            convention = _CONVENTIONS[raw_conv]
            if convention != "mid_month":
                raise refuse(_FORM, "Convention", "Real property uses the mid-month convention.",
                             "Set convention to MM or leave it blank for real property.")
        years = expected
    else:
        if raw_years in (None, ""):
            if method == "ADS":
                years = None
            else:
                raise refuse(_FORM, "Recovery period", "Use a recovery period of 3, 5, 7, 10, 15 or 20 years.",
                             "Choose one of the supported MACRS recovery periods.")
        else:
            if type(raw_years) is not int or raw_years not in CLASSES:
                raise refuse(_FORM, "Recovery period", "Use a recovery period of 3, 5, 7, 10, 15 or 20 years.",
                             "Choose one of the supported MACRS recovery periods.")
            years = raw_years
        if method == "ADS":
            if raw.get("ads_recovery_years") in (None, ""):
                raise refuse("Form 4562", "Part III Section C line 20",
                             "ADS needs a reviewed ADS recovery period.",
                             "Set ads_recovery_years to a period from Publication 946 Tables A-8 to A-12, such as 5 or 12.")
            ads_years = _ads_period(raw.get("ads_recovery_years"))
            if years is None:
                years = _period_text(ads_years)
        elif raw.get("ads_recovery_years") not in (None, ""):
            raise refuse("Form 4562", "Part III Section C",
                         "ads_recovery_years applies only with method ADS.",
                         "Set method to ADS or remove ads_recovery_years.")
        raw_conv = raw.get("convention")
        if raw_conv not in _CONVENTIONS:
            raise refuse(_FORM, "Convention", "Use HY (half-year) or Q1, Q2, Q3 or Q4 (mid-quarter).",
                         "Choose the convention that applies to the property.")
        convention = _CONVENTIONS[raw_conv]
        if convention == "mid_month":
            raise refuse(_FORM, "Convention", "The mid-month convention applies only to real property.",
                         "Use HY or Q1-Q4 for personal property, or set property_kind for real property.")
    if real_property and raw.get("listed_property") is not None:
        raise refuse("Form 4562", "Part V", "Listed property applies only to personal property.",
                     "Remove listed_property or use property_kind personal.")
    if method == "ADS" and raw.get("listed_property") is not None:
        raise refuse("Form 4562", "Part V",
                     "Set ADS for listed property through its listed_property facts.",
                     "Remove method ADS or remove listed_property.")

    section_179 = _amount(raw.get("section_179"), "Section 179", "Section 179 elected cost")
    special = _amount(raw.get("special_allowance"), "Special allowance", "Special depreciation allowance")
    if real_property and section_179:
        raise refuse("Form 4562", "Part I line 6", "Real property is not section 179 property in this ledger.",
                     "Remove section_179 for real property.")
    if real_property and special:
        raise refuse("Form 4562", "Line 14", "A special depreciation allowance is not figured for real property in this ledger.",
                     "Remove special_allowance for real property.")
    if method == "ADS" and special:
        raise refuse("Form 4562", "Line 14", "A special depreciation allowance is not allowed with ADS in this ledger.",
                     "Remove special_allowance, or use GDS for property that qualifies for the allowance.")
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
        if raw.get("business_proceeds") not in (None, "") or raw.get("business_expense_of_sale") not in (None, ""):
            raise refuse(_FORM, "Disposal", "Enter business proceeds or business expense only with a disposal date.",
                         "Add the disposal date, or remove the business allocation fields.")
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

    if section_179 and placed.year != tax_year:
        raise refuse("Form 4562", "Part I line 6",
                     "Section 179 applies only to property placed in service in the tax year.",
                     "Move the section 179 election to the year the property was placed in service, or remove it.")

    prior_179 = _amount(raw.get("prior_section_179"), "Prior section 179", "Prior-year section 179 deduction")
    prior_special = _amount(raw.get("prior_special_allowance"), "Prior special allowance",
                            "Prior-year special depreciation allowance")
    original_pct = raw.get("original_business_use_percent", 100)
    if type(original_pct) is not int or not 1 <= original_pct <= 100:
        raise refuse(_FORM, "Original business use",
                     "Original business-use percent must be a whole number from 1 to 100.",
                     "Enter the business-use percentage in the placed-in-service year from 1 to 100.")
    if prior_179:
        if not prior_given:
            raise refuse("Form 4797", "Part IV line 33",
                         "Enter prior depreciation (including the prior section 179 deduction) to figure section 179 recapture.",
                         "Enter prior_depreciation for the years before this tax year.")
        if placed.year >= tax_year:
            raise refuse("Form 4797", "Part IV column (a)",
                         "Section 179 recapture applies only to property placed in service in a prior year.",
                         "For property placed in service this year, enter the election as section_179 instead.")
        if disposed is not None and percent != original_pct:
            raise refuse("Form 4797", "Part III",
                         "A disposed section 179 asset needs the same business-use percentage in the placed-in-service year and the disposal year in this ledger.",
                         "Use the same business-use percentage, or compute the section 179 recapture on Form 4797 Part III by hand.")
        if real_property:
            raise refuse("Form 4797", "Part IV column (a)",
                         "Section 179 recapture is not figured for real property in this ledger.",
                         "Remove prior_section_179 for real property.")
        if raw.get("listed_property") is not None and disposed is None:
            raise refuse("Form 4797", "Part IV column (b)",
                         "Listed property whose business use falls to 50% or less uses section 280F(b)(2) recapture, not the section 179 column.",
                         "Remove prior_section_179 and use the listed_property facts.")
        if disposed is None and percent > 50:
            raise refuse("Form 4797", "Part IV column (a)",
                         "Section 179 recapture applies only when business use falls to 50% or less this year.",
                         "Remove prior_section_179 when current business use is more than 50%.")
        if original_pct <= 50:
            raise refuse("Form 4797", "Part IV column (a)",
                         "The placed-in-service-year business use must be more than 50% for a section 179 deduction.",
                         "Correct original_business_use_percent.")
        if prior < prior_179 + prior_special:
            raise refuse(_FORM, "Prior depreciation",
                         "Prior depreciation must include the prior section 179 deduction and prior special allowance.",
                         "Enter prior_depreciation as the total allowed before this tax year.")
    else:
        if prior_special:
            raise refuse(_FORM, "Prior special allowance",
                         "Enter a prior special allowance only with prior_section_179 for section 179 recapture.",
                         "Remove prior_special_allowance or add the prior section 179 deduction.")
        if raw.get("original_business_use_percent") not in (None, "") and original_pct != 100:
            raise refuse(_FORM, "Original business use",
                         "Original business-use percent is used only with prior_section_179 recapture.",
                         "Remove original_business_use_percent or add the prior section 179 deduction.")

    original_business_cost = (cost * Decimal(original_pct) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
    if prior_179:
        if prior_179 + prior_special > original_business_cost:
            raise refuse("Form 4797", "Part IV line 33",
                         "Prior section 179 and prior special allowance cannot be more than the original business cost.",
                         "Correct the prior section 179, prior special allowance or original business use.")
        business_cost = original_business_cost
        basis = original_business_cost - prior_179 - prior_special
    else:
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
        if raw.get("proceeds") in (None, ""):
            raise refuse("Form 4797", "Line 20", "Enter the sales price for a disposed asset.",
                         "Enter the amount realized on the sale or exchange.")
        proceeds = _amount(raw.get("proceeds"), "Sales price", "Sales price", required=True)
        expense = _amount(raw.get("expense_of_sale"), "Expense of sale", "Expense of sale")
        if percent == 100:
            if raw.get("business_proceeds") not in (None, "") or raw.get("business_expense_of_sale") not in (None, ""):
                raise refuse("Form 4797", "Line 20",
                             "Business proceeds and business expense apply only to a disposal with less than 100% business use.",
                             "Remove the business allocation fields for a 100% business-use asset.")
            business_proceeds = proceeds
            business_expense = expense
        else:
            # Publication 544: allocate selling price, selling expenses and basis between the
            # business part and the personal part.  The business-use percentage is the default
            # allocation; reviewed fair-market-value amounts can override it.
            if raw.get("business_proceeds") in (None, ""):
                business_proceeds = (proceeds * Decimal(percent) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
            else:
                business_proceeds = _amount(raw.get("business_proceeds"), "Business proceeds",
                                            "Business part of sales price")
                if business_proceeds > proceeds:
                    raise refuse("Form 4797", "Line 20",
                                 "Business proceeds cannot be more than the total sales price.",
                                 "Enter only the business part of the sales price.")
            if raw.get("business_expense_of_sale") in (None, ""):
                business_expense = (expense * Decimal(percent) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
            else:
                business_expense = _amount(raw.get("business_expense_of_sale"), "Business expense of sale",
                                           "Business part of expense of sale")
                if business_expense > expense:
                    raise refuse("Form 4797", "Line 20",
                                 "Business expense of sale cannot be more than the total expense of sale.",
                                 "Enter only the business part of the expense of sale.")
        recapture_section = raw.get("recapture_section")
        if recapture_section not in ("1245", "1250"):
            raise refuse("Form 4797", "Part III", "Choose recapture section 1245 or 1250 for a disposed asset.",
                         "Set recapture_section to 1245 or 1250.")
        if real_property and recapture_section != "1250":
            raise refuse("Form 4797", "Part III", "Real property is section 1250 property in this ledger.",
                         "Set recapture_section to 1250, or use property_kind personal for section 1245 property.")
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
    method_label = "GDS"
    listed_info = None
    listed_recapture = None
    listed_recapture_amount = Decimal("0.00")
    section_179_recapture = None
    section_179_recapture_amount = Decimal("0.00")
    if raw.get("listed_property") is not None:
        if tax_year == 2026:
            raise refuse("Form 4562", "Part V",
                         "Listed-property annual limits are not wired into the provisional 2026 path.",
                         "Use tax_year 2025, or compute listed property when the final 2026 Form 4562 posts.")
        if disposed is not None:
            if prior_179:
                raise refuse("Form 4797", "Part III",
                             "For listed property, include any section 179 deduction in prior_depreciation; do not use prior_section_179.",
                             "Remove prior_section_179 and include the section 179 deduction in prior_depreciation.")
            facts = _listed_facts(raw["listed_property"], first_year=False)
            try:
                q_pct = Decimal(facts["qualified_business_pct"])
            except Exception:
                raise refuse("Form 4562", "Part V qualified business use",
                             "Qualified business use percent must be a number.",
                             "Enter it as reviewed text such as 80.") from None
            dep_basis = basis
            if facts.get("depreciable_basis") not in (None, ""):
                dep_basis = _amount(facts["depreciable_basis"], "Part V column (e)", "Depreciable basis")
            basis, current, method_label, listed_info, listed_recapture, listed_recapture_amount = _listed_disposal_2025(
                tax_year=tax_year, placed_year=placed_year, placed=placed, disposed=disposed,
                description=description, cost=cost,
                percent=percent, business_cost=business_cost, dep_basis=dep_basis, prior=prior, facts=facts,
                convention=convention, years=years, q_pct=q_pct)
        else:
            if placed_year > tax_year:
                raise refuse("Form 4562", "Part V",
                             "Listed-property facts are only for property placed in service by the tax year.",
                             "Remove the listed-property facts or correct the placed-in-service date.")
            first_year = placed_year == tax_year
            facts = _listed_facts(raw["listed_property"], first_year=first_year)
            if first_year:
                row = {
                    "description": description, "placed_in_service": placed.isoformat(),
                    "business_investment_pct": str(percent),
                    "qualified_business_pct": facts["qualified_business_pct"],
                    "cost": _fmt(cost), "passenger_automobile": facts["passenger_automobile"],
                    "recovery_years": years, "convention": convention,
                    "section_179": _fmt(section_179),
                    "special_allowance": facts.get("special_allowance_facts"),
                }
                res = listed_section_a([row], tax_year=tax_year)
                mod_row = (res["line26"] or res["line27"])[0]
                if Decimal(res["line25"]) != special:
                    raise refuse("Form 4562", "Part V line 25",
                                 "The special allowance does not match the reviewed Section A facts.",
                                 "Match special_allowance to the allowance figured from special_allowance_facts.")
                if Decimal(mod_row.get("i", "0.00")) != section_179:
                    raise refuse("Form 4562", "Part V line 29",
                                 "The listed section 179 cost does not match the Section A row.",
                                 "Use a listed-property section 179 amount that line 26 allows.")
                basis = Decimal(mod_row["e"])
                current = Decimal(mod_row["h"])
                special = Decimal(res["line25"])
                section_179 = Decimal(mod_row.get("i", "0.00"))
                method_label = "ADS" if str(mod_row["g"]).startswith("S/L") else "GDS"
                listed_info = {"status": "first_year", "row": mod_row, "line25": res["line25"],
                               "line28": res["line28"], "line29": res["line29"], "source": res["source"]}
            else:
                if section_179 or special:
                    raise refuse("Form 4562", "Part V Section A",
                                 "Section 179 and the special allowance are entered for the year placed in service.",
                                 "Remove them for a later year, or enter the reviewed column (e) basis through listed_property.")
                try:
                    q_pct = Decimal(facts["qualified_business_pct"])
                except Exception:
                    raise refuse("Form 4562", "Part V qualified business use",
                                 "Qualified business use percent must be a number.",
                                 "Enter it as reviewed text such as 80.") from None
                prior_method = facts.get("method")
                prior_for_row = prior
                recapture_basis = None
                listed_years = years
                if prior_method == "MACRS" and q_pct <= 50:
                    if not prior_given:
                        raise refuse("Form 4797", "Part IV line 33",
                                     "Enter the depreciation allowed in prior years to figure the section 280F(b)(2) recapture.",
                                     "Enter prior_depreciation for the years before this tax year.")
                    if facts.get("ads_recovery_years") is None:
                        raise refuse("Form 4562", "Part V column (f)",
                                     "Listed property whose qualified business use fell to 50% or less needs the reviewed ADS recovery period to figure the recapture and current ADS deduction.",
                                     "Set ads_recovery_years to the ADS period from Publication 946 Tables A-8 to A-12.")
                    listed_years = facts["ads_recovery_years"]
                    ads_schedule = _ads_personal_schedule(business_cost, Decimal(listed_years), convention)
                    recovery_index = tax_year - placed_year + 1
                    ads_prior = sum(ads_schedule[:max(0, recovery_index - 1)], Decimal("0.00"))
                    excess = max(prior - ads_prior, Decimal("0.00"))
                    if excess > 0:
                        listed_recapture_amount = excess
                        listed_recapture = {
                            "column": "section_280f_b_2", "prior_allowed": _fmt(prior),
                            "recomputed_ads": _fmt(ads_prior), "excess_depreciation": _fmt(excess),
                            "line_33": _fmt(prior), "line_34": _fmt(ads_prior), "line_35": _fmt(excess),
                        }
                        prior_for_row = ads_prior
                    later_method = "ADS"
                    recapture_basis = business_cost
                else:
                    later_method = prior_method or ("MACRS" if q_pct > 50 else "ADS")
                dep_basis = basis
                if facts.get("depreciable_basis") not in (None, ""):
                    dep_basis = _amount(facts["depreciable_basis"], "Part V column (e)", "Depreciable basis")
                if recapture_basis is not None:
                    dep_basis = recapture_basis
                row = {
                    "description": description, "placed_in_service": placed.isoformat(),
                    "business_investment_pct": str(percent),
                    "original_business_pct": facts.get("original_business_pct", str(percent)),
                    "qualified_business_pct": facts["qualified_business_pct"],
                    "cost": _fmt(cost), "depreciable_basis": _fmt(dep_basis),
                    "prior_allowed": _fmt(prior_for_row), "passenger_automobile": facts["passenger_automobile"],
                    "truck_or_van": bool(facts.get("truck_or_van", False)),
                    "recovery_years": listed_years, "convention": convention, "method": later_method,
                }
                res = listed_section_a_later([row], tax_year=tax_year)
                mod_row = (res["line26"] or res["line27"])[0]
                basis = Decimal(mod_row["e"])
                current = Decimal(mod_row["h"])
                method_label = "ADS" if str(mod_row["g"]).startswith("S/L") else "GDS"
                listed_info = {"status": "later_year", "row": mod_row, "line25": res["line25"],
                               "line28": res["line28"], "line29": res["line29"], "source": res["source"]}
                if listed_recapture is not None:
                    listed_info["recapture"] = listed_recapture
    elif prior_179 and disposed is None:
        # 2025 Instructions for Form 4797 Part IV column (a); Publication 946 chapter 2.
        # Line 33 is the section 179 deduction claimed.  Line 34 is the regular MACRS/ADS
        # depreciation that would have been allowable on that section 179 amount from the
        # placed-in-service year through the current year; the current year uses the current
        # business-use percentage.  The remaining basis is depreciated separately at the
        # current business-use percentage.
        recovery_year = tax_year - placed_year + 1
        method_label = method

        def _schedule_rows_for(amount):
            if method == "ADS":
                return _ads_personal_schedule(amount, ads_years, convention)
            return [row["amount"] for row in macrs.schedule(amount, years, convention)]

        remaining_rows = _schedule_rows_for(basis)
        if 1 <= recovery_year <= len(remaining_rows):
            full = remaining_rows[recovery_year - 1]
        current = (full * Decimal(percent) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
        claimed_rows = _schedule_rows_for(prior_179)
        recomputed = sum(claimed_rows[:max(0, recovery_year - 1)], Decimal("0.00"))
        if 1 <= recovery_year <= len(claimed_rows):
            recomputed += (claimed_rows[recovery_year - 1] * Decimal(percent) / Decimal(100)).quantize(
                CENT, rounding=ROUND_HALF_UP)
        recapture = max(Decimal("0.00"), prior_179 - recomputed)
        if recapture > 0:
            section_179_recapture_amount = recapture
            section_179_recapture = {
                "column": "section_179", "prior_section_179": _fmt(prior_179),
                "recomputed_depreciation": _fmt(recomputed), "line_33": _fmt(prior_179),
                "line_34": _fmt(recomputed), "line_35": _fmt(recapture),
            }
    elif placed_year <= tax_year:
        recovery_year = tax_year - placed_year + 1
        method_label = method
        if real_property:
            schedule_rows = _mid_month_schedule(basis, kind, method, placed.month)
        elif method == "ADS":
            schedule_rows = _ads_personal_schedule(basis, ads_years, convention)
        else:
            schedule_rows = [row["amount"] for row in macrs.schedule(basis, years, convention)]
        if 1 <= recovery_year <= len(schedule_rows):
            full = schedule_rows[recovery_year - 1]
        if disposed is None:
            current = full
        else:
            if real_property:
                fraction = (Decimal(disposed.month - 1) + Decimal("0.5")) / Decimal("12")
            elif convention == "half_year":
                fraction = _DISPOSAL_FRACTION["half_year"]
            else:
                fraction = _DISPOSAL_FRACTION[f"mid_quarter_q{(disposed.month - 1) // 3 + 1}"]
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
    adjusted_basis = business_cost - accumulated + listed_recapture_amount + section_179_recapture_amount
    if adjusted_basis < 0:
        raise refuse(_FORM, "Accumulated depreciation",
                     "Accumulated depreciation is more than the business cost plus the listed-property or section 179 recapture.",
                     "Check the prior depreciation, section 179 and special allowance.")

    disposition = None
    if disposed is not None:
        line20 = business_proceeds
        line21 = business_cost + business_expense
        # Publication 946 (2025) chapter 5 pages 56-57 and Instructions for Form 4797 Part IV
        # column (b): excess depreciation recaptured under section 280F(b)(2) increases basis,
        # so it is removed from Form 4797 Part III line 22 to avoid a second recapture.
        line22 = total_allowed - listed_recapture_amount
        if line22 < 0:
            raise refuse("Form 4797", "Line 22",
                         "Depreciation allowed is less than the Part IV listed-property recapture.",
                         "Check the prior depreciation and the ADS recapture figures.")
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
            "date_sold": disposed.isoformat(), "proceeds": _fmt(line20), "expense_of_sale": _fmt(business_expense),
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
        if listed_info is not None:
            disposition["listed_property"] = {
                "status": "disposed", "method": listed_info["row"]["g"],
                "depreciation_this_year": listed_info["line28"],
                "recapture_in_part_iv": _fmt(listed_recapture_amount),
                "disposal": dict(listed_info["disposal"]),
                "review_note": ("Listed property: the year-of-disposition deduction is the full-year column (h) amount "
                                "prorated under Publication 463 (2025) page 35 and capped (not increased) by the passenger "
                                "automobile limit. Form 4797 Part III line 22 excludes any section 280F(b)(2) excess "
                                "depreciation recaptured on Form 4797 Part IV."),
            }
            disposition["review_note"] += (" Gain up to the depreciation allowed (including any section 179 deduction "
                                           "and special allowance) is ordinary income under section 1245 (Publication 463 "
                                           "(2025) page 34; Publication 946 (2025) pages 56-57).")
        if prior_179:
            # Publication 946 chapter 2: on a sale, exchange or other disposition the section
            # 179 deduction is not recaptured in Part IV; it stays in line 22 depreciation
            # allowed and is recaptured under section 1245 in Part III.  The breakdown is for
            # the reviewer; it adds no second recapture amount.
            recaptured_179 = min(prior_179, ordinary)
            disposition["section_179_recapture"] = {
                "column": "part_iii_section_1245", "prior_section_179": _fmt(prior_179),
                "depreciation_allowed": _fmt(line22), "ordinary_recapture": _fmt(ordinary),
                "recaptured_from_section_179": _fmt(recaptured_179),
            }
            disposition["review_note"] += (" The prior section 179 deduction is included in line 22 "
                                           "depreciation allowed and is recaptured in Part III, not Part IV.")
        if percent != 100:
            disposition["business_use_percent"] = percent
            disposition["total_proceeds"] = _fmt(proceeds)
            disposition["total_expense_of_sale"] = _fmt(expense)
            disposition["note"] = ("Business-use percentage allocates the selling price, selling expenses and basis; "
                                   "the personal-use part is not reported on Form 4797.")
            disposition["review_note"] += " The personal-use part of the sale is not reported on Form 4797."

    status = "disposed" if disposed is not None else ("not_placed" if placed_year > tax_year else "active")
    out = {
        "schema": SCHEMA, "tax_year": tax_year, "asset_id": asset_id, "description": description,
        "activity": activity, "placed_in_service": placed.isoformat(),
        "recovery_years": _period_text(years) if isinstance(years, Decimal) else years,
        "property_kind": kind, "convention": convention, "method": method_label,
        "business_use_percent": percent,
        "cost": _fmt(cost), "business_cost": _fmt(business_cost), "section_179": _fmt(section_179),
        "special_allowance": _fmt(special), "macrs_basis": _fmt(basis), "prior_depreciation": _fmt(prior),
        "current_macrs": _fmt(current), "accumulated_depreciation": _fmt(accumulated),
        "adjusted_basis": _fmt(adjusted_basis), "book_depreciation": None if book is None else _fmt(book),
        "status": status, "disposition": disposition,
        "form_4562_candidates": {
            "line_14": _fmt(special) if placed_year == tax_year and listed_info is None else "0.00",
            "line_17": _fmt(current) if placed_year < tax_year and listed_info is None else "0.00",
        },
        "source": SOURCE,
    }
    if ads_years is not None:
        out["ads_recovery_years"] = _period_text(ads_years)
    if listed_info is not None:
        out["listed_property"] = listed_info
    if listed_recapture is not None:
        out["listed_property_recapture"] = listed_recapture
    if prior_179:
        out["prior_section_179"] = _fmt(prior_179)
        out["original_business_use_percent"] = original_pct
        if prior_special:
            out["prior_special_allowance"] = _fmt(prior_special)
    if section_179_recapture is not None:
        out["section_179_recapture"] = section_179_recapture
    if tax_year == 2026:
        out = provisional_2026.mark(out, "f4562", "f4797")
        out["rules_tax_year"] = 2025
    return out


def build_ledger(assets, *, tax_year=2025, section_179_inputs=None, state_schedules=None):
    """Build the ledger, Form 4562 Part I section 179 lines, Part V listed-property lines and Form 4797 routes.

    section_179_inputs (required when section 179 is elected or a carryover is entered) is a
    mapping with ``total_cost`` and ``business_income`` and optional ``carryover_in``.
    state_schedules is an optional state code or list of state codes; PA is built for
    2025 from the pinned 2025 PA-40 IN and PA-40 Schedule C instructions.
    """
    if type(tax_year) is not int or tax_year not in TAX_YEARS:
        raise refuse(_FORM, "Tax year", "The fixed-asset ledger is built for 2025; 2026 is provisional with the 2025 rules.",
                     "Use tax_year 2025 or 2026.")
    if type(assets) not in (list, tuple) or not assets:
        raise refuse(_FORM, "Assets", "Add at least one asset to the ledger.",
                     "Enter at least one reviewed asset.")
    if section_179_inputs is not None:
        if type(section_179_inputs) is not dict:
            raise refuse("Form 4562", "Part I", "section_179_inputs must be a mapping.",
                         "Give total_cost and business_income, with optional carryover_in.")
        unknown_inputs = sorted(set(section_179_inputs) - _SECTION_179_INPUT_KEYS)
        if unknown_inputs:
            raise refuse("Form 4562", "Part I", f"Unknown section 179 input {unknown_inputs[0]!r}.",
                         "Use only total_cost, business_income and carryover_in.")
    entries = [calculate_asset(a, tax_year=tax_year, index=i + 1) for i, a in enumerate(assets)]
    line6 = line13 = Decimal("0.00")
    totals = {k: Decimal("0.00") for k in (
        "current_macrs", "section_179", "special_allowance", "prior_depreciation",
        "accumulated_depreciation", "adjusted_basis")}
    proceeds = gain = ordinary = section1231 = Decimal("0.00")
    book = Decimal("0.00")
    book_seen = False
    part_iv_rows = []
    listed_recapture_total = Decimal("0.00")
    section_179_recapture_total = Decimal("0.00")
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
        if e.get("listed_property_recapture"):
            r = e["listed_property_recapture"]
            part_iv_rows.append({"property_id": e["asset_id"], "column": r["column"],
                                 "line_33": r["line_33"], "line_34": r["line_34"]})
            listed_recapture_total += Decimal(r["line_35"])
        if e.get("section_179_recapture"):
            r = e["section_179_recapture"]
            part_iv_rows.append({"property_id": e["asset_id"], "column": r["column"],
                                 "line_33": r["line_33"], "line_34": r["line_34"]})
            section_179_recapture_total += Decimal(r["line_35"])
    line14 = sum((Decimal(e["form_4562_candidates"]["line_14"]) for e in entries), Decimal("0.00"))
    line17 = sum((Decimal(e["form_4562_candidates"]["line_17"]) for e in entries), Decimal("0.00"))

    part_v_items = []
    listed_line25 = listed_line28 = listed_line29 = Decimal("0.00")
    for e in entries:
        lp = e.get("listed_property")
        if lp is not None:
            listed_line25 += Decimal(lp["line25"])
            listed_line28 += Decimal(lp["line28"])
            listed_line29 += Decimal(lp["line29"])
            part_v_items.append({"asset_id": e["asset_id"], "status": lp["status"], "row": lp["row"],
                                 "line25": lp["line25"], "line28": lp["line28"], "line29": lp["line29"],
                                 "source": lp["source"]})
    part_v = {"line25": _fmt(listed_line25), "line28": _fmt(listed_line28),
              "line29": _fmt(listed_line29), "items": part_v_items}

    elected_total = sum((Decimal(e["section_179"]) for e in entries), Decimal("0.00"))
    if section_179_inputs is None and elected_total == 0:
        total_cost = business_income = carry_in = "0.00"
    else:
        if section_179_inputs is None:
            raise refuse("Form 4562", "Part I",
                         "Section 179 elected cost needs reviewed Part I inputs.",
                         "Give section_179_inputs with total_cost and business_income.")
        if section_179_inputs.get("total_cost") in (None, ""):
            raise refuse("Form 4562", "Part I line 2", "Enter the total cost of section 179 property placed in service.",
                         "Give total_cost inside section_179_inputs.")
        if section_179_inputs.get("business_income") in (None, ""):
            raise refuse("Form 4562", "Part I line 11", "Enter the reviewed business income limitation.",
                         "Give business_income inside section_179_inputs.")
        total_cost = section_179_inputs["total_cost"]
        business_income = section_179_inputs["business_income"]
        carry_in = section_179_inputs.get("carryover_in", "0.00")
        if carry_in is None:
            carry_in = "0.00"
    elected_property_cost = sum((Decimal(e["cost"]) for e in entries
                                 if e["placed_in_service"].startswith(f"{tax_year}-")
                                 and Decimal(e["section_179"]) > 0), Decimal("0.00"))
    checked_total = _amount(total_cost, "Part I line 2", "Total cost of section 179 property placed in service",
                            required=True)
    if checked_total < elected_property_cost:
        raise refuse("Form 4562", "Part I line 2",
                     "Total cost of section 179 property cannot be less than the cost of the elected property.",
                     "Include the full cost of every asset with a section 179 election, plus any other section 179 property placed in service.")
    if listed_line29 > elected_total:
        raise refuse("Form 4562", "Part I line 7",
                     "Listed-property section 179 from line 29 is more than the total elected section 179 cost.",
                     "Check the listed-property section_179 amounts.")
    part_i = section_179_part_i(line6_elected=_fmt(elected_total - listed_line29),
                                listed_property_line29=_fmt(listed_line29),
                                total_cost=total_cost, business_income=business_income,
                                carryover_in=carry_in, tax_year=tax_year)
    part_iv = []
    if part_iv_rows:
        q = {"tax_year": tax_year, "filer": "individual", "properties": [], "part_iv": part_iv_rows,
             "source_id": "fixed-asset-ledger", "reviewed": True}
        try:
            made = part3_calculate(q, digest(q))
        except ValueError as exc:
            raise refuse("Form 4797", "Part IV", str(exc),
                         "Correct the listed-property recapture inputs and try again.") from None
        part_iv = made["part_iv"]
    out_totals = {k: _fmt(v) for k, v in totals.items()}
    out_totals.update({
        "proceeds": _fmt(proceeds), "gain_or_loss": _fmt(gain), "ordinary_recapture": _fmt(ordinary),
        "section_1231_gain": _fmt(section1231),
        "book_depreciation": _fmt(book) if book_seen else None,
        "section_179_allowed": part_i["lines"]["12"],
        "section_179_carryover": part_i["lines"]["13"],
        "listed_property_recapture": _fmt(listed_recapture_total),
        "section_179_recapture": _fmt(section_179_recapture_total),
    })
    out = {
        "schema": RESULT_SCHEMA, "tax_year": tax_year, "assets": entries,
        "form_4562": {"line_14": _fmt(line14), "line_17": _fmt(line17)},
        "form_4562_part_v": part_v, "section_179_part_i": part_i,
        "form_4797": {"line_6": _fmt(line6), "line_13": _fmt(line13)},
        "form_4797_part_iv": part_iv,
        "totals": out_totals, "state_schedules": [],
        "not_built": list(_NOT_BUILT), "source": SOURCE,
    }
    if state_schedules is not None:
        from .state_fixed_assets import build_state_schedules
        out["state_schedules"] = build_state_schedules(out, state_schedules)
    if tax_year == 2026:
        out = provisional_2026.mark(out, "f4562", "f4797")
        out["rules_tax_year"] = 2025
    return out


__all__ = ["SCHEMA", "RESULT_SCHEMA", "TAX_YEARS", "CLASSES", "SOURCE", "section_179_part_i",
           "build_ledger", "calculate_asset"]
