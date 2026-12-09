"""2025 Form 4562 Part III workpaper: regular MACRS (GDS, half-year) per reviewed asset.

Scope: reviewed asset inventory, one GDS half-year recovery class per asset,
business-use percentage applied to basis before depreciation. No Section 179,
bonus, ADS, listed-property limits, mid-quarter convention, or dispositions.
Amounts are exact cents from macrs.schedule (Decimal, half-up per year).
Source: IRS Form 4562 and Publication 946, Table A-1 (values pending verification,
see macrs.py and CLAUDE_PROGRESS.md).
"""
from decimal import Decimal, ROUND_HALF_UP
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from . import macrs
from .diagnostics import DiagnosticError, make

VERSION = "2025.US.4562.part-iii-macrs-gds-hy.1"
SCHEMA = "taxora/reviewed-form4562-macrs/1"
RESULT_SCHEMA = "taxora/form4562-macrs-workpaper/1"
ROOT = ("schema", "tax_year", "client_id", "return_id", "revision_id", "scope", "assets")
SCOPE = ("complete_depreciable_asset_inventory_reviewed",
         "gds_half_year_convention_confirmed",
         "no_section_179_bonus_or_ads_claimed",
         "business_use_percentages_reviewed")
ASSET = ("asset_id", "description", "basis", "business_use_percent", "placed_in_service_year", "recovery_years")
SOURCE = "https://www.irs.gov/instructions/i4562"


class Form4562DepreciationError(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for the reviewed depreciation scope."""


def _refused(line, message, fix):
    raise Form4562DepreciationError(make("blocker", "Form 4562", line, message, fix))


def _year_index(tax_year, placed_year, periods):
    """Recovery year number for the tax year, or None if not depreciated that year."""
    index = tax_year - placed_year + 1
    if index < 1 or index > periods + 1:
        return None
    return index


def calculate(q):
    shape(q, ROOT)
    if q["schema"] != SCHEMA or type(q["tax_year"]) is not int or q["tax_year"] != 2025:
        _refused("Part III", "Only reviewed 2025 Form 4562 Part III inputs are supported.",
                 "Use the reviewed 2025 Part III schema or select a supported depreciation package.")
    for k in ("client_id", "return_id", "revision_id"):
        ident(q[k])
    shape(q["scope"], SCOPE)
    for k in SCOPE:
        reviewed(q["scope"][k])
    assets = rows(q["assets"], limit=500)
    if not assets:
        _refused("Part III", "At least one reviewed depreciable asset is required.",
                 "Add at least one reviewed depreciable asset to the inventory.")
    seen = set()
    out_assets = []
    total = Decimal("0.00")
    for raw in assets:
        shape(raw, ASSET)
        asset_id = ident(raw["asset_id"])
        if asset_id in seen:
            _refused("Part III", "Duplicate asset identifier.", "Give each depreciable asset a unique identifier.")
        seen.add(asset_id)
        if type(raw["description"]) is not str or not raw["description"].strip() or len(raw["description"]) > 200:
            _refused("Part III", "Asset description required (1-200 characters).",
                     "Enter a description from one through 200 characters.")
        basis_cents = cents(raw["basis"])
        pct = raw["business_use_percent"]
        if type(pct) is not int or not 1 <= pct <= 100:
            _refused("Part III", "Business-use percent must be an integer from 1 to 100.",
                     "Enter a whole-number business-use percentage from 1 through 100.")
        placed = raw["placed_in_service_year"]
        if type(placed) is not int or not 1900 <= placed <= 2100:
            _refused("Part III", "Placed-in-service year must be a plausible calendar year.",
                     "Enter a placed-in-service year from 1900 through 2100.")
        periods = raw["recovery_years"]
        try:
            macrs.rates(periods)
        except macrs.MacrsError:
            _refused("Part III", "Unsupported MACRS recovery period.",
                     "Select a reviewed MACRS recovery period supported by the package.")
        depreciable = (Decimal(basis_cents) / Decimal(100) * Decimal(pct) / Decimal(100)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        index = _year_index(q["tax_year"], placed, periods)
        if index is None:
            amount = Decimal("0.00")
        else:
            amount = next(r["amount"] for r in macrs.schedule(depreciable, periods)
                          if r["recovery_year"] == index)
        total += amount
        out_assets.append({
            "asset_id": asset_id,
            "depreciable_basis": usd(int(depreciable * 100)),
            "recovery_year": index,
            "depreciation": f"{amount:.2f}",
        })
    return {
        "schema": RESULT_SCHEMA,
        "version": VERSION,
        "tax_year": q["tax_year"],
        "input_digest": digest(q),
        "assets": out_assets,
        "total_depreciation": f"{total:.2f}",
        "source": SOURCE,
    }


def review_record(record):
    """Validate a reviewed Form 4562 Part III record for desktop integration."""
    if not isinstance(record, dict):
        _refused("Part III", "Form 4562 review must be an object.", "Provide the reviewed asset inventory.")
    return calculate(record)
