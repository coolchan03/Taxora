"""Section 528 homeowners-association qualification tests (Form 1120-H, Items B and C).

Source: 2025 Instructions for Form 1120-H, "Items B and C" (pinned in taxora/rules.py
_SOURCE_META for tax year 2025). An association qualifies only if BOTH tests are met:
  * 60% gross income test: at least 60% of gross income is exempt function income.
  * 90% expenditure test: at least 90% of expenditures acquire, build, manage,
    maintain or care for association property (and, for timeshares, provide activities
    to members).

Decisions use exact decimal comparison, never a rounded ratio. A test that cannot be
shown (no gross income, or no expenditures) is not met. This module does not decide
filing: taxora.rules keeps the 2025 result non-fileable until exempt-function
classification and attachments are validated.
"""
from dataclasses import dataclass
from decimal import Decimal

from taxora.money import money
from taxora.diagnostics import Target, refuse

HOA_SCREEN = "hoa_1120h"

GROSS_INCOME_MINIMUM = Decimal("0.60")
EXPENDITURE_MINIMUM = Decimal("0.90")


@dataclass(frozen=True)
class QualificationResult:
    gross_income_test_met: bool
    expenditure_test_met: bool
    gross_income_ratio: Decimal | None
    expenditure_ratio: Decimal | None

    @property
    def qualifies(self) -> bool:
        return self.gross_income_test_met and self.expenditure_test_met


FORM = "Form 1120-H"
ITEM_FOR = {"gross_income": "Item B", "exempt_function_income": "Item B",
            "expenditures": "Item C", "qualifying_expenditures": "Item C"}


def _amount(value, name: str) -> Decimal:
    line = ITEM_FOR[name]
    target = Target(HOA_SCREEN, name)
    if value is None:
        raise refuse(FORM, line, f"{name} is required; a missing amount is not zero.",
                     f"Enter {name} from the association books.", target)
    try:
        result = money(value)
    except ValueError as exc:
        raise refuse(FORM, line, f"{name}: {exc}", f"Enter {name} as a valid money amount.", target) from None
    if result < 0:
        raise refuse(FORM, line, f"{name} cannot be negative.", f"Enter {name} as zero or a positive amount.", target)
    return result


def _ratio(part: Decimal, whole: Decimal) -> Decimal:
    # Display only; decisions are made by cross-multiplication below.
    return (part / whole).quantize(Decimal("0.0001"))


def evaluate(*, gross_income, exempt_function_income, expenditures, qualifying_expenditures) -> QualificationResult:
    """Apply the 60% gross income test and the 90% expenditure test.

    Amounts are money strings (for example "1000.00") or whole-number ints.
    """
    gross = _amount(gross_income, "gross_income")
    exempt = _amount(exempt_function_income, "exempt_function_income")
    total = _amount(expenditures, "expenditures")
    qualifying = _amount(qualifying_expenditures, "qualifying_expenditures")

    if exempt > gross:
        raise refuse(FORM, "Item B", "exempt_function_income cannot exceed gross_income.",
                     "Recheck the income classification so exempt income is within gross income.",
                     Target(HOA_SCREEN, "exempt_function_income"))
    if qualifying > total:
        raise refuse(FORM, "Item C", "qualifying_expenditures cannot exceed expenditures.",
                     "Recheck the expenditure split so qualifying amounts are within total expenditures.",
                     Target(HOA_SCREEN, "qualifying_expenditures"))

    # exempt / gross >= 60%  <=>  exempt * 100 >= gross * 60   (exact)
    gross_met = gross > 0 and exempt * 100 >= gross * 60
    expenditure_met = total > 0 and qualifying * 100 >= total * 90

    return QualificationResult(
        gross_income_test_met=gross_met,
        expenditure_test_met=expenditure_met,
        gross_income_ratio=_ratio(exempt, gross) if gross > 0 else None,
        expenditure_ratio=_ratio(qualifying, total) if total > 0 else None,
    )
