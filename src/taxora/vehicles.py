"""Vehicle business use: mileage evidence, standard mileage and actual expenses.

The standard mileage rate and the rules on when each method may be used
come from the year package and the preparer. This module totals the
mileage log, works out business use, prices both methods and shows the
difference; it does not pick the method.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

from .diagnostics import Diagnostic, Severity
from .money import Money

__all__ = ["Trip", "MileageRate", "VehicleYear", "VehicleResult", "evaluate_vehicle"]


@dataclass(frozen=True)
class Trip:
    day: date
    miles: Decimal
    purpose: str
    business: bool


@dataclass(frozen=True)
class MileageRate:
    tax_year: int
    cents_per_mile: Decimal
    citation: str
    start: date | None = None  # some years have two rates
    end: date | None = None

    def covers(self, d: date) -> bool:
        return d.year == self.tax_year and (self.start is None or d >= self.start) and (self.end is None or d <= self.end)


@dataclass(frozen=True)
class VehicleYear:
    vehicle_id: str
    tax_year: int
    odometer_start: Decimal
    odometer_end: Decimal
    trips: tuple[Trip, ...]
    actual_expenses: Money  # fuel, repairs, insurance and the like, before business use
    depreciation: Money = Money(0)  # from the depreciation module, business portion
    parking_and_tolls: Money = Money(0)  # business parking and tolls


@dataclass(frozen=True)
class VehicleResult:
    total_miles: Decimal
    business_miles: Decimal
    business_use_percent: Decimal
    standard: Money | None
    actual: Money


def evaluate_vehicle(v: VehicleYear, rates: Iterable[MileageRate]) -> tuple[VehicleResult, list[Diagnostic]]:
    t = f"vehicles/{v.vehicle_id}/{v.tax_year}"
    d: list[Diagnostic] = []
    total = v.odometer_end - v.odometer_start
    business_trips = [x for x in v.trips if x.business]
    business = sum((x.miles for x in business_trips), Decimal(0))
    logged = sum((x.miles for x in v.trips), Decimal(0))
    if total <= 0:
        d.append(Diagnostic("VEHICLE_ODOMETER", Severity.CRITICAL, "Ending odometer is not above the starting one.", t))
    if any(x.miles <= 0 for x in v.trips):
        d.append(Diagnostic("VEHICLE_TRIP_MILES", Severity.ERROR, "A trip has no miles.", t))
    if any(x.day.year != v.tax_year for x in v.trips):
        d.append(Diagnostic("VEHICLE_TRIP_YEAR", Severity.ERROR, "A trip falls outside the tax year.", t))
    if any(x.business and not x.purpose.strip() for x in v.trips):
        d.append(Diagnostic("VEHICLE_TRIP_PURPOSE", Severity.ERROR, "A business trip has no recorded purpose.", t,
                            citation="IRC §274(d)"))
    if total > 0 and logged > total:
        d.append(Diagnostic("VEHICLE_LOG_EXCEEDS", Severity.CRITICAL, "Logged miles exceed the odometer miles.", t))
    if not business_trips:
        d.append(Diagnostic("VEHICLE_NO_EVIDENCE", Severity.ERROR, "There is no business mileage evidence.", t,
                            citation="IRC §274(d)"))
    pct = (business / total * 100).quantize(Decimal("0.01"), ROUND_HALF_UP) if total > 0 else Decimal(0)
    rates = list(rates)
    standard: Money | None = Money(0)
    for trip in business_trips:
        match = [r for r in rates if r.covers(trip.day)]
        if len(match) != 1:
            d.append(Diagnostic("VEHICLE_RATE", Severity.CRITICAL,
                                f"No single mileage rate covers {trip.day.isoformat()}.", t))
            standard = None
            break
        standard = standard + (Money(match[0].cents_per_mile) * trip.miles / 100)
    if standard is not None:
        standard = (standard + v.parking_and_tolls).round_cents()
    actual = ((v.actual_expenses * (pct / 100)).round_cents() + v.depreciation + v.parking_and_tolls)
    return VehicleResult(total, business, pct, standard, actual), d
