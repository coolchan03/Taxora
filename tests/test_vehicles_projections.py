from datetime import date
from decimal import Decimal

import pytest

from taxora.graph import MISSING
from taxora.money import Money
from taxora.projections import Assumption, project
from taxora.vehicles import MileageRate, Trip, VehicleYear, evaluate_vehicle

# Synthetic rates for tests; real rates come from the year package.
RATES = [MileageRate(2022, Decimal("50"), "Synthetic H1", date(2022, 1, 1), date(2022, 6, 30)),
         MileageRate(2022, Decimal("60"), "Synthetic H2", date(2022, 7, 1), date(2022, 12, 31))]


def vehicle(trips, **kw):
    base = dict(vehicle_id="V1", tax_year=2022, odometer_start=Decimal(10000), odometer_end=Decimal(20000),
                trips=tuple(trips), actual_expenses=Money("8000"))
    base.update(kw)
    return VehicleYear(**base)


def test_business_use_and_both_methods():
    trips = [Trip(date(2022, 3, 1), Decimal(4000), "Client visits", True),
             Trip(date(2022, 9, 1), Decimal(2000), "Site work", True),
             Trip(date(2022, 10, 1), Decimal(1000), "", False)]
    r, d = evaluate_vehicle(vehicle(trips, parking_and_tolls=Money("100"), depreciation=Money("1500")), RATES)
    assert d == []
    assert r.business_use_percent == Decimal("60.00")
    assert r.standard == Money("3300.00")  # 4000*.50 + 2000*.60 + 100
    assert r.actual == Money("6400.00")  # 60% of 8000 + 1500 + 100


def test_evidence_problems_are_flagged():
    trips = [Trip(date(2022, 3, 1), Decimal(4000), " ", True), Trip(date(2021, 3, 1), Decimal(1), "x", False)]
    _, d = evaluate_vehicle(vehicle(trips), RATES[:1])
    assert {x.code for x in d} == {"VEHICLE_TRIP_PURPOSE", "VEHICLE_TRIP_YEAR"}
    r, d = evaluate_vehicle(vehicle([Trip(date(2022, 8, 1), Decimal(10), "Bank", True)]), RATES[:1])
    assert r.standard is None and d[0].code == "VEHICLE_RATE"
    _, d = evaluate_vehicle(vehicle([], odometer_end=Decimal(10000)), RATES)
    assert {x.code for x in d} == {"VEHICLE_ODOMETER", "VEHICLE_NO_EVIDENCE"}


def test_projection_keeps_missing_and_records_assumptions():
    current = {"wages": Money("100000"), "interest": Money("200"), "k1_income": MISSING}
    p = project(current, 2024, [Assumption("wages", "Raise announced", growth_percent=Decimal("3")),
                                Assumption("interest", "Account closed", replace_with=Money(0))],
                default_growth=Decimal("0"))
    assert p.to_year == 2025 and p.purpose.startswith("planning")
    assert p.inputs() == {"interest": Money(0), "k1_income": MISSING, "wages": Money("103000.00")}
    assert p.missing() == ["k1_income"]
    assert p.values["wages"].assumption.reason == "Raise announced"
    with pytest.raises(ValueError):
        Assumption("wages", "both set", growth_percent=Decimal(1), replace_with=Money(1))
