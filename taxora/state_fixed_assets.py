"""State fixed-asset depreciation schedules built from the reviewed federal ledger.

Pennsylvania (PA) is built for tax year 2025 from pinned official sources:
- 2025 Pennsylvania Personal Income Tax Return Instructions (PA-40 IN), page 9,
  "DIFFERENCES BETWEEN PA PIT AND IRS -> Depreciation - PA Limitations":
  PA PIT does not follow any federal bonus depreciation election; ACRS, MACRS and
  IRC section 179 are allowed to the extent allowed under the IRC version in effect
  when the property was placed in service (or section 179 as amended to Jan. 1,
  1997, if earlier), but no other accelerated method. 72 P.S. 7303(a.3).
- Instructions for PA-40 Schedule C (PA-40 C IN), "REGULAR DEPRECIATION" and
  "SECTION 179 EXPENSE": PA requires straight-line depreciation when an asset's PA
  basis differs from its federal basis. Act 53 of 2022 makes the PA section 179
  dollar limit match the federal limit for property placed in service on or after
  January 1, 2023. The 2025 limit therefore follows the federal ledger for 2025
  placed property.
- PA Schedule C-2, "Depreciation": the printed note repeats that PA does not allow
  federal bonus depreciation and that straight-line depreciation is required when
  federal and PA bases differ.

Scope of the PA schedule:
- Supports personal property placed in service in the tax year (2025) and real
  property placed in service in 2025 with no federal bonus (the federal ledger does
  not allow a special allowance on real property).
- Uses the federal ledger's business cost, section 179 amount, special allowance,
  recovery period and convention. When federal bonus depreciation creates a basis
  difference, PA regular depreciation is straight-line over the same recovery period
  and convention on the PA basis (business cost less the conforming PA section 179).
  The schedule states this carry-forward convention and tells the reviewer to check
  PA Schedule C-2. When there is no basis difference, PA depreciation equals the
  federal current depreciation because the federal method is allowed under the
  pinned PA rule.
- Refuses prior-year assets because the federal ledger does not split prior federal
  bonus depreciation or prior PA basis; refuses listed property and dispositions;
  refuses 2026 because 2026 PA state rules are not pinned; and refuses states other
  than PA. These refusals keep the schedule from guessing a state adjustment.

This is a state adjustment workpaper, not a PA return and not a filing copy.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.money import money
from taxora.release_scope import require_state_package

SCHEMA = "taxora/state-fixed-assets/1"
SUPPORTED_STATES = ("PA",)
STATE_NAMES = {"PA": "Pennsylvania"}
FORM = "PA fixed-asset schedule"
CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# Pinned official 2025 PA sources (data/pa-2025-sources-sha256.json).
SOURCES = {
    "2025_pa-40in.pdf": "e8996504a4302a65055e697ba6301a3e41a411a4802645a5fc5f653f7538c172",
    "c.pdf": "520555065fec4b85f757fa5cd2f3564c507464954553e376d1922bc7a75b8098",
}
OFFICIAL_URLS = {
    "2025_pa-40in.pdf": "https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/formsforindividuals/pit/documents/2025/2025_pa-40in.pdf",
    "c.pdf": "https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/formsforindividuals/pit/documents/pa-40c.pdf",
}
SOURCE = (
    "2025 PA-40 IN page 9 (Depreciation - PA Limitations); Instructions for PA-40 "
    "Schedule C (Regular Depreciation; Section 179 Expense); PA Schedule C-2 note"
)
REVIEW_NOTES = (
    "PA Schedule C-2 workpaper only, not a PA return or filing copy.",
    "The federal bonus depreciation add-back follows the pinned 2025 PA-40 IN page 9 rule.",
    "PA uses the federal convention (half-year or mid-quarter) and recovery period for the "
    "straight-line schedule when PA basis differs from federal basis; verify the convention "
    "on PA Schedule C-2.",
    "Prior-year assets, listed property and dispositions are refused because the federal "
    "ledger does not carry the PA basis and prior PA depreciation needed to adjust them.",
)


def _fmt(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _dec(value, line, label):
    if type(value) is bool or value is None:
        raise refuse(FORM, line, f"{label} is missing or not an amount.", f"Use a reviewed amount for {label.lower()}.")
    try:
        amount = money(str(value))
    except ValueError:
        raise refuse(FORM, line, f"{label} is not an amount with at most two decimals.",
                     f"Use a reviewed amount for {label.lower()}.") from None
    return amount


def _period(value, line, label):
    if type(value) is bool or value is None or type(value) not in (int, float, Decimal, str):
        raise refuse(FORM, line, f"{label} must be a number.", f"Use the recovery period from the federal ledger.")
    try:
        period = Decimal(str(value))
    except Exception:
        raise refuse(FORM, line, f"{label} must be a number.", f"Use the recovery period from the federal ledger.") from None
    if not period.is_finite() or period <= 0:
        raise refuse(FORM, line, f"{label} must be more than zero.", f"Use a positive recovery period from the federal ledger.")
    return period


def _first_year_straight_line(basis: Decimal, period: Decimal, convention: str, asset_id: str) -> Decimal:
    """First-year PA straight-line depreciation on the PA basis.

    The 2025 PA instructions require straight-line when the PA basis differs from
    federal basis, but do not print a separate convention. The reviewed federal
    convention (half-year or mid-quarter) and recovery period are carried forward.
    """
    fractions = {
        "half_year": Decimal("0.5"),
        "mid_quarter_q1": Decimal("0.875"),
        "mid_quarter_q2": Decimal("0.625"),
        "mid_quarter_q3": Decimal("0.375"),
        "mid_quarter_q4": Decimal("0.125"),
    }
    if convention not in fractions:
        raise refuse(FORM, "Schedule C-2", f"Asset {asset_id}: convention {convention!r} is not supported for the PA straight-line schedule.",
                     "Use half-year or mid-quarter personal property; real property stays on the federal straight-line path.")
    return (basis / period * fractions[convention]).quantize(CENT, rounding=ROUND_HALF_UP)


def pennsylvania_schedule(ledger_result) -> dict:
    """Build the PA Schedule C-2 adjustment workpaper from a federal ledger result.

    Positive net_adjustment is a PA add-back to income (federal depreciation exceeds
    PA depreciation). A negative net_adjustment is a PA subtraction.
    """
    require_state_package("PA")
    if type(ledger_result) is not dict or type(ledger_result.get("assets")) not in (list, tuple):
        raise refuse(FORM, "Ledger", "Give a fixed-asset ledger result from build_ledger().",
                     "Build the federal fixed-asset ledger first, then request the PA schedule.")
    tax_year = ledger_result.get("tax_year")
    if tax_year != 2025:
        raise refuse(FORM, "Tax year",
                     "The PA state fixed-asset schedule is built for tax year 2025 only; 2026 PA state rules are not pinned.",
                     "Use tax year 2025, or add pinned 2026 PA rules before building a 2026 PA schedule.")
    assets = ledger_result["assets"]
    if not assets:
        raise refuse(FORM, "Assets", "The ledger has no assets for the PA schedule.",
                     "Add at least one reviewed asset to the federal ledger.")

    elected = sum((_dec(a.get("section_179"), "Schedule C-2", f"Asset {a.get('asset_id')} section 179") for a in assets), ZERO)
    allowed_text = (ledger_result.get("section_179_part_i") or {}).get("lines", {}).get("12")
    if allowed_text is not None:
        allowed = _dec(allowed_text, "Schedule C-2", "Section 179 allowed")
        if allowed < elected:
            raise refuse(FORM, "Schedule C-2",
                         "The federal ledger's section 179 allowed amount is less than the elected section 179 cost; the PA schedule needs a reviewed asset-by-asset allocation.",
                         "Limit the elected section 179 to the allowed amount, or allocate the allowed section 179 before building the PA schedule.")

    rows = []
    totals = {"federal_total_depreciation": ZERO, "pa_total_deduction": ZERO,
              "pa_addback": ZERO, "pa_subtraction": ZERO, "net_adjustment": ZERO}
    for entry in assets:
        if type(entry) is not dict:
            raise refuse(FORM, "Assets", "Each federal ledger asset must be a mapping.",
                         "Pass the ledger result from build_ledger() without edits to its asset rows.")
        aid = str(entry.get("asset_id") or "ASSET")
        placed = entry.get("placed_in_service")
        placed_year = None
        if isinstance(placed, str) and len(placed) >= 4 and placed[:4].isdigit():
            placed_year = int(placed[:4])
        if entry.get("status") == "not_placed":
            rows.append({"asset_id": aid, "description": entry.get("description", ""),
                         "status": "not_placed", "federal_total_depreciation": "0.00",
                         "pa_total_deduction": "0.00", "pa_addback": "0.00",
                         "pa_subtraction": "0.00", "net_adjustment": "0.00",
                         "note": "Placed in service after the tax year; no 2025 PA depreciation."})
            continue
        if placed_year != 2025:
            raise refuse(FORM, "Schedule C-2",
                         f"Asset {aid} was placed in service before 2025; the federal ledger does not give its PA prior basis or prior PA depreciation, so the PA schedule can't compute its 2025 adjustment from federal ledger facts alone.",
                         "Prepare the prior PA basis and prior PA depreciation outside this schedule, or build the PA schedule for the placed-in-service year.")
        if entry.get("disposition") is not None or entry.get("status") == "disposed":
            raise refuse(FORM, "Schedule C-2",
                         f"Asset {aid} was disposed of; the PA basis and disposition adjustment are not built from the federal ledger.",
                         "Compute the PA disposition basis and gain or loss separately from the pinned PA Schedule D rules.")
        if entry.get("listed_property") is not None:
            raise refuse(FORM, "Schedule C-2",
                         f"Asset {aid} is listed property; PA listed-property limits are not built in this schedule.",
                         "Keep this asset out of the PA schedule and check it against the pinned PA instructions.")
        if entry.get("section_179_recapture") is not None or entry.get("listed_property_recapture") is not None:
            raise refuse(FORM, "Schedule C-2",
                         f"Asset {aid} has a recapture item; the PA recapture basis is not built from the federal ledger.",
                         "Review the PA recapture and basis adjustment separately.")

        cost = _dec(entry.get("business_cost"), "Schedule C-2", f"Asset {aid} business cost")
        s179 = _dec(entry.get("section_179"), "Schedule C-2", f"Asset {aid} section 179")
        bonus = _dec(entry.get("special_allowance"), "Schedule C-2", f"Asset {aid} special allowance")
        federal_regular = _dec(entry.get("current_macrs"), "Schedule C-2", f"Asset {aid} federal current depreciation")
        if cost < s179:
            raise refuse(FORM, "Schedule C-2", f"Asset {aid} section 179 is more than its business cost.",
                         "Correct the section 179 amount or business cost.")
        if bonus > cost - s179:
            raise refuse(FORM, "Schedule C-2", f"Asset {aid} bonus depreciation is more than cost less section 179.",
                         "Correct the special allowance or section 179 amount.")
        federal_total = s179 + bonus + federal_regular
        basis_differs = bonus > 0
        if basis_differs:
            if entry.get("property_kind", "personal") != "personal":
                raise refuse(FORM, "Schedule C-2", f"Asset {aid} has a bonus depreciation basis difference on real property; the PA schedule supports only personal property with bonus.",
                             "Review the real property PA basis manually against PA Schedule C-2.")
            if entry.get("method") != "GDS":
                raise refuse(FORM, "Schedule C-2", f"Asset {aid} has a bonus depreciation basis difference under {entry.get('method')!r}; the PA straight-line schedule expects GDS personal property.",
                             "Review the asset under the pinned PA Schedule C-2 rules.")
            period = _period(entry.get("recovery_years"), "Schedule C-2", f"Asset {aid} recovery period")
            convention = str(entry.get("convention") or "")
            pa_basis = cost - s179
            pa_regular = _first_year_straight_line(pa_basis, period, convention, aid)
            pa_method = f"straight_line_{convention}"
            pa_basis_text = _fmt(pa_basis)
        else:
            pa_regular = federal_regular
            pa_method = "same_as_federal"
            pa_basis_text = _fmt(cost - s179)
        pa_total = s179 + pa_regular
        difference = federal_total - pa_total
        addback = difference if difference > 0 else ZERO
        subtraction = -difference if difference < 0 else ZERO
        rows.append({
            "asset_id": aid, "description": entry.get("description", ""), "status": "computed",
            "federal_business_cost": _fmt(cost),
            "federal_section_179": _fmt(s179),
            "federal_bonus_depreciation": _fmt(bonus),
            "federal_regular_depreciation": _fmt(federal_regular),
            "federal_total_depreciation": _fmt(federal_total),
            "pa_basis": pa_basis_text,
            "pa_method": pa_method,
            "pa_regular_depreciation": _fmt(pa_regular),
            "pa_section_179": _fmt(s179),
            "pa_total_deduction": _fmt(pa_total),
            "pa_basis_differs_from_federal": basis_differs,
            "pa_addback": _fmt(addback),
            "pa_subtraction": _fmt(subtraction),
            "net_adjustment": _fmt(difference),
            "source": SOURCE,
        })
        totals["federal_total_depreciation"] += federal_total
        totals["pa_total_deduction"] += pa_total
        totals["pa_addback"] += addback
        totals["pa_subtraction"] += subtraction
        totals["net_adjustment"] += difference

    out_totals = {k: _fmt(v) for k, v in totals.items()}
    return {
        "schema": SCHEMA, "state": "PA", "state_name": STATE_NAMES["PA"],
        "tax_year": 2025, "status": "workpaper", "not_a_return": True,
        "rows": rows, "totals": out_totals,
        "pa_schedule_c_candidates": {
            "line_13a_regular_depreciation": _fmt(sum((_dec(r.get("pa_regular_depreciation", "0"), "Schedule C", "PA regular") for r in rows if r.get("status") == "computed"), ZERO)),
            "line_13b_section_179": _fmt(sum((_dec(r.get("pa_section_179", "0"), "Schedule C", "PA section 179") for r in rows if r.get("status") == "computed"), ZERO)),
            "note": "PA Schedule C lines 13a and 13b candidates from the PA Schedule C-2 workpaper; not a complete Schedule C.",
        },
        "review_notes": list(REVIEW_NOTES), "sources": dict(SOURCES),
        "official_urls": dict(OFFICIAL_URLS), "source": SOURCE,
    }


def build_state_schedules(ledger_result, states):
    """Return one state schedule per requested state; only PA is built."""
    if states is None:
        return []
    if isinstance(states, str):
        states = (states,)
    if type(states) not in (list, tuple):
        raise refuse(FORM, "State schedules", "Give a state code or a list of state codes.",
                     "Use state code PA, or leave state_schedules empty.")
    seen = set()
    out = []
    for raw in states:
        if type(raw) is not str or not raw.strip():
            raise refuse(FORM, "State schedules", "Each state schedule needs a two-letter state code.",
                         "Use state code PA.")
        code = raw.strip().upper()
        if code in seen:
            raise refuse(FORM, "State schedules", f"State {code} is listed twice.",
                         "List each state once.")
        seen.add(code)
        if code not in SUPPORTED_STATES:
            raise refuse(FORM, "State schedules",
                         f"State schedule {code} is not built; the pinned 2025 rule set currently covers only PA.",
                         "Request state_schedules=('PA',) only; other states remain not_built.")
        out.append(pennsylvania_schedule(ledger_result))
    return out


__all__ = ["SCHEMA", "SUPPORTED_STATES", "STATE_NAMES", "SOURCES", "OFFICIAL_URLS", "SOURCE",
           "pennsylvania_schedule", "build_state_schedules"]
