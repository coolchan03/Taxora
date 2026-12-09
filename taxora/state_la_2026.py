"""Bounded Louisiana 2026 tax calculations based on current LDR materials.

This module is intentionally independent of the 2025 Louisiana implementation.
It calculates only 2026 individual tax on an already reviewed Louisiana taxable
base and C corporation income tax on an already reviewed state taxable base.
Full individual return arithmetic and S corporation allocations are not inferred.
"""
from decimal import Decimal, ROUND_HALF_UP

from .diagnostics import DiagnosticError, make

YEAR = 2026
INDIVIDUAL_VERSION = "2026.US-LA.individual-income-tax.0.1.0"
CORPORATE_VERSION = "2026.US-LA.corporate-income-tax.0.1.0"
FRANCHISE_VERSION = "2026.US-LA.franchise-tax.0.1.0"
INDIVIDUAL_RATE = Decimal("0.03")
CORPORATE_RATE = Decimal("0.055")
FRANCHISE_TAX = 0

FORM = "Louisiana 2026 tax calculation"
SOURCES = (
    {
        "title": "LDR 2026 IT-540ES instructions",
        "url": "https://dam.ldr.la.gov/taxforms/IT540ESi-2026.pdf",
        "supports": "2026 individual income tax rate of 3%; estimated-tax worksheet only, not an annual return.",
    },
    {
        "title": "LDR Corporation Income Tax page",
        "url": "https://revenue.louisiana.gov/businesses/widely-used-tax-types/corporate-income-franchise-tax",
        "supports": "5.5% corporate income tax for periods beginning on/after 2025-01-01; franchise tax repeal for periods beginning on/after 2026-01-01.",
    },
    {
        "title": "LDR CIT-620 instructions, 2025 corporation income / 2026 S corporation information return",
        "url": "https://dam.ldr.la.gov/taxforms/Cit620i-2025-revised%204-10-2026%20FINAL.pdf",
        "supports": "2026 S corporation annual information return and shareholder flow-through; C corporation form instructions and return scope.",
    },
    {
        "title": "LDR Revenue Information Bulletin 25-032",
        "url": "https://dam.ldr.la.gov/lawspolicies/RIB%2025-032-S%20corp.%20changes.pdf",
        "supports": "2026 S corporation flow-through, informational filing, composite filing and alternative PTE election boundaries.",
    },
    {
        "title": "LDR 2026 individual forms index",
        "url": "https://revenue.louisiana.gov/tax-forms/individuals/?tax_type=individual&years=2026",
        "supports": "2026 index lists IT-540ES but the annual IT-540/IT-540B forms are 2025 forms.",
    },
    {
        "title": "LDR franchise tax repeal FAQ",
        "url": "https://revenue.louisiana.gov/tax-education-and-faqs/faqs/income-tax-reform/is-the-corporation-franchise-tax-repealed/",
        "supports": "Franchise tax repealed for franchise tax periods beginning on/after 2026-01-01.",
    },
)


class Louisiana2026Error(DiagnosticError):
    """Structured refusal for unsupported Louisiana 2026 tax computations."""

    def __init__(self, message, *, form=FORM, line="input", fix="Correct the reviewed Louisiana 2026 input and recalculate."):
        super().__init__(make("blocker", form, line, message, fix))


def _whole_dollars(value, line, *, nonnegative=True):
    if type(value) is not int:
        raise Louisiana2026Error(
            f"{line} must be an integer whole-dollar amount.", line=line,
            fix=f"Enter the reviewed whole-dollar amount for {line}.",
        )
    if nonnegative and value < 0:
        raise Louisiana2026Error(
            f"{line} cannot be negative.", line=line,
            fix=f"Enter zero or a nonnegative reviewed amount for {line}.",
        )
    return value


