"""Reviewed 2025 Form 706 gross-estate and taxable-estate workpaper.

The calculation is intentionally limited to the arithmetic supported by the
reviewed input package.  It does not estimate valuation, the unified credit,
portability, GST tax, or the final estate-tax liability.
"""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class Form706DiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 706 inputs."""


GROSS_ESTATE_CATEGORIES = (
    "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
    "business_interests", "transfers", "annuities", "trusts", "other_property",
)
DEDUCTION_CATEGORIES = (
    "debts", "mortgages", "funeral_expenses", "administration_expenses",
    "charitable_deduction", "marital_deduction", "other_deductions",
)


def _refused(line, message, fix):
    raise Form706DiagnosticError(make("blocker", "Form 706", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, f"Missing Form 706 amount for {line}.",
                 "Enter a reviewed dollar amount; enter zero explicitly when applicable.")
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        _refused(line, f"Invalid Form 706 amount: {exc}",
                 "Enter a valid reviewed dollar amount.")
    if amount < 0:
        _refused(line, "Form 706 amounts cannot be negative.",
                 "Reconcile the reviewed estate schedule before calculating the return.")
    return amount


def _category_totals(line, categories, values):
    if not isinstance(values, Mapping) or set(values) != set(categories):
        _refused(line, f"Form 706 {line} must contain exactly the reviewed categories.",
                 "Provide every reviewed category and enter zero explicitly where applicable.")
    result = {category: _amount(f"{line} {category}", values[category])
              for category in categories}
    return result, sum(result.values(), money("0"))


def compute(*, tax_year, gross_estate, deductions, adjusted_taxable_gifts,
            portability_election=False, gst_tax=False, valuation_method=None):
    """Compute gross estate and taxable estate from reviewed line inputs."""
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 706 rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if portability_election:
        _refused("portability", "Portability and the DSUE amount are outside this workpaper.",
                 "Complete the portability calculation and applicable surviving-spouse inputs.")
    if gst_tax:
        _refused("GST tax", "Generation-skipping transfer tax is outside this workpaper.",
                 "Complete the GST tax schedules before filing Form 706.")
    if valuation_method not in (None, "reviewed_fair_market_value"):
        _refused("valuation", "The selected Form 706 valuation method is unsupported.",
                 "Provide reviewed fair-market-value amounts or complete the alternate-valuation review.")
    estate, gross_total = _category_totals("gross estate", GROSS_ESTATE_CATEGORIES, gross_estate)
    deduction_values, deduction_total = _category_totals("deductions", DEDUCTION_CATEGORIES, deductions)
    gifts = _amount("adjusted taxable gifts", adjusted_taxable_gifts)
    taxable_estate = max(gross_total - deduction_total, money("0"))
    return {
        "tax_year": tax_year,
        "gross_estate": estate,
        "gross_estate_total": gross_total,
        "deductions": deduction_values,
        "deductions_total": deduction_total,
        "adjusted_taxable_gifts": gifts,
        "taxable_estate": taxable_estate,
        "taxable_base_before_credits": taxable_estate + gifts,
        "return_complete": False,
    }

def review_record(record):
    """Validate and calculate a reviewed Form 706 record."""
    required={"tax_year","gross_estate","deductions","adjusted_taxable_gifts",
              "portability_election","gst_tax","valuation_method"}
    if not isinstance(record, dict) or set(record) != required:
        raise Form706DiagnosticError(make("blocker", "Form 706", "review record",
            "Form 706 review requires all bounded estate-workpaper fields.",
            "Provide estate categories, deductions, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
