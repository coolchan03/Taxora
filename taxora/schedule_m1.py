"""Schedule M-1 reconciliation of income per books to income per return (Form 1120, lines 1-10).

Printed lines: 1-5 add to line 6; 7-8 add to line 9; line 10 = line 6 - line 9.
Line 10 must equal page 1 line 28 (taxable income before NOL and special deductions).
Exact Decimal money. Missing input is refused, never zeroed.
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

FORM = "Schedule M-1"


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", FORM, line, message, fix))


def _req(name, value):
    if value is None:
        _refused(name, f"Missing M-1 input: {name}.", "Enter the reviewed amount, using 0.00 when the printed line is none.")
    try:
        return money(value)
    except (TypeError, ValueError) as exc:
        _refused(name, f"M-1 input {name} is not a valid amount.", "Enter a finite amount with no more than two decimal places.")


def reconcile(net_income_per_books, federal_income_tax_per_books, excess_capital_losses,
              income_not_recorded_on_books, expenses_not_deducted,
              income_on_books_not_on_return, deductions_not_charged_to_books) -> dict:
    l1 = _req("line 1", net_income_per_books)
    l2 = _req("line 2", federal_income_tax_per_books)
    l3 = _req("line 3", excess_capital_losses)
    l4 = _req("line 4", income_not_recorded_on_books)
    l5 = _req("line 5", expenses_not_deducted)
    l7 = _req("line 7", income_on_books_not_on_return)
    l8 = _req("line 8", deductions_not_charged_to_books)
    l6 = l1 + l2 + l3 + l4 + l5
    l9 = l7 + l8
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6,
            "7": l7, "8": l8, "9": l9, "10": l6 - l9}


def tie_to_page1_line28(line10: Decimal, page1_line28) -> list:
    """Return [] if M-1 line 10 equals page 1 line 28, else one blocker diagnostic."""
    page1 = _req("page 1 line 28", page1_line28)
    if line10 == page1:
        return []
    return [make(
        "blocker", FORM, "10 / 28",
        f"M-1 line 10 {line10} does not equal page 1 line 28 {page1}.",
        "Correct the M-1 reconciling items or page 1 line 28 so both match.",
    )]
