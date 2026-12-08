"""Schedule M-2 roll-forward of unappropriated retained earnings per books (Form 1120, 2025).

Printed lines: 1 beginning balance; 2 net income per books; 3 other increases;
4 = 1+2+3; 5 distributions (cash + stock + property); 6 other decreases; 7 = 5+6;
8 = 4 - 7 (balance at end of year). Line 8 must equal Schedule L line 25.
Exact Decimal money. Blank input is refused; negative distributions or decreases are refused.
A negative ending balance (deficit) is valid and reported as-is.
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

FORM = "Schedule M-2"


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", FORM, line, message, fix))


def _req(name, value) -> Decimal:
    if value is None:
        _refused(name, f"Missing M-2 input: {name}.", "Enter the reviewed amount, using 0.00 when the printed line is none.")
    try:
        return money(value)
    except (TypeError, ValueError):
        _refused(name, f"M-2 input {name} is not a valid amount.", "Enter a finite amount with no more than two decimal places.")


def _non_negative(name, value) -> Decimal:
    amount = _req(name, value)
    if amount < 0:
        _refused(name, f"M-2 {name} cannot be negative; enter it as a positive amount.", "Enter a nonnegative amount for this printed distribution or decrease line.")
    return amount


def roll_forward(beginning, net_income_per_books, other_increases, cash_distributions,
                 stock_distributions, property_distributions, other_decreases) -> dict:
    l1 = _req("line 1 beginning balance", beginning)
    l2 = _req("line 2 net income per books", net_income_per_books)
    l3 = _non_negative("line 3 other increases", other_increases)
    l5a = _non_negative("line 5a cash distributions", cash_distributions)
    l5b = _non_negative("line 5b stock distributions", stock_distributions)
    l5c = _non_negative("line 5c property distributions", property_distributions)
    l6 = _non_negative("line 6 other decreases", other_decreases)
    l4 = l1 + l2 + l3
    l5 = l5a + l5b + l5c
    l7 = l5 + l6
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l4 - l7}


def tie_to_schedule_l_line25(line8: Decimal, schedule_l_line25) -> list:
    """Return [] if M-2 line 8 equals Schedule L line 25, else one blocker diagnostic."""
    l25 = _req("Schedule L line 25", schedule_l_line25)
    if line8 == l25:
        return []
    return [make(
        "blocker", FORM, "8 / 25",
        f"M-2 line 8 {line8} does not equal Schedule L line 25 {l25}.",
        "Correct the retained earnings roll-forward or Schedule L line 25 so both match.",
    )]
