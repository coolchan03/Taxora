"""Mississippi individual (Form 80-105) and corporate income/franchise tax entry points.

Rule: no rate or line text is used unless a reviewed package pinned to the printed
year-specific form and instructions exists for that tax year. PINNED_PACKAGES is empty:
no 2025 Mississippi package has been verified yet. Until then every calculation is
refused with diagnostics. Nothing falls back to another year or another form.
"""
from decimal import Decimal, ROUND_HALF_UP

PINNED_PACKAGES: dict = {}

INDIVIDUAL_FORM = "80-105"
CORPORATE_FORM = "83-105"


class MSRefused(ValueError):
    pass


def _diagnostics(tax_year, form, kind):
    diags = []
    if tax_year not in PINNED_PACKAGES:
        diags.append(f"No pinned {kind} package for tax year {tax_year}.")
    diags.append(
        f"Form {form} rate and line text must be pinned to the printed {tax_year} "
        "Mississippi Department of Revenue form and instructions before use."
    )
    return diags


def individual_status(tax_year: int) -> dict:
    if tax_year == 2025:
        from .state_ms_individual import SOURCES
        return {
            "jurisdiction": "MS", "kind": "individual", "form": INDIVIDUAL_FORM,
            "tax_year": tax_year, "status": "partially_supported", "computable": True,
            "sources": SOURCES,
            "diagnostics": ["Only resident Form 80-105 printed-line arithmetic is calculated; eligibility, nonresident and amended-return support, full credit and penalty workpapers, print, and filing remain incomplete."],
        }
    diags = _diagnostics(tax_year, INDIVIDUAL_FORM, "individual")
    computable = tax_year in PINNED_PACKAGES
    return {
        "jurisdiction": "MS",
        "kind": "individual",
        "form": INDIVIDUAL_FORM,
        "tax_year": tax_year,
        "status": "supported" if computable else "unverified",
        "computable": computable,
        "diagnostics": diags,
    }


def corporate_status(tax_year: int) -> dict:
    diags = _diagnostics(tax_year, CORPORATE_FORM, "corporate")
    computable = tax_year in PINNED_PACKAGES
    return {
        "jurisdiction": "MS",
        "kind": "corporate",
        "form": CORPORATE_FORM,
        "tax_year": tax_year,
        "status": "supported" if computable else "unverified",
        "computable": computable,
        "diagnostics": diags,
    }


def _require_pin(tax_year, form, kind, pins):
    pkg = (pins if pins is not None else PINNED_PACKAGES).get(tax_year)
    if pkg is None:
        raise MSRefused("; ".join(_diagnostics(tax_year, form, kind)))
    return pkg


def individual_income_tax(tax_year: int, taxable_income, pins=None) -> dict:
    pkg = _require_pin(tax_year, INDIVIDUAL_FORM, "individual", pins)
    income = Decimal(str(taxable_income))
    if income < 0:
        raise MSRefused("Taxable income cannot be negative.")
    exempt = Decimal(str(pkg["exempt_first"]))
    rate = Decimal(pkg["rate"])
    excess = max(income - exempt, Decimal("0"))
    tax = (excess * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return {"form": pkg["form"], "tax_year": tax_year, "tax": int(tax)}


def corporate_income_franchise_tax(tax_year: int, base, pins=None) -> dict:
    # No corporate package has a pinned calculation rule yet; always refused unless pinned.
    _require_pin(tax_year, CORPORATE_FORM, "corporate", pins)
    raise MSRefused("Corporate pinned calculation rules are not implemented.")
