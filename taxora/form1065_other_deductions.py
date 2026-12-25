"""Reviewed itemized statement for 2025 Form 1065 page 1 line 21, Other deductions.

The printed line reads "Other deductions (attach statement)" (Form 1065 (2025), IRS ATS copy).
Each item is a reviewed trade or business deduction with its source; an item deducted elsewhere
on page 1 or separately stated on Schedule K is refused, so it is not counted twice. Which
deductions belong on line 21 is the preparer's reviewed call; the instruction list for line 21
was not readable from this environment (see KNOWN_ISSUES.md).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
FIELDS = {"description", "source_reference", "amount", "allowable_trade_or_business", "reported_elsewhere"}


def compute_line21(items, tax_year=2025):
    """Return {"line21", "statement"} from the reviewed items."""
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', '21', "Form 1065 line 21 statement supports tax years 2024 and 2025.", "Form 1065 line 21 statement supports tax years 2024 and 2025.")
    if type(items) is not list or not items:
        raise refuse('Form 1065', '21', "Form 1065 line 21 statement needs a list of items.", "Form 1065 line 21 statement needs a list of items.")
    total = ZERO
    statement = []
    sources = set()
    for index, row in enumerate(items, 1):
        if type(row) is not dict or set(row) != FIELDS:
            raise refuse('Form 1065', '21', f"Form 1065 line 21 item {index} needs exactly: {', '.join(sorted(FIELDS))}.", f"Form 1065 line 21 item {index} needs exactly: {', '.join(sorted(FIELDS))}.")
        for key in ("description", "source_reference"):
            if type(row[key]) is not str or not row[key].strip():
                raise refuse('Form 1065', '21', f"Form 1065 line 21 item {index} needs a {key.replace('_', ' ')}.", f"Form 1065 line 21 item {index} needs a {key.replace('_', ' ')}.")
        if type(row["allowable_trade_or_business"]) is not bool or type(row["reported_elsewhere"]) is not bool:
            raise refuse('Form 1065', '21', "Form 1065 line 21 review answers must be true or false.", "Form 1065 line 21 review answers must be true or false.")
        if not row["allowable_trade_or_business"]:
            raise refuse('Form 1065', '21', "Form 1065 line 21 takes only allowable trade or business deductions.", "Form 1065 line 21 takes only allowable trade or business deductions.")
        if row["reported_elsewhere"]:
            raise refuse('Form 1065', '21', "Form 1065 line 21 cannot include an item deducted elsewhere on page 1 or "
                             "separately stated on Schedule K.", "Form 1065 line 21 cannot include an item deducted elsewhere on page 1 or "
                             "separately stated on Schedule K.")
        reference = row["source_reference"].strip()
        if reference in sources:
            raise refuse('Form 1065', '21', f"Duplicate Form 1065 line 21 source reference: {reference}.", f"Duplicate Form 1065 line 21 source reference: {reference}.")
        sources.add(reference)
        amount = money(row["amount"])
        if amount < ZERO:
            raise refuse('Form 1065', '21', "Form 1065 line 21 items cannot be negative.", "Form 1065 line 21 items cannot be negative.")
        total += amount
        statement.append({"description": row["description"].strip(), "source_reference": reference,
                          "amount": amount})
    return {"line21": total, "statement": statement, "tax_year": tax_year}


def render_text(result, tax_year=2025):
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', '21', "Form 1065 line 21 statement supports tax years 2024 and 2025.", "Form 1065 line 21 statement supports tax years 2024 and 2025.")
    out = [f"Statement for Form 1065 ({tax_year}), page 1, line 21 - Other deductions"]
    for row in result["statement"]:
        out.append(f"  {row['description']:<50} {row['amount']:>12.2f}  ({row['source_reference']})")
    out.append(f"  {'Total (line 21)':<50} {result['line21']:>12.2f}")
    return "\n".join(out)
