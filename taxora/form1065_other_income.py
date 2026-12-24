"""Reviewed statement workpaper for 2025 Form 1065 page 1, line 7.

The IRS requires a type and amount statement for other trade or business income
not included on lines 1a through 6. This module validates the reviewed scope and
source reference; it does not infer tax character from bookkeeping descriptions.
Source: 2025 Instructions for Form 1065, line 7, SHA-256
f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
FIELDS = {"description", "income_type", "source_reference", "amount",
          "trade_or_business", "included_lines_1_to_6"}


def compute_line7(*, items, tax_year=2025):
    """Compute line 7 from reviewed, source-linked income statement rows.

    The 2024 Instructions for Form 1065, line 7, read the same (compared 2026-12-24)."""
    from taxora.form1120_year_sources import business_source, validate_business_year
    validate_business_year(tax_year)
    f_src = business_source("f1065", tax_year)
    i_src = business_source("i1065", tax_year)
    if type(items) is not list:
        raise ValueError("Form 1065 line 7 statement items must be a list.")
    total = ZERO
    statement = []
    sources = set()
    for index, row in enumerate(items):
        if type(row) is not dict:
            raise ValueError(f"Form 1065 line 7 item {index + 1} must be an object.")
        unknown = set(row) - FIELDS
        if unknown:
            raise ValueError(f"Unknown Form 1065 line 7 field(s): {', '.join(sorted(unknown))}.")
        missing = FIELDS - set(row)
        if missing:
            raise ValueError(f"Missing Form 1065 line 7 field: {sorted(missing)[0]}.")
        for key in ("description", "income_type", "source_reference"):
            if type(row[key]) is not str or not row[key].strip():
                raise ValueError(f"Form 1065 line 7 item {index + 1} requires {key.replace('_', ' ')}.")
        if type(row["trade_or_business"]) is not bool or type(row["included_lines_1_to_6"]) is not bool:
            raise ValueError("Form 1065 line 7 scope confirmations must be explicit booleans.")
        if not row["trade_or_business"]:
            raise ValueError("Form 1065 line 7 only accepts trade or business income.")
        if row["included_lines_1_to_6"]:
            raise ValueError("Form 1065 line 7 cannot duplicate income included on lines 1 through 6.")
        reference = row["source_reference"].strip()
        if reference in sources:
            raise ValueError(f"Duplicate Form 1065 line 7 source reference: {reference}.")
        sources.add(reference)
        try:
            amount = money(row["amount"])
        except ValueError as exc:
            raise ValueError(f"Invalid Form 1065 line 7 item {index + 1} amount: {exc}") from None
        total += amount
        statement.append({"description": row["description"].strip(),
                          "income_type": row["income_type"].strip(),
                          "source_reference": reference, "amount": amount})
    return {"form": "Form 1065", "tax_year": tax_year, "line7": total,
            "statement": statement,
            "source_hashes": {f"form_1065_{tax_year}": _sha(f_src),
                              f"instructions_1065_{tax_year}": _sha(i_src)}}


def _sha(src):
    """business_source gives a registry Source for 2025 and a dict for 2024."""
    return src["sha256"] if type(src) is dict else src.sha256
