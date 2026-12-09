"""Reviewed 2025 Form 709 annual-exclusion and bounded gift-tax workpaper.

This is a deliberately bounded computation: it handles ordinary present-
interest gifts grouped by donee and calculates the gifts remaining after the
annual exclusion. With an explicit tax review, it computes cumulative gift
tax, unified credit, reviewed prior-period credit, foreign gift-tax credit and
payment balance. Gift splitting is supported with reviewed eligibility and
consent confirmations. GST tax and special valuation rules are refused.
"""

from collections.abc import Mapping
from decimal import Decimal, ROUND_HALF_UP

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
GIFT_SPLITTING_REVIEW_FIELDS = frozenset({
    "eligibility_confirmed", "spousal_consent_obtained",
    "all_calendar_year_gifts_included",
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
            gst_allocations=None, tax_review=None, spouse_gifts=None,
            gift_splitting_review=None):
    """Compute reviewed 2025 present-interest gifts and optional Part II tax.

    gifts maps stable donee identifiers to this donor's reviewed amounts.
    When splitting, spouse_gifts supplies the other donor's amounts. The
    combined gift is divided equally before applying the annual exclusion.
    """
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 709 rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if type(gift_splitting) is not bool:
        _refused("gift splitting", "Form 709 gift-splitting election must be an explicit yes/no value.",
                 "Confirm whether the donors elect gift splitting for the calendar year.")
    if not isinstance(gifts, Mapping):
        _refused("gifts", "Form 709 gifts must be a donee-to-amount mapping.",
                 "Enter each donee and the reviewed present-interest gift amount.")
    if gift_splitting:
        if (not isinstance(spouse_gifts, Mapping)
                or not isinstance(gift_splitting_review, Mapping)
                or set(gift_splitting_review) != GIFT_SPLITTING_REVIEW_FIELDS):
            _refused("gift splitting", "Gift splitting requires the spouse's gift totals and complete eligibility and consent review.",
                     "Provide spouse gift totals and confirm eligibility, spouse consent, and inclusion of all calendar-year gifts.")
        if any(type(gift_splitting_review[field]) is not bool
               or gift_splitting_review[field] is not True
               for field in GIFT_SPLITTING_REVIEW_FIELDS):
            _refused("gift splitting", "Gift splitting requires all statutory eligibility, consent, and completeness confirmations.",
                     "Confirm all gift-splitting requirements and attach the signed Notice of Consent before proceeding.")
        if not gifts and not spouse_gifts:
            _refused("gifts", "A gift-splitting return requires gifts from at least one spouse.",
                     "Enter the calendar-year gifts made by either spouse.")
    else:
        if not gifts:
            _refused("gifts", "Form 709 gifts must be a nonempty donee-to-amount mapping.",
                     "Enter each donee and the reviewed total present-interest gift for that donee.")
        if spouse_gifts is not None or gift_splitting_review is not None:
            _refused("gift splitting", "Spouse gift totals and consent review require an elected gift-splitting return.",
                     "Elect gift splitting or remove the spouse gift and consent-review inputs.")
    if future_interest:
        _refused("present interest", "Future-interest gifts are outside this annual-exclusion path.",
                 "Review the applicable Form 709 instructions for the gift interest type.")
    if gst_allocations not in (None, {}, []):
        _refused("GST allocation", "Generation-skipping transfer allocations are not implemented.",
                 "Complete the GST allocation and Schedule D computation before filing.")
    own_gifts = {}
    spouse_gift_values = {}
    total_gifts = money("0")
    spouse_gift_total = money("0")
    taxable_gifts = money("0")
    for source, entries, totals in (
            ("gift", gifts, own_gifts),
            ("spouse gift", spouse_gifts or {}, spouse_gift_values)):
        for donee, raw_amount in entries.items():
            if not isinstance(donee, str) or not donee.strip():
                _refused("donee", "Each Form 709 gift must identify a donee.",
                         "Provide a stable nonblank donee identifier for each gift total.")
            amount = _amount(f"{source} to {donee}", raw_amount)
            key = donee.strip()
            totals[key] = totals.get(key, money("0")) + amount
            if source == "gift":
                total_gifts += amount
            else:
                spouse_gift_total += amount
    rows = []
    for donee in dict.fromkeys((*own_gifts, *spouse_gift_values)):
        own_amount = own_gifts.get(donee, money("0"))
        spouse_amount = spouse_gift_values.get(donee, money("0"))
        combined_amount = own_amount + spouse_amount
        gift_for_this_donor = combined_amount / Decimal("2")
        if gift_splitting:
            gift_for_this_donor = gift_for_this_donor.quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            gift_for_this_donor = own_amount
        annual_exclusion = min(gift_for_this_donor, ANNUAL_EXCLUSION_2025)
        taxable = max(gift_for_this_donor - annual_exclusion, money("0"))
        taxable_gifts += taxable
        row = {"donee": donee, "gift": own_amount,
               "annual_exclusion": annual_exclusion, "taxable_gift": taxable}
        if gift_splitting:
            row.update({"spouse_gift": spouse_amount, "combined_gift": combined_amount,
                        "split_gift": gift_for_this_donor})
        rows.append(row)
    result = {"tax_year": tax_year, "annual_exclusion": ANNUAL_EXCLUSION_2025,
              "donees": rows, "total_gifts": total_gifts,
              "total_taxable_gifts_after_exclusion": taxable_gifts,
              "return_complete": False}
    if gift_splitting:
        result["spouse_gifts_total"] = spouse_gift_total
        result["combined_gifts_total"] = total_gifts + spouse_gift_total
        result["split_gifts_total"] = sum(
            (row["split_gift"] for row in rows), money("0"))
        result["gift_splitting"] = True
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
    allowed = {
        frozenset(required), frozenset(required | {"tax_review"}),
        frozenset(required | {"spouse_gifts", "gift_splitting_review"}),
        frozenset(required | {"tax_review", "spouse_gifts", "gift_splitting_review"}),
    }
    if not isinstance(record, dict) or frozenset(record) not in allowed:
        raise Form709DiagnosticError(make("blocker", "Form 709", "review record",
            "Form 709 review requires all bounded gift-workpaper fields.",
            "Provide tax year, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
