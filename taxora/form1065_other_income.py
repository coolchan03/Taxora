"""Reviewed statement workpaper for 2025 Form 1065 page 1, line 7.

The IRS requires a type and amount statement for other trade or business income
not included on lines 1a through 6. This module validates the reviewed scope and
source reference; it does not infer tax character from bookkeeping descriptions.
Source: 2025 Instructions for Form 1065, line 7, SHA-256
f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786.
"""
from decimal import Decimal

from taxora.money import money
from taxora.source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")
FIELDS = {"description", "income_type", "source_reference", "amount",
          "trade_or_business", "included_lines_1_to_6"}


def compute_line7(*, items):
    """Compute line 7 from reviewed, source-linked income statement rows."""
    require_verified("f1065", 2025)
    require_verified("i1065", 2025)
    if type(items) is not list:
        raise refuse('Form 1065', '7', "Form 1065 line 7 statement items must be a list.", "Form 1065 line 7 statement items must be a list.")
    total = ZERO
    statement = []
    sources = set()
    for index, row in enumerate(items):
        if type(row) is not dict:
            raise refuse('Form 1065', '7', f"Form 1065 line 7 item {index + 1} must be an object.", f"Form 1065 line 7 item {index + 1} must be an object.")
        unknown = set(row) - FIELDS
        if unknown:
            raise refuse('Form 1065', '7', f"Unknown Form 1065 line 7 field(s): {', '.join(sorted(unknown))}.", f"Unknown Form 1065 line 7 field(s): {', '.join(sorted(unknown))}.")
        missing = FIELDS - set(row)
        if missing:
            raise refuse('Form 1065', '7', f"Missing Form 1065 line 7 field: {sorted(missing)[0]}.", f"Missing Form 1065 line 7 field: {sorted(missing)[0]}.")
        for key in ("description", "income_type", "source_reference"):
            if type(row[key]) is not str or not row[key].strip():
                raise refuse('Form 1065', '7', f"Form 1065 line 7 item {index + 1} requires {key.replace('_', ' ')}.", f"Form 1065 line 7 item {index + 1} requires {key.replace('_', ' ')}.")
        if type(row["trade_or_business"]) is not bool or type(row["included_lines_1_to_6"]) is not bool:
            raise refuse('Form 1065', '7', "Form 1065 line 7 scope confirmations must be explicit booleans.", "Form 1065 line 7 scope confirmations must be explicit booleans.")
        if not row["trade_or_business"]:
            raise refuse('Form 1065', '7', "Form 1065 line 7 only accepts trade or business income.", "Form 1065 line 7 only accepts trade or business income.")
        if row["included_lines_1_to_6"]:
            raise refuse('Form 1065', '7', "Form 1065 line 7 cannot duplicate income included on lines 1 through 6.", "Form 1065 line 7 cannot duplicate income included on lines 1 through 6.")
        reference = row["source_reference"].strip()
        if reference in sources:
            raise refuse('Form 1065', '7', f"Duplicate Form 1065 line 7 source reference: {reference}.", f"Duplicate Form 1065 line 7 source reference: {reference}.")
        sources.add(reference)
        try:
            amount = money(row["amount"])
        except ValueError as exc:
            raise refuse('Form 1065', '7', f"Invalid Form 1065 line 7 item {index + 1} amount: {exc}", f"Invalid Form 1065 line 7 item {index + 1} amount: {exc}") from None
        total += amount
        statement.append({"description": row["description"].strip(),
                          "income_type": row["income_type"].strip(),
                          "source_reference": reference, "amount": amount})
    return {"form": "Form 1065", "tax_year": 2025, "line7": total,
            "statement": statement,
            "source_hashes": {"form_1065_2025": "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
                              "instructions_1065_2025": "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786"}}
