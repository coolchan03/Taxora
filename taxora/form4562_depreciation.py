"""2025 Form 4562 Part III workpaper: regular MACRS (GDS, half-year) per reviewed asset.

Scope: reviewed asset inventory, one GDS half-year recovery class per asset,
business-use percentage applied to basis before depreciation. No Section 179,
bonus, ADS, listed-property limits, mid-quarter convention, or dispositions.
Amounts are exact cents from macrs.schedule (Decimal, half-up per year).
Source: IRS Publication 946 (2025), Appendix A Tables A-1 to A-5,
https://www.irs.gov/pub/irs-pdf/p946.pdf. MACRS table values are checked against
the published percentages in tests/test_macrs.py. The PDF is not yet in the local
2025 reference cache, so the source hash pin remains open.
"""
from decimal import Decimal, ROUND_HALF_UP
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from . import macrs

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


def _year_index(tax_year, placed_year, periods):
    """Recovery year number for the tax year, or None if not depreciated that year."""
    index = tax_year - placed_year + 1
    if index < 1 or index > periods + 1:
        return None
    return index


def calculate(q):
    shape(q, ROOT)
    if q["schema"] != SCHEMA or type(q["tax_year"]) is not int or q["tax_year"] != 2025:
        raise WorkpaperError("Only reviewed 2025 Form 4562 Part III inputs are supported.")
    for k in ("client_id", "return_id", "revision_id"):
        ident(q[k])
    shape(q["scope"], SCOPE)
    for k in SCOPE:
        reviewed(q["scope"][k])
    assets = rows(q["assets"], limit=500)
    if not assets:
        raise WorkpaperError("At least one reviewed depreciable asset is required.")
    seen = set()
    out_assets = []
    total = Decimal("0.00")
    for raw in assets:
        shape(raw, ASSET)
        asset_id = ident(raw["asset_id"])
        if asset_id in seen:
            raise WorkpaperError("Duplicate asset identifier.")
        seen.add(asset_id)
        if type(raw["description"]) is not str or not raw["description"].strip() or len(raw["description"]) > 200:
            raise WorkpaperError("Asset description required (1-200 characters).")
        basis_cents = cents(raw["basis"])
        pct = raw["business_use_percent"]
        if type(pct) is not int or not 1 <= pct <= 100:
            raise WorkpaperError("Business-use percent must be an integer from 1 to 100.")
        placed = raw["placed_in_service_year"]
        if type(placed) is not int or not 1900 <= placed <= 2100:
            raise WorkpaperError("Placed-in-service year must be a plausible calendar year.")
        periods = raw["recovery_years"]
        try:
            macrs.rates(periods)
        except macrs.MacrsError:
            raise WorkpaperError("Unsupported MACRS recovery period.") from None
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
