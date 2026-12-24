"""Reviewed source statement and arithmetic for Form 1065 page 1, line 4.

The amount on each source is a reviewed ordinary-income amount from a Schedule
K-1 (Form 1065/1041) or foreign partnership, estate, or trust. The workpaper
checks source identity, year-end inclusion, line-4 classification, and basis
review for losses; it does not derive the other entity's K-1 or other limitations.

Amounts that don't belong on line 4 are routed, per the 2025 Instructions for Form 1065,
page 1 line 4: ordinary income (loss) from a PTP goes "separately on Schedule K, line 11, and
in box 11 of Schedule K-1 using code ZZ"; rental real estate income (loss) goes to "Form 8825,
line 22a"; other rental activity and portfolio income (loss) go "on Schedules K and K-1". A
nonzero rental amount needs rental_kind ("real_estate" or "other", Schedule K line 3a), and a
nonzero portfolio amount needs portfolio_lines, the Schedule K lines it goes on (5, 6a, 7, 8,
9a or 11), adding up to it.

Sources: 2025 Instructions for Form 1065, p. 19, SHA-256
f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786; 2025 Form
1065, page 1, SHA-256 0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f.
"""
from datetime import date
from decimal import Decimal
import re

from taxora.money import money

ZERO = Decimal("0.00")
KINDS = {"partnership", "estate", "trust", "foreign_partnership", "foreign_estate", "foreign_trust"}
FIELDS = {"name", "address", "ein", "entity_kind", "period_end", "ordinary_income_loss",
          "portfolio_income_loss", "rental_activity_income_loss", "is_ptp", "basis_limit_reviewed"}
OPTIONAL = {"rental_kind", "portfolio_lines"}
PORTFOLIO_LINES = ("5", "6a", "7", "8", "9a", "11")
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


def compute_line4(*, return_period_start, return_period_end, sources, tax_year=2025):
    """Sum line-4 ordinary amounts and return the required entity statement rows.

    The 2024 Instructions for Form 1065, line 4, read the same except that rental real estate income
    (loss) goes on Form 8825 (Rev. November 2018) line 20a (compared 2026-12-24); the route keeps its
    key, form8825_22a, and its "line" names the year's line."""
    from taxora.form1120_year_sources import business_source, validate_business_year
    validate_business_year(tax_year)
    f_src = business_source("f1065", tax_year)
    i_src = business_source("i1065", tax_year)
    start = _date(return_period_start, "return period start")
    end = _date(return_period_end, "return period end")
    if start > end or end.year not in {tax_year, tax_year + 1}:
        raise ValueError(f"Form 1065 line 4 requires a valid return period for the {tax_year} filing year.")
    if type(sources) is not list:
        raise ValueError("Form 1065 line 4 sources must be a list.")
    statement = []
    seen = set()
    routed = {"schedule_k_11_zz": [], "form8825_22a": [], "schedule_k_3a": [], "schedule_k_portfolio": []}
    total = ZERO
    for index, row in enumerate(sources):
        if type(row) is not dict:
            raise ValueError(f"Form 1065 line 4 source {index + 1} must be an object.")
        unknown = set(row) - FIELDS - OPTIONAL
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
        if min(ordinary, portfolio, rental) < ZERO and not row["basis_limit_reviewed"]:
            raise ValueError("Form 1065 line 4 partnership loss requires a reviewed basis limitation review.")
        label = {"name": row["name"].strip(), "ein": row["ein"]}
        if row["is_ptp"]:
            if ordinary != ZERO:
                routed["schedule_k_11_zz"].append({**label, "amount": ordinary})
            ordinary = ZERO
        if rental != ZERO:
            kind = row.get("rental_kind")
            if kind == "real_estate":
                routed["form8825_22a"].append({**label, "amount": rental})
            elif kind == "other":
                routed["schedule_k_3a"].append({**label, "amount": rental})
            else:
                raise ValueError("A Form 1065 line 4 source with rental activity income (loss) needs rental_kind "
                                 "\"real_estate\" (Form 8825 line 22a) or \"other\" (Schedule K line 3a).")
        elif "rental_kind" in row:
            raise ValueError("rental_kind is only for a nonzero rental activity amount.")
        if portfolio != ZERO:
            lines = row.get("portfolio_lines")
            if type(lines) is not dict or not lines or set(lines) - set(PORTFOLIO_LINES):
                raise ValueError("A Form 1065 line 4 source with portfolio income (loss) needs portfolio_lines on "
                                 "Schedule K lines " + ", ".join(PORTFOLIO_LINES) + ".")
            split = {k: _amount(v, f"source {index + 1} portfolio line {k}") for k, v in lines.items()}
            if sum(split.values(), ZERO) != portfolio:
                raise ValueError(f"Form 1065 line 4 source {index + 1} portfolio_lines don't add up to its portfolio amount.")
            for k, v in split.items():
                if v != ZERO:
                    routed["schedule_k_portfolio"].append({**label, "line": k, "amount": v})
        elif "portfolio_lines" in row:
            raise ValueError("portfolio_lines is only for a nonzero portfolio amount.")
        key = (row["ein"], source_end)
        if key in seen:
            raise ValueError(f"Duplicate Form 1065 line 4 source for EIN and period end {source_end}.")
        seen.add(key)
        total += ordinary
        if row["is_ptp"]:
            continue  # nothing of a PTP's goes on line 4, so it isn't on the line 4 statement
        statement.append({"name": row["name"].strip(), "address": row["address"].strip(),
                          "ein": row["ein"], "entity_kind": row["entity_kind"],
                          "period_end": source_end.isoformat(), "ordinary_income_loss": ordinary})
    return {"form": "Form 1065", "tax_year": tax_year, "line4": total, "statement": statement, "routed": routed,
            "form8825_line": "22a" if tax_year == 2025 else "20a",
            "source_hashes": {f"form_1065_{tax_year}": _sha(f_src),
                              f"instructions_1065_{tax_year}": _sha(i_src)}}


def _sha(src):
    """business_source gives a registry Source for 2025 and a dict for 2024."""
    return src["sha256"] if type(src) is dict else src.sha256
