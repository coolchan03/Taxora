"""Exempt-function vs nonexempt income classification for Form 1120-H (2025).

Source: 2025 Instructions for Form 1120-H, "Exempt function income" (pinned in
taxora/rules.py _SOURCE_META). Exempt function income is membership dues, fees or
assessments paid by owners, as owners, to the association. The instructions list
the nonexempt items explicitly. Every income item must carry one of the categories
below; an unclassified item is rejected, never guessed into a category.

Each category cites the instruction sentence it comes from.
"""
from dataclasses import dataclass
from decimal import Decimal

from taxora.hoa_qualification import evaluate
from taxora.money import money

SOURCE = "irs-1120h-2025-instructions"

# category -> (exempt?, instruction citation)
CATEGORIES = {
    "assessment_condominium": (True, "Exempt function income: (a) owners of condominium housing units"),
    "assessment_residential": (True, "Exempt function income: (b) owners of real property in a residential real estate management association"),
    "assessment_timeshare": (True, "Exempt function income: (c) owners of timeshare rights or interests in a timeshare association"),
    "tax_exempt_interest": (False, "Not exempt function income: amounts not includible other than under section 528 (for example, tax-exempt interest)"),
    "nonmember_payment": (False, "Not exempt function income: payments from nonmembers"),
    "special_use_payment": (False, "Not exempt function income: payments from members for special use of facilities apart from general use"),
    "sinking_fund_interest": (False, "Not exempt function income: interest on amounts in a sinking fund"),
    "nonassociation_work": (False, "Not exempt function income: payments for work done on nonassociation property"),
    "member_transportation": (False, "Not exempt function income: members' payments for transportation"),
}

# association type -> the only assessment category that type may carry
ASSESSMENT_FOR_TYPE = {
    "condominium": "assessment_condominium",
    "residential": "assessment_residential",
    "timeshare": "assessment_timeshare",
}


@dataclass(frozen=True)
class IncomeItem:
    label: str
    category: str
    amount: str  # money string, e.g. "1000.00"


@dataclass(frozen=True)
class ClassificationResult:
    gross_income: Decimal
    exempt_function_income: Decimal
    nonexempt_income: Decimal
    lines: tuple  # (label, category, exempt, amount, citation) per item
    source: str = SOURCE


def classify(association_type: str, items) -> ClassificationResult:
    if association_type not in ASSESSMENT_FOR_TYPE:
        raise ValueError(f"Unknown association type: {association_type!r}")
    if not items:
        raise ValueError("No income items supplied; an empty list is not a classification.")

    gross = Decimal("0.00")
    exempt = Decimal("0.00")
    lines = []
    for item in items:
        if item.category not in CATEGORIES:
            raise ValueError(f"Unclassified income item {item.label!r}; choose a documented category.")
        is_exempt, citation = CATEGORIES[item.category]
        if is_exempt and ASSESSMENT_FOR_TYPE[association_type] != item.category:
            raise ValueError(
                f"{item.label!r} is {item.category}, which does not match a {association_type} association."
            )
        try:
            amount = money(item.amount)
        except ValueError as exc:
            raise ValueError(f"{item.label!r}: {exc}") from None
        if amount < 0:
            raise ValueError(f"{item.label!r}: negative income needs a separate adjustment review.")
        gross += amount
        if is_exempt:
            exempt += amount
        lines.append((item.label, item.category, is_exempt, str(amount), citation))

    return ClassificationResult(
        gross_income=gross,
        exempt_function_income=exempt,
        nonexempt_income=gross - exempt,
        lines=tuple(lines),
    )


def qualification(association_type: str, items, expenditures, qualifying_expenditures):
    """Classify income, then apply the Section 528 tests (Items B and C)."""
    result = classify(association_type, items)
    return result, evaluate(
        gross_income=str(result.gross_income),
        exempt_function_income=str(result.exempt_function_income),
        expenditures=expenditures,
        qualifying_expenditures=qualifying_expenditures,
    )
