"""Reviewed 2025 Form 709 annual-exclusion workpaper.

This is a deliberately bounded computation: it handles ordinary present-
interest gifts grouped by donee and calculates the gifts remaining after the
annual exclusion.  It does not compute gift tax, GST tax, gift splitting,
prior-period taxable gifts, or special valuation rules.
"""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class Form709DiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 709 inputs."""


ANNUAL_EXCLUSION_2025 = money("19000.00")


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
            gst_allocations=None):
    """Compute 2025 present-interest gifts after the annual exclusion.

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
    return {"tax_year": tax_year, "annual_exclusion": ANNUAL_EXCLUSION_2025,
            "donees": rows, "total_gifts": total_gifts,
            "total_taxable_gifts_after_exclusion": taxable_gifts,
            "return_complete": False}

def review_record(record):
    """Validate and calculate a reviewed Form 709 record."""
    required={"tax_year","gifts","gift_splitting","future_interest","gst_allocations"}
    if not isinstance(record, dict) or set(record) != required:
        raise Form709DiagnosticError(make("blocker", "Form 709", "review record",
            "Form 709 review requires all bounded gift-workpaper fields.",
            "Provide tax year, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