def _rounded_tax(base, rate):
    return int((Decimal(base) * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def individual_tax_2026(taxable_income):
    """Calculate 3% tax on a reviewed 2026 Louisiana taxable-income base.

    The caller supplies the taxable base after all applicable Louisiana sourcing,
    deductions, exemptions and adjustments. This function does not derive it.
    """
    base = _whole_dollars(taxable_income, "reviewed Louisiana taxable income", nonnegative=False)
    if base < 0:
        raise Louisiana2026Error(
            "The reviewed Louisiana taxable-income base cannot be negative.", line="taxable income",
            fix="Resolve Louisiana income, deductions and sourcing on the applicable return before calculating tax.",
        )
    return {
        "tax_year": YEAR,
        "taxable_income": base,
        "rate": str(INDIVIDUAL_RATE),
        "tax": _rounded_tax(base, INDIVIDUAL_RATE),
        "calculation_scope": "tax on caller-supplied taxable income only",
        "source_evidence": SOURCES,
        "can_file": False,
    }


def corporate_tax_2026(period_start_year, entity_type, taxable_income):
    """Calculate 2026 C corporation tax; refuse S corporation entity tax.

    ``taxable_income`` is the reviewed Louisiana corporate taxable-income base,
    not federal income or an automatically derived Louisiana allocation.
    ``entity_type`` must be ``c_corporation`` or ``s_corporation``.
    """
    if type(period_start_year) is not int or period_start_year != YEAR:
        raise Louisiana2026Error(
            "This rule covers only tax periods beginning in calendar year 2026.",
            form="Louisiana CIT-620", line="tax period",
            fix="Use the rule package matching the period start year; this function accepts 2026 only.",
        )
    if entity_type not in ("c_corporation", "s_corporation"):
        raise Louisiana2026Error(
            "Entity type must be c_corporation or s_corporation.", form="Louisiana CIT-620",
            line="entity type", fix="Confirm federal entity classification and select the matching Louisiana treatment.",
        )
    if entity_type == "s_corporation":
        raise Louisiana2026Error(
            "For periods beginning on or after January 1, 2026, an S corporation files an information return and its items flow through to shareholders; entity tax is not calculated here.",
            form="Louisiana CIT-620", line="S corporation information return",
            fix="Report shareholder-level items using the applicable individual or fiduciary return; implement a separate reviewed workflow for composite or PTE elections.",
        )
    base = _whole_dollars(taxable_income, "CIT-620 reviewed Louisiana taxable income", nonnegative=False)
    tax = _rounded_tax(max(0, base), CORPORATE_RATE)
    return {
        "period_start_year": YEAR,
        "entity_type": entity_type,
        "taxable_income": base,
        "negative_taxable_income": base < 0,
        "rate": str(CORPORATE_RATE),
        "income_tax": tax,
        "franchise_tax": FRANCHISE_TAX,
        "source_evidence": SOURCES,
        "can_file": False,
    }


def s_corporation_treatment_2026(period_start_year=YEAR):
    """Return the 2026 S corporation filing treatment without calculating shares."""
    if type(period_start_year) is not int or period_start_year != YEAR:
        raise Louisiana2026Error(
            "S corporation flow-through treatment is pinned here only for periods beginning in 2026.",
            form="Louisiana CIT-620", line="tax period",
            fix="Use the guidance applicable to the period start year.",
        )
    return {
        "period_start_year": YEAR,
        "entity_income_tax": False,
        "annual_information_return": True,
        "items_flow_through_to_shareholders": True,
        "composite_return_available_for_nonresident_shareholders": True,
        "composite_and_pte_election_mutually_exclusive": True,
        "source_evidence": SOURCES,
        "can_file": False,
    }


def franchise_tax_2026(period_start_year):
    """Return repealed franchise tax amount for a 2026-start period only."""
    if type(period_start_year) is not int or period_start_year != YEAR:
        raise Louisiana2026Error(
            "Franchise tax repeal applies to periods beginning on or after January 1, 2026; this bounded function covers 2026 starts only.",
            form="Louisiana corporation franchise tax", line="tax period",
            fix="Use the franchise tax rules applicable to the period start year.",
        )
    return {
        "period_start_year": YEAR,
        "franchise_tax": 0,
        "status": "repealed",
        "source_evidence": SOURCES,
    }


def individual_return_2026(*_args, **_kwargs):
    """Refuse complete-return arithmetic because no annual 2026 IT-540 is published."""
    raise Louisiana2026Error(
        "LDR's 2026 individual forms index lists an estimated-tax voucher but only 2025 annual IT-540/IT-540B returns; 2026 return lines, deductions and credits are not sufficiently published here to calculate a complete return.",
        form="Louisiana IT-540", line="2026 return scope",
        fix="Wait for the official 2026 annual return and instructions, or supply a reviewed taxable-income base to individual_tax_2026.",
    )
