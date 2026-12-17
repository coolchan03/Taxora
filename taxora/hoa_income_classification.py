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
    "fund_gain": (False, "Form 2439 box 1a undistributed capital gains, Form 1120-H lines 5 and 23d"),
    "equipment_gain": (False, "Nonexempt income: Form 1120-H line 6, business property gains before losses"),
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


from taxora.diagnostics import Target, refuse

HOA_SCREEN = "hoa_1120h"
INCOME_FIELD = Target(HOA_SCREEN, "income_items")


def classify(association_type: str, items) -> ClassificationResult:
    if association_type not in ASSESSMENT_FOR_TYPE:
        raise refuse("Form 1120-H", "Item B", f"Unknown association type: {association_type!r}.",
                     "Choose condominium, residential or timeshare.", Target(HOA_SCREEN, "association_type"))
    if not items:
        raise refuse("Form 1120-H", "Item B", "No income items supplied; an empty list is not a classification.",
                     "Enter each income item with its documented category.", INCOME_FIELD)

    gross = Decimal("0.00")
    exempt = Decimal("0.00")
    lines = []
    for item in items:
        if item.category not in CATEGORIES:
            raise refuse("Form 1120-H", "Item B", f"Unclassified income item {item.label!r}; choose a documented category.",
                         "Choose a documented income category for this item.", INCOME_FIELD)
        is_exempt, citation = CATEGORIES[item.category]
        if is_exempt and ASSESSMENT_FOR_TYPE[association_type] != item.category:
            raise refuse("Form 1120-H", "Item B",
                         f"{item.label!r} is {item.category}, which does not match a {association_type} association.",
                         "Reclassify the item to this association's assessment category or correct the association type.", INCOME_FIELD)
        try:
            amount = money(item.amount)
        except ValueError as exc:
            raise refuse("Form 1120-H", "Item B", f"{item.label!r}: {exc}",
                         "Enter the amount as a valid money value.", INCOME_FIELD) from None
        if amount < 0:
            raise refuse("Form 1120-H", "Item B", f"{item.label!r}: negative income needs a separate adjustment review.",
                         "Remove the negative amount and record it through the adjustment review.", INCOME_FIELD)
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
