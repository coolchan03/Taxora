"""Reviewed itemized statement for 2025 Form 1065 page 1 line 21, Other deductions.

The printed line reads "Other deductions (attach statement)" (Form 1065 (2025), IRS ATS copy).
Each item is a reviewed trade or business deduction with its source; an item deducted elsewhere
on page 1 or separately stated on Schedule K is refused, so it is not counted twice. Which
deductions belong on line 21 is the preparer's reviewed call.

2025 i1065, Line 21. Other Deductions (read 2026-12-24): the line takes "allowable trade or business
deductions that aren't deductible elsewhere on page 1", listed "by type and amount". An item may carry an
optional `kind`. The instruction's examples (amortization, insurance premiums, legal and professional
fees, supplies, utilities, certain startup and organizational costs, a net negative section 481(a)
adjustment) are accepted; the items it says not to deduct are refused with its direction: fines and
penalties paid to a government (section 162(f)), expenses allocable to tax-exempt income and political
expenses go on Schedule K line 18c; a net operating loss is for individuals and corporations only;
lobbying expenses and section 162(q) settlements aren't deductible; entertainment is generally
disallowed (section 274). Amortization that begins in 2025 needs Form 4562.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
FIELDS = {"description", "source_reference", "amount", "allowable_trade_or_business", "reported_elsewhere"}
KINDS = {"amortization", "insurance_premiums", "legal_and_professional_fees", "supplies", "utilities",
         "startup_and_organizational_costs", "negative_section_481a_adjustment", "other"}
NOT_DEDUCTIBLE = {
    "government_fines_and_penalties": "Fines and penalties paid to a government aren't deductible (section 162(f)); "
                                      "report them on Schedule K line 18c.",
    "expenses_allocable_to_tax_exempt_income": "Expenses allocable to tax-exempt income go on Schedule K line 18c.",
    "net_operating_loss": "Only individuals and corporations may claim a net operating loss deduction.",
    "political_expenses": "Political campaign and similar expenses go on Schedule K line 18c.",
    "lobbying_expenses": "Lobbying expenses generally aren't deductible (section 162(e)).",
    "nondisclosure_settlement": "A sexual harassment or abuse settlement under a nondisclosure agreement isn't "
                                "deductible (section 162(q)).",
    "entertainment": "Entertainment expenses generally can't be deducted (section 274).",
}


def compute_line21(items, tax_year=2025):
    """Return {"line21", "statement"} from the reviewed items."""
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise ValueError("Form 1065 line 21 statement supports tax years 2024 and 2025.")
    if type(items) is not list or not items:
        raise ValueError("Form 1065 line 21 statement needs a list of items.")
    total = ZERO
    statement = []
    sources = set()
    for index, row in enumerate(items, 1):
        if type(row) is not dict or not (set(row) == FIELDS or set(row) == FIELDS | {"kind"}):
            raise ValueError(f"Form 1065 line 21 item {index} needs exactly: {', '.join(sorted(FIELDS))} "
                             "(and optionally kind).")
        kind = row.get("kind")
        if kind in NOT_DEDUCTIBLE:
            raise ValueError(f"Form 1065 line 21 item {index}: {NOT_DEDUCTIBLE[kind]}")
        if "kind" in row and kind not in KINDS:
            raise ValueError(f"Form 1065 line 21 item {index}: kind must be one of {', '.join(sorted(KINDS))}.")
        for key in ("description", "source_reference"):
            if type(row[key]) is not str or not row[key].strip():
                raise ValueError(f"Form 1065 line 21 item {index} needs a {key.replace('_', ' ')}.")
        if type(row["allowable_trade_or_business"]) is not bool or type(row["reported_elsewhere"]) is not bool:
            raise ValueError("Form 1065 line 21 review answers must be true or false.")
        if not row["allowable_trade_or_business"]:
            raise ValueError("Form 1065 line 21 takes only allowable trade or business deductions.")
        if row["reported_elsewhere"]:
            raise ValueError("Form 1065 line 21 cannot include an item deducted elsewhere on page 1 or "
                             "separately stated on Schedule K.")
        reference = row["source_reference"].strip()
        if reference in sources:
            raise ValueError(f"Duplicate Form 1065 line 21 source reference: {reference}.")
        sources.add(reference)
        amount = money(row["amount"])
        if amount < ZERO:
            raise ValueError("Form 1065 line 21 items cannot be negative.")
        total += amount
        statement.append({"description": row["description"].strip(), "source_reference": reference,
                          "amount": amount, **({"kind": kind} if "kind" in row else {})})
    return {"line21": total, "statement": statement, "tax_year": tax_year}


def render_text(result, tax_year=2025):
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise ValueError("Form 1065 line 21 statement supports tax years 2024 and 2025.")
    out = [f"Statement for Form 1065 ({tax_year}), page 1, line 21 - Other deductions"]
    for row in result["statement"]:
        out.append(f"  {row['description']:<50} {row['amount']:>12.2f}  ({row['source_reference']})")
    out.append(f"  {'Total (line 21)':<50} {result['line21']:>12.2f}")
    return "\n".join(out)
