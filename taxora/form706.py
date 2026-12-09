"""Reviewed 2025 Form 706 estate workpaper and bounded Part II tax computation.

The calculation is intentionally limited to the arithmetic supported by the
reviewed input package. Part II tax is available when adjusted taxable gifts are
zero and all supported credit, exclusion and payment amounts are explicitly reviewed.
Portability elections, GST tax, lifetime gift-tax workpapers and valuation are
outside this calculation.
"""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from taxora.source_registry import require_verified


_FORM_706_SOURCE = require_verified("f706", 2025)
_FORM_706_INSTRUCTIONS = require_verified("i706", 2025)
SOURCE_EVIDENCE = {
    "form706": {"url": _FORM_706_SOURCE.url, "sha256": _FORM_706_SOURCE.sha256},
    "form706_instructions": {"url": _FORM_706_INSTRUCTIONS.url,
                              "sha256": _FORM_706_INSTRUCTIONS.sha256},
}
CENT = money("0.01")
ZERO = money("0.00")
BASIC_EXCLUSION_2025 = money("13990000.00")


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
            portability_election=False, gst_tax=False, valuation_method=None,
            tax_review=None):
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
    result = {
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
    if tax_review is not None:
        result["estate_tax"] = compute_tax(
            gross_estate=format(gross_total, "f"),
            deductions=format(deduction_total, "f"),
            adjusted_taxable_gifts=format(gifts, "f"),
            tax_review=tax_review,
        )
    return result


TAX_REVIEW_FIELDS = frozenset({
    "state_death_tax_deduction", "dsue_amount", "restored_exclusion_amount",
    "applicable_credit_adjustment", "foreign_death_tax_credit",
    "prior_transfer_credit", "pre1977_gift_tax_credit",
    "canadian_protocol_credit", "prior_payments",
})


UNIFIED_RATE_TABLE = (
    (money("0"), money("0"), money("0.18")),
    (money("10000"), money("1800"), money("0.20")),
    (money("20000"), money("3800"), money("0.22")),
    (money("40000"), money("8200"), money("0.24")),
    (money("60000"), money("13000"), money("0.26")),
    (money("80000"), money("18200"), money("0.28")),
    (money("100000"), money("23800"), money("0.30")),
    (money("150000"), money("38800"), money("0.32")),
    (money("250000"), money("70800"), money("0.34")),
    (money("500000"), money("155800"), money("0.37")),
    (money("750000"), money("248300"), money("0.39")),
    (money("1000000"), money("345800"), money("0.40")),
)


def _unified_rate_tax(amount):
    """2025 Form 706 Table A—Unified Rate Schedule."""
    for threshold, base_tax, rate in reversed(UNIFIED_RATE_TABLE):
        if amount >= threshold:
            return (base_tax + rate * (amount - threshold)).quantize(CENT)
    return ZERO


def compute_tax(*, gross_estate, deductions, adjusted_taxable_gifts, tax_review):
    """Compute bounded 2025 Form 706 Part II tax lines for a no-gift-tax return."""
    gross = _amount("gross estate", gross_estate)
    deductions_amount = _amount("deductions", deductions)
    gifts = _amount("adjusted taxable gifts", adjusted_taxable_gifts)
    if gifts != ZERO:
        _refused("4/7", "Lifetime taxable gifts require the Form 706 Line 4 and Line 7 gift-tax workpapers.",
                 "Reconcile prior Forms 709 and provide the completed Form 706 gift-tax worksheets before computing estate tax.")
    if not isinstance(tax_review, Mapping) or set(tax_review) != TAX_REVIEW_FIELDS:
        _refused("Part II", "Form 706 tax review must provide every supported deduction, exclusion, credit, and payment amount.",
                 "Provide all nine reviewed Form 706 Part II tax-review amounts, entering zero explicitly when none apply.")
    values = {name: _amount(f"Part II {name}", tax_review[name])
              for name in TAX_REVIEW_FIELDS}
    if values["applicable_credit_adjustment"] > money("6000"):
        _refused("10", "The Form 706 applicable-credit adjustment cannot exceed $6,000.",
                 "Enter the reviewed adjustment allowed on Form 706 line 10, capped at $6,000.")
    taxable_before_state_tax = max(gross - deductions_amount, ZERO)
    state_tax_deduction = values["state_death_tax_deduction"]
    if state_tax_deduction > taxable_before_state_tax:
        _refused("3b", "State death tax deduction cannot exceed the taxable estate before that deduction.",
                 "Reconcile the state death tax deduction to Form 706 line 3a.")
    l = {"1": gross,
         "2": deductions_amount,
         "3a": taxable_before_state_tax,
         "3b": state_tax_deduction,
         "4": gifts,
         "7": ZERO,
         "9a": BASIC_EXCLUSION_2025,
         "9b": values["dsue_amount"],
         "9c": values["restored_exclusion_amount"],
         "10": values["applicable_credit_adjustment"],
         "13": values["foreign_death_tax_credit"],
         "14": values["prior_transfer_credit"],
         "15": values["pre1977_gift_tax_credit"],
         "16": values["canadian_protocol_credit"],
         "19": ZERO,
         "21": values["prior_payments"]}
    l["3c"] = l["3a"] - l["3b"]
    l["5"] = l["3c"] + l["4"]
    l["6"] = _unified_rate_tax(l["5"])
    l["8"] = max(l["6"] - l["7"], ZERO)
    l["9d"] = l["9a"] + l["9b"] + l["9c"]
    l["9e"] = _unified_rate_tax(l["9d"])
    l["11"] = max(l["9e"] - l["10"], ZERO)
    l["12"] = max(l["8"] - l["11"], ZERO)
    l["17"] = l["13"] + l["14"] + l["15"] + l["16"]
    l["18"] = max(l["12"] - l["17"], ZERO)
    l["20"] = l["18"] + l["19"]
    l["22"] = max(l["20"] - l["21"], ZERO)
    l["23a"] = max(l["21"] - l["20"], ZERO)
    return {line: amount for line, amount in l.items()}

def review_record(record):
    """Validate and calculate a reviewed Form 706 record."""
    required={"tax_year","gross_estate","deductions","adjusted_taxable_gifts",
              "portability_election","gst_tax","valuation_method"}
    if not isinstance(record, dict) or frozenset(record) not in {
            frozenset(required), frozenset(required | {"tax_review"})}:
        raise Form706DiagnosticError(make("blocker", "Form 706", "review record",
            "Form 706 review requires all bounded estate-workpaper fields.",
            "Provide estate categories, deductions, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
