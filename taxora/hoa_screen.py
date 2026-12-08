"""Headless view model for the HOA user screen (Form 1120-H, item 3.9).

Takes the entered income items and expenditure totals, runs the exempt-function
classification and the Section 528 tests from taxora.hoa_income_classification, and
returns everything the screen shows: income rows with citations, test results, and
diagnostics. Every diagnostic carries its form, line, message and fix (taxora.diagnostics).

Nothing is guessed: a missing amount, an unknown category or a mismatched assessment
becomes a blocker. Tests that cannot run are shown as not evaluated, never as failed.
The screen is never a filing decision; the 2025 result stays non-fileable until
attachments and the return workflow are validated (taxora/rules.py).
"""
from dataclasses import dataclass
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, Diagnostic, make
from taxora.hoa_income_classification import (
    ASSESSMENT_FOR_TYPE,
    CATEGORIES,
    IncomeItem,
    classify,
    qualification,
)

FORM = "Form 1120-H"

_RETURN_INCOME_TARGETS = {
    "sinking_fund_interest": "interest",
    "nonmember_payment": "other_income",
    "special_use_payment": "other_income",
    "nonassociation_work": "other_income",
    "member_transportation": "other_income",
}


def reviewed_return_inputs(association_type, items):
    """Map reviewed non-exempt HOA income to Form 1120-H input fields."""
    items = list(items or [])
    result = classify(association_type, items)
    totals = {}
    unmapped = []
    for item, line in zip(items, result.lines):
        _label, category, exempt, amount, _citation = line
        if exempt:
            continue
        target = _RETURN_INCOME_TARGETS.get(category)
        if target is None:
            unmapped.append({"label": item.label, "category": category, "amount": amount})
            continue
        totals[target] = totals.get(target, Decimal("0.00")) + Decimal(amount)
    return {"inputs": {key: f"{value:.2f}" for key, value in totals.items()},
            "unmapped": unmapped}

ASSOCIATION_TYPES = tuple(ASSESSMENT_FOR_TYPE)

CATEGORY_LABELS = {
    "assessment_condominium": "Condominium assessment",
    "assessment_residential": "Residential assessment",
    "assessment_timeshare": "Timeshare assessment",
    "tax_exempt_interest": "Tax-exempt interest",
    "nonmember_payment": "Nonmember payment",
    "special_use_payment": "Special-use payment",
    "sinking_fund_interest": "Sinking fund interest",
    "nonassociation_work": "Work on nonassociation property",
    "member_transportation": "Member transportation payment",
}

# (category key, label, exempt?) in the order the entry form offers them
CATEGORY_CHOICES = tuple(
    (key, CATEGORY_LABELS[key], CATEGORIES[key][0]) for key in CATEGORY_LABELS
)


@dataclass(frozen=True)
class IncomeRow:
    label: str
    category: str
    exempt: bool
    amount: str
    citation: str


@dataclass(frozen=True)
class TestRow:
    name: str
    met: bool | None  # None = not evaluated
    ratio: str        # four decimals, or "" when not evaluated
    detail: str


@dataclass(frozen=True)
class HoaScreenView:
    status: str  # "qualifies" | "does_not_qualify" | "blocked"
    gross_income: str | None
    exempt_function_income: str | None
    nonexempt_income: str | None
    income_rows: tuple
    tests: tuple
    diagnostics: tuple

    @property
    def blockers(self) -> tuple:
        return tuple(d for d in self.diagnostics if d.severity == "blocker")


def _refusal_diagnostic(exc: DiagnosticError) -> Diagnostic:
    return exc.diagnostic


def _income_rows(result) -> tuple:
    return tuple(
        IncomeRow(label=label, category=category, exempt=exempt, amount=amount, citation=citation)
        for label, category, exempt, amount, citation in result.lines
    )


def _not_evaluated(name: str, reason: str) -> TestRow:
    return TestRow(name=name, met=None, ratio="", detail=f"Not evaluated: {reason}")


def build_view(association_type, items, expenditures, qualifying_expenditures) -> HoaScreenView:
    """Return the screen state for the entered values. Never raises on bad input."""
    items = list(items or [])
    diagnostics = []

    if association_type not in ASSOCIATION_TYPES:
        diagnostics.append(_refusal_diagnostic(DiagnosticError(make(
            "blocker", FORM, "Item B", f"Unknown association type: {association_type!r}.",
            "Choose condominium, residential or timeshare."))))
    elif not items:
        diagnostics.append(_refusal_diagnostic(DiagnosticError(make(
            "blocker", FORM, "Item B", "No income items supplied; an empty list is not a classification.",
            "Enter each income item with its documented category."))))
    else:
        # Check each item alone so every bad item is listed, not only the first.
        for item in items:
            try:
                classify(association_type, [item])
            except DiagnosticError as exc:
                diagnostics.append(_refusal_diagnostic(exc))

    if diagnostics:
        return _blocked(diagnostics)

    result = classify(association_type, items)
    try:
        _, qual = qualification(association_type, items, expenditures, qualifying_expenditures)
    except DiagnosticError as exc:
        # Income classification is valid; show it and leave only the tests unevaluated.
        diagnostics.append(_refusal_diagnostic(exc))
        return _blocked(diagnostics, result)

    income_rows = _income_rows(result)
    tests = (
        TestRow(
            name="60% gross income test",
            met=qual.gross_income_test_met,
            ratio="" if qual.gross_income_ratio is None else str(qual.gross_income_ratio),
            detail="Exempt function income is at least 60% of gross income"
            if qual.gross_income_test_met else "Exempt function income is below 60% of gross income",
        ),
        TestRow(
            name="90% expenditure test",
            met=qual.expenditure_test_met,
            ratio="" if qual.expenditure_ratio is None else str(qual.expenditure_ratio),
            detail="Qualifying expenditures are at least 90% of expenditures"
            if qual.expenditure_test_met else "Qualifying expenditures are below 90% of expenditures",
        ),
    )
    diagnostics.append(make(
        "info", FORM, "Filing",
        "Screen results are not a filing decision.",
        "Complete the attachments and review in the return workflow before filing.",
    ))
    return HoaScreenView(
        status="qualifies" if qual.qualifies else "does_not_qualify",
        gross_income=str(result.gross_income),
        exempt_function_income=str(result.exempt_function_income),
        nonexempt_income=str(result.nonexempt_income),
        income_rows=income_rows,
        tests=tests,
        diagnostics=tuple(diagnostics),
    )


def _blocked(diagnostics, result=None) -> HoaScreenView:
    reason = "fix the blockers first"
    income_rows = ()
    gross = exempt = nonexempt = None
    if result is not None:
        gross = str(result.gross_income)
        exempt = str(result.exempt_function_income)
        nonexempt = str(result.nonexempt_income)
        income_rows = _income_rows(result)
    return HoaScreenView(
        status="blocked",
        gross_income=gross,
        exempt_function_income=exempt,
        nonexempt_income=nonexempt,
        income_rows=income_rows,
        tests=(
            _not_evaluated("60% gross income test", reason),
            _not_evaluated("90% expenditure test", reason),
        ),
        diagnostics=tuple(diagnostics),
    )


__all__ = [
    "ASSOCIATION_TYPES",
    "CATEGORY_CHOICES",
    "CATEGORY_LABELS",
    "HoaScreenView",
    "IncomeItem",
    "IncomeRow",
    "TestRow",
    "build_view",
    "reviewed_return_inputs",
]
