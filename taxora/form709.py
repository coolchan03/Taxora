"""Reviewed 2025 Form 709 annual-exclusion and bounded gift-tax workpaper.

This is a deliberately bounded computation: it handles ordinary present-
interest gifts grouped by donee and calculates the gifts remaining after the
annual exclusion. With an explicit tax review, it computes cumulative gift
tax, unified credit, reviewed prior-period credit, foreign gift-tax credit and
payment balance. GST tax, gift splitting and special valuation rules are refused.
"""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from taxora.form706 import unified_rate_tax
from taxora.source_registry import require_verified


_FORM_709_SOURCE = require_verified("f709", 2025)
_FORM_709_INSTRUCTIONS = require_verified("i709", 2025)
SOURCE_EVIDENCE = {
    "form709": {"url": _FORM_709_SOURCE.url, "sha256": _FORM_709_SOURCE.sha256},
    "form709_instructions": {"url": _FORM_709_INSTRUCTIONS.url,
                             "sha256": _FORM_709_INSTRUCTIONS.sha256},
}


class Form709DiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 709 inputs."""


ANNUAL_EXCLUSION_2025 = money("19000.00")
BASIC_EXCLUSION_2025 = money("13990000.00")
TAX_REVIEW_FIELDS = frozenset({
    "prior_taxable_gifts", "prior_period_credit", "specific_exemption_adjustment",
    "dsue_amount", "restored_exclusion_amount",
    "foreign_gift_tax_credit", "extension_payments",
})


def _refused(line, message, fix):
    raise Form709DiagnosticError(make("blocker", "Form 709", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, f"Missing Form 709 amount for {line}.",
                 "Enter a reviewed dollar amount; enter zero explicitly when applicable.")
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        _refused(line, f"Invalid Form 709 amount: {exc}",
                 "Enter a valid reviewed dollar amount.")
    if amount < 0:
        _refused(line, "Form 709 gift amounts cannot be negative.",
                 "Reconcile the gift value to a nonnegative reviewed amount.")
    return amount


def compute(*, tax_year, gifts, gift_splitting=False, future_interest=False,
            gst_allocations=None, tax_review=None):
    """Compute reviewed 2025 present-interest gifts and optional Part II tax.

    ``gifts`` is a mapping of stable donee identifiers to reviewed gift
    amounts.  A donee's gifts are aggregated before applying one annual
    exclusion, matching the per-donee nature of the rule.
    """
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 709 rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if not isinstance(gifts, Mapping) or not gifts:
        _refused("gifts", "Form 709 gifts must be a nonempty donee-to-amount mapping.",
                 "Enter each donee and the reviewed total present-interest gift for that donee.")
    if gift_splitting:
        _refused("gift splitting", "Gift splitting is outside this Form 709 workpaper.",
                 "Complete the spouse-consent and gift-splitting computation before filing.")
    if future_interest:
        _refused("present interest", "Future-interest gifts are outside this annual-exclusion path.",
                 "Review the applicable Form 709 instructions for the gift interest type.")
    if gst_allocations not in (None, {}, []):
        _refused("GST allocation", "Generation-skipping transfer allocations are not implemented.",
                 "Complete the GST allocation and Schedule D computation before filing.")
    rows = []
    total_gifts = money("0")
    taxable_gifts = money("0")
    for donee, raw_amount in gifts.items():
        if not isinstance(donee, str) or not donee.strip():
            _refused("donee", "Each Form 709 gift must identify a donee.",
                     "Provide a stable nonblank donee identifier for each gift total.")
        amount = _amount(f"gift to {donee}", raw_amount)
        taxable = max(amount - ANNUAL_EXCLUSION_2025, money("0"))
        total_gifts += amount
        taxable_gifts += taxable
        rows.append({"donee": donee, "gift": amount,
                     "annual_exclusion": min(amount, ANNUAL_EXCLUSION_2025),
                     "taxable_gift": taxable})
    result = {"tax_year": tax_year, "annual_exclusion": ANNUAL_EXCLUSION_2025,
              "donees": rows, "total_gifts": total_gifts,
              "total_taxable_gifts_after_exclusion": taxable_gifts,
              "return_complete": False}
    if tax_review is not None:
        result["gift_tax"] = compute_tax(taxable_gifts, tax_review)
    return result


def compute_tax(taxable_gifts, tax_review):
    """Compute Form 709 Part II with reviewed prior gift and credit history."""
    if not isinstance(tax_review, Mapping) or set(tax_review) != TAX_REVIEW_FIELDS:
        _refused("Part II", "Form 709 tax review must provide the bounded credit, exclusion, and payment amounts.",
                 "Provide all seven reviewed Form 709 tax-review amounts, entering zero explicitly where applicable.")
    values = {name: _amount(f"Part II {name}", tax_review[name])
              for name in TAX_REVIEW_FIELDS}
    l = {
        "1": taxable_gifts,
        "2": values["prior_taxable_gifts"],
        "7": unified_rate_tax(BASIC_EXCLUSION_2025 + values["dsue_amount"] +
                               values["restored_exclusion_amount"]),
        "8": values["prior_period_credit"],
        "10": values["specific_exemption_adjustment"],
        "13": values["foreign_gift_tax_credit"],
        "16": money("0"),
        "18": values["extension_payments"],
    }
    l["3"] = l["1"] + l["2"]
    l["4"] = unified_rate_tax(l["3"])
    l["5"] = unified_rate_tax(l["2"])
    l["6"] = max(l["4"] - l["5"], money("0"))
    if l["10"] > money("6000"):
        _refused("10", "The specific-exemption credit adjustment cannot exceed $6,000.",
                 "Enter 20% of the reviewed pre-1977 specific exemption, capped at $6,000.")
    if l["8"] > l["7"]:
        _refused("8", "Prior-period credit cannot exceed the reviewed applicable credit amount.",
                 "Reconcile Schedule B credit used in prior periods to the total applicable credit on line 7.")
    l["9"] = max(l["7"] - l["8"], money("0"))
    l["11"] = max(l["9"] - l["10"], money("0"))
    l["12"] = min(l["6"], l["11"])
    l["14"] = l["12"] + l["13"]
    l["15"] = max(l["6"] - l["14"], money("0"))
    l["17"] = l["15"] + l["16"]
    l["19"] = max(l["17"] - l["18"], money("0"))
    l["20a"] = max(l["18"] - l["17"], money("0"))
    return l

def review_record(record):
    """Validate and calculate a reviewed Form 709 record."""
    required={"tax_year","gifts","gift_splitting","future_interest","gst_allocations"}
    if not isinstance(record, dict) or frozenset(record) not in {
            frozenset(required), frozenset(required | {"tax_review"})}:
        raise Form709DiagnosticError(make("blocker", "Form 709", "review record",
            "Form 709 review requires all bounded gift-workpaper fields.",
            "Provide tax year, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
