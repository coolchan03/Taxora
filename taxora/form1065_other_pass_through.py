"""Reviewed source statement and arithmetic for Form 1065 page 1, line 4.

The amount on each source is a reviewed ordinary-income amount from a Schedule
K-1 (Form 1065/1041) or foreign partnership, estate, or trust. The workpaper
checks source identity, year-end inclusion, line-4 classification, and basis
review for losses; it does not derive the other entity's K-1 or other limitations.

Sources: 2025 Instructions for Form 1065, p. 19, SHA-256
f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786; 2025 Form
1065, page 1, SHA-256 0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f.
"""
from datetime import date
from decimal import Decimal
import re

from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")
KINDS = {"partnership", "estate", "trust", "foreign_partnership", "foreign_estate", "foreign_trust"}
FIELDS = {"name", "address", "ein", "entity_kind", "period_end", "ordinary_income_loss",
          "portfolio_income_loss", "rental_activity_income_loss", "is_ptp", "basis_limit_reviewed"}
EIN_RE = re.compile(r"^(?:\d{2}-?\d{7}|[A-Z0-9][A-Z0-9-]{2,24})$")


def _date(value, label):
    if type(value) is not str:
        raise ValueError(f"Form 1065 line 4 {label} must be an ISO date.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Form 1065 line 4 {label} must be an ISO date.") from None
    if parsed.isoformat() != value:
        raise ValueError(f"Form 1065 line 4 {label} must use YYYY-MM-DD format.")
    return parsed


def _amount(value, label):
    try:
        return money(value)
    except ValueError as exc:
        raise ValueError(f"Invalid Form 1065 line 4 {label}: {exc}") from None


def compute_line4(*, return_period_start, return_period_end, sources):
    """Sum line-4 ordinary amounts and return the required entity statement rows."""
    require_verified("f1065", 2025)
    require_verified("i1065", 2025)
    start = _date(return_period_start, "return period start")
    end = _date(return_period_end, "return period end")
    if start > end or end.year not in {2025, 2026}:
        raise ValueError("Form 1065 line 4 requires a valid return period for the 2025 filing year.")
    if type(sources) is not list:
        raise ValueError("Form 1065 line 4 sources must be a list.")
    statement = []
    seen = set()
    total = ZERO
    for index, row in enumerate(sources):
        if type(row) is not dict:
            raise ValueError(f"Form 1065 line 4 source {index + 1} must be an object.")
        unknown = set(row) - FIELDS
        if unknown:
            raise ValueError(f"Unknown Form 1065 line 4 source field(s): {', '.join(sorted(unknown))}.")
        missing = FIELDS - set(row)
        if missing:
            raise ValueError(f"Missing Form 1065 line 4 source field: {sorted(missing)[0]}.")
        if type(row["name"]) is not str or not row["name"].strip():
            raise ValueError(f"Form 1065 line 4 source {index + 1} requires an entity name.")
        if type(row["address"]) is not str or not row["address"].strip():
            raise ValueError(f"Form 1065 line 4 source {index + 1} requires an entity address.")
        if type(row["ein"]) is not str or not EIN_RE.fullmatch(row["ein"]):
            raise ValueError(f"Form 1065 line 4 source {index + 1} requires an EIN or reviewed foreign tax identifier.")
        if type(row["entity_kind"]) is not str or row["entity_kind"] not in KINDS:
            raise ValueError(f"Unsupported Form 1065 line 4 entity type: {row['entity_kind']!r}.")
        source_end = _date(row["period_end"], f"source {index + 1} period-end date")
        if not start <= source_end <= end:
            raise ValueError(f"Form 1065 line 4 source {index + 1} period-end date is outside the return period.")
        if type(row["is_ptp"]) is not bool or type(row["basis_limit_reviewed"]) is not bool:
            raise ValueError("Form 1065 line 4 PTP and basis-limit review indicators must be explicit booleans.")
        ordinary = _amount(row["ordinary_income_loss"], f"source {index + 1} ordinary income/loss")
        portfolio = _amount(row["portfolio_income_loss"], f"source {index + 1} portfolio income/loss")
        rental = _amount(row["rental_activity_income_loss"], f"source {index + 1} rental activity income/loss")
        if row["is_ptp"] and ordinary != ZERO or portfolio != ZERO or rental != ZERO:
            raise ValueError("PTP, portfolio, and rental activity amounts are not reportable on Form 1065 line 4.")
        if ordinary < ZERO and not row["basis_limit_reviewed"]:
            raise ValueError("Form 1065 line 4 partnership loss requires a reviewed basis limitation review.")
        key = (row["ein"], source_end)
        if key in seen:
            raise ValueError(f"Duplicate Form 1065 line 4 source for EIN and period end {source_end}.")
        seen.add(key)
        total += ordinary
        statement.append({"name": row["name"].strip(), "address": row["address"].strip(),
                          "ein": row["ein"], "entity_kind": row["entity_kind"],
                          "period_end": source_end.isoformat(), "ordinary_income_loss": ordinary})
    return {"form": "Form 1065", "tax_year": 2025, "line4": total, "statement": statement,
            "source_hashes": {"form_1065_2025": "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
                              "instructions_1065_2025": "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786"}}
