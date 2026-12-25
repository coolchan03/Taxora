"""Shared part-year resident and nonresident allocation base for state returns.

This module is an allocation framework only. It applies no state rate, deduction or
credit and it does not decide which income a state taxes. Each state package wires
these helpers to its own reviewed form and instructions, and refuses what is not
pinned. Nothing here is active in Taxora v1.0 until the state packages are switched
on (see taxora/release_scope.py).

Conventions (documented so every state uses the same arithmetic):
- Periods are inclusive calendar dates inside one tax year. Periods may not overlap.
- ``proration_factor`` is resident days divided by the days in the year, rounded
  half-up to 12 decimal places, with 0 and full-year kept exact (0 and 1).
- ``allocate_by_days`` multiplies the amount by the factor in a 38-digit Decimal
  context, rounds the resident part half-up to the cent, and gives the cent
  remainder to the nonresident part, so the two parts always add back to the input.
- ``part_year_income`` treats ``directly_allocated`` as income the state may tax in
  full (for example state-source income earned while a nonresident). The rest of
  the total is prorated by resident days. Direct allocation cannot exceed the total,
  and must be zero when total income is negative; losses are prorated only.
- ``nonresident_taxable_income`` returns state-source income, refused when it is
  negative or above total income. State-specific loss and deduction rules belong
  to each state package.
- Amounts use exact decimal cents (taxora.money); floats are refused.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import CENT, arithmetic_context, money
from .diagnostics import refuse

RESIDENT = "resident"
PART_YEAR_RESIDENT = "part_year_resident"
NONRESIDENT = "nonresident"
RESIDENCY_STATUSES = (RESIDENT, PART_YEAR_RESIDENT, NONRESIDENT)

FACTOR_PLACES = 12
FACTOR_QUANTUM = Decimal("1").scaleb(-FACTOR_PLACES)
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


@dataclass(frozen=True)
class ResidencyPeriod:
    """One inclusive period of residency inside a tax year."""

    start: date
    end: date

    def __post_init__(self):
        start = _as_date(self.start, "Period start")
        end = _as_date(self.end, "Period end")
        if end < start:
            raise refuse('State Residency', 'n/a', f"Residency period ends before it starts ({start.isoformat()} to {end.isoformat()}).", f"Residency period ends before it starts ({start.isoformat()} to {end.isoformat()}).")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @classmethod
    def of(cls, start, end) -> "ResidencyPeriod":
        """Build a period from date objects or ISO YYYY-MM-DD strings."""
        return cls(_as_date(start, "Period start"), _as_date(end, "Period end"))

    def as_dict(self) -> dict:
        return {"start": self.start.isoformat(), "end": self.end.isoformat(), "days": self.days}


def _as_date(value, label: str) -> date:
    if isinstance(value, datetime):
        raise refuse('State Residency', 'n/a', f"{label} must be a calendar date, not a date and time.", f"{label} must be a calendar date, not a date and time.")
    if isinstance(value, date):
        return value
    if isinstance(value, str) and _ISO_DATE.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise refuse('State Residency', 'n/a', f"{label} is not a real calendar date: {value!r}.", f"{label} is not a real calendar date: {value!r}.")
    raise refuse('State Residency', 'n/a', f"{label} must be a date or an ISO YYYY-MM-DD string.", f"{label} must be a date or an ISO YYYY-MM-DD string.")


def _year(year) -> int:
    if type(year) is not int or not 1 <= year <= 9999:
        raise refuse('State Residency', 'n/a', "Tax year must be a four-digit whole year.", "Tax year must be a four-digit whole year.")
    return year


def days_in_year(year: int) -> int:
    """365 or 366 days for a calendar tax year."""
    year = _year(year)
    return (date(year + 1, 1, 1) - date(year, 1, 1)).days if year < 9999 else 365


def year_bounds(year: int) -> tuple:
    """First and last calendar day of the tax year."""
    year = _year(year)
    return date(year, 1, 1), date(year, 12, 31)


def validate_periods(periods, year: int, *, allow_empty: bool = False) -> tuple:
    """Return residency periods sorted and checked against the tax year."""
    year = _year(year)
    first, last = year_bounds(year)
    items = list(periods)
    if not items:
        if allow_empty:
            return ()
        raise refuse('State Residency', 'n/a', "At least one residency period is required.", "At least one residency period is required.")
    checked = []
    for item in items:
        if not isinstance(item, ResidencyPeriod):
            raise refuse('State Residency', 'n/a', "Each residency period must be a ResidencyPeriod.", "Each residency period must be a ResidencyPeriod.")
        if item.start < first or item.end > last:
            raise refuse('State Residency', 'n/a', f"Residency period {item.start.isoformat()} to {item.end.isoformat()} is outside tax year {year}.", f"Residency period {item.start.isoformat()} to {item.end.isoformat()} is outside tax year {year}.")
        checked.append(item)
    checked.sort(key=lambda p: (p.start, p.end))
    for previous, current in zip(checked, checked[1:]):
        if current.start <= previous.end:
            raise refuse('State Residency', 'n/a', "Residency periods overlap: "
                f"{previous.start.isoformat()} to {previous.end.isoformat()} and "
                f"{current.start.isoformat()} to {current.end.isoformat()}.", "Residency periods overlap: "
                f"{previous.start.isoformat()} to {previous.end.isoformat()} and "
                f"{current.start.isoformat()} to {current.end.isoformat()}.")
    return tuple(checked)


def is_full_year(periods, year: int) -> bool:
    """True when the periods cover every day from January 1 through December 31."""
    year = _year(year)
    checked = validate_periods(periods, year, allow_empty=True)
    if not checked:
        return False
    first, last = year_bounds(year)
    cursor = first
    for period in checked:
        if period.start != cursor:
            return False
        cursor = period.end + timedelta(days=1)
    return cursor > last


def residency_status(periods, year: int) -> str:
    """'resident', 'part_year_resident' or 'nonresident' from residency periods."""
    year = _year(year)
    checked = validate_periods(periods, year, allow_empty=True)
    if not checked:
        return NONRESIDENT
    return RESIDENT if is_full_year(checked, year) else PART_YEAR_RESIDENT


def resident_days(periods, year: int) -> int:
    """Total resident days in the tax year (0 when there are no periods)."""
    checked = validate_periods(periods, year, allow_empty=True)
    return sum(p.days for p in checked)


def proration_factor(resident_days_count: int, year: int) -> Decimal:
    """Resident days / days in the year, half-up to 12 places; 0 and 1 stay exact."""
    year = _year(year)
    total = days_in_year(year)
    if type(resident_days_count) is not int or not 0 <= resident_days_count <= total:
        raise refuse('State Residency', 'n/a', f"Resident days must be a whole number from 0 through {total} for tax year {year}.", f"Resident days must be a whole number from 0 through {total} for tax year {year}.")
    if resident_days_count == 0:
        return Decimal("0")
    if resident_days_count == total:
        return Decimal("1")
    with localcontext(arithmetic_context()) as ctx:
        ctx.prec = 38
        return (Decimal(resident_days_count) / Decimal(total)).quantize(FACTOR_QUANTUM, rounding=ROUND_HALF_UP)


def _amount(value, label: str) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise refuse('State Residency', 'n/a', f"{label} must be an exact amount in dollars (int, string or Decimal), not a float or bool.", f"{label} must be an exact amount in dollars (int, string or Decimal), not a float or bool.")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse('State Residency', 'n/a', f"{label} must be a finite amount.", f"{label} must be a finite amount.")
        value = str(value)
    elif isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        raise refuse('State Residency', 'n/a', f"{label} must be an exact amount in dollars (int, string or Decimal).", f"{label} must be an exact amount in dollars (int, string or Decimal).")
    try:
        return money(value.strip())
    except ValueError:
        raise refuse('State Residency', 'n/a', f"{label} must be a finite dollar amount with at most two decimals: {value!r}.", f"{label} must be a finite dollar amount with at most two decimals: {value!r}.") from None


def _check_count(resident_days_count, year: int) -> int:
    total = days_in_year(year)
    if type(resident_days_count) is not int or not 0 <= resident_days_count <= total:
        raise refuse('State Residency', 'n/a', f"Resident days must be a whole number from 0 through {total} for tax year {year}.", f"Resident days must be a whole number from 0 through {total} for tax year {year}.")
    return resident_days_count


def allocate_by_days(amount, resident_days_count: int, year: int) -> dict:
    """Split an amount into resident-day and nonresident-day parts (cents add back).

    The resident part is amount x factor, rounded half-up to the cent. The
    nonresident part is the cent remainder, so both parts always sum to the input.
    """
    year = _year(year)
    value = _amount(amount, "Amount")
    _check_count(resident_days_count, year)
    factor = proration_factor(resident_days_count, year)
    with localcontext(arithmetic_context()):
        resident = (value * factor).quantize(CENT, rounding=ROUND_HALF_UP)
    nonresident = value - resident
    return {
        "resident": resident,
        "nonresident": nonresident,
        "factor": factor,
        "resident_days": resident_days_count,
        "total_days": days_in_year(year),
        "year": year,
    }


def part_year_income(total, resident_days_count: int, year: int, directly_allocated=None) -> dict:
    """State and other-state shares of total income for a part-year resident.

    ``directly_allocated`` is income the state may tax in full outside the proration
    pool (for example state-source income earned while a nonresident). The remaining
    pool is split by resident days with allocate_by_days. When omitted, the whole
    total is prorated. Refused: negative direct allocation, a direct allocation
    above total income, and a positive direct allocation with negative total income.
    """
    year = _year(year)
    value = _amount(total, "Total income")
    direct = Decimal("0.00") if directly_allocated is None else _amount(directly_allocated, "Directly allocated income")
    if direct < 0:
        raise refuse('State Residency', 'n/a', "Directly allocated state-source income cannot be negative.", "Directly allocated state-source income cannot be negative.")
    if direct > 0 and value < 0:
        raise refuse('State Residency', 'n/a', "A positive directly allocated amount is not supported when total income is negative; allocate the loss by proration only.", "A positive directly allocated amount is not supported when total income is negative; allocate the loss by proration only.")
    if value >= 0 and direct > value:
        raise refuse('State Residency', 'n/a', f"Directly allocated income ({direct}) cannot be more than total income ({value}).", f"Directly allocated income ({direct}) cannot be more than total income ({value}).")
    pool = value - direct
    pooled = allocate_by_days(pool, resident_days_count, year)
    state_share = pooled["resident"] + direct
    return {
        "state_share": state_share,
        "other_share": pooled["nonresident"],
        "directly_allocated": direct,
        "prorated_resident": pooled["resident"],
        "prorated_other": pooled["nonresident"],
        "factor": pooled["factor"],
        "resident_days": pooled["resident_days"],
        "total_days": pooled["total_days"],
        "year": year,
    }


def nonresident_taxable_income(total, source_state_amount) -> Decimal:
    """State-source income for a nonresident, with over-allocation refused."""
    value = _amount(total, "Total income")
    source = _amount(source_state_amount, "State-source income")
    if source < 0:
        raise refuse('State Residency', 'n/a', "State-source income cannot be negative; state loss rules are applied by the state package.", "State-source income cannot be negative; state loss rules are applied by the state package.")
    if source > 0 and value < 0:
        raise refuse('State Residency', 'n/a', "State-source income cannot be positive when total income is negative.", "State-source income cannot be positive when total income is negative.")
    if value >= 0 and source > value:
        raise refuse('State Residency', 'n/a', f"State-source income ({source}) cannot be more than total income ({value}).", f"State-source income ({source}) cannot be more than total income ({value}).")
    return source
