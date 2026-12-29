"""Tax-only adjustments: applied to a tax view of the trial balance, never to the books.

Book balances are read-only inputs here. apply_tax_adjustments returns a new mapping;
the input mapping is never modified. Amounts are exact Decimal. Approved AJEs are a
separate workflow and are not represented here.
"""
from taxora.diagnostics import DiagnosticError
from dataclasses import dataclass
from decimal import Decimal
from taxora.money import money


class AdjustmentError(DiagnosticError):
    default_form = 'Tax adjustments'
    default_fix = 'Give each adjustment a unique ID and the fields named in the message, then retry.'
    pass


@dataclass(frozen=True)
class TaxAdjustment:
    adjustment_id: str
    account_id: str
    amount: str
    description: str


def apply_tax_adjustments(book_balances, adjustments):
    seen = set()
    tax = dict(book_balances)
    for adj in adjustments:
        if not adj.adjustment_id or adj.adjustment_id in seen:
            raise AdjustmentError("Adjustment IDs must be present and unique.")
        seen.add(adj.adjustment_id)
        if adj.account_id not in book_balances:
            raise AdjustmentError(f"Adjustment {adj.adjustment_id} targets an unknown account.")
        if not adj.description.strip():
            raise AdjustmentError(f"Adjustment {adj.adjustment_id} needs a description.")
        tax[adj.account_id] = tax[adj.account_id] + money(adj.amount)
    return tax
