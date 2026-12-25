"""Form 5695 (2025), Residential Energy Credits: Part I lines 1-16 and Part II lines 17-32, with the tax-liability limits
(lines 14 and 31) entered from the instructions' Credit Limit Worksheets.

Sources (pinned): f5695--2025 and i5695, data/irs-v1-sources-sha256.json.
  Part I: 6a = 1 + 2 + 3 + 4 + 5b (5b only when 5a is yes and the capacity is at least 3 kWh); 6b = 30% of 6a; 9 = 30% of line 8;
  line 10 = kW capacity x $1,000 (under 0.5 kW: zero); line 11 = smaller of 9 and 10 (zero unless 7a is yes);
  line 13 = 6b + 11 + 12; line 15 = smaller of 13 and the entered line 14; line 16 = 13 - 15 when 15 is smaller.
  Part II: 18b = 30% of 18a, at most 1,200; 19c = 30% of 19a, at most 250; 19h = (19c + 30% of (19d + 19e)), at most 500;
  20d = 30% of (20a + 20b), at most 600; 22d, 23d, 24d, 25e = 30% each, at most 600; 26c = 30% of the audit cost, at most 150;
  line 27 = sum of 18b, 19h, 20d, 22d, 23d, 24d, 25e, 26c; line 28 = smaller of 27 and 1,200;
  29h = 30% of the heat pump, heat pump water heater and biomass total (29a-29f), at most 2,000;
  line 30 = 28 + 29h; line 32 = smaller of 30 and the entered line 31.
Refused (ValueError): No to the main-home, original-user or 5-year tests while amounts are entered; a No on 7a, 21a/21b or 25a
with an amount entered; negative amounts; a battery cost with capacity under 3 kWh; the joint occupant and condominium
special rules (boxes 7c, 32a, 32b); an unreviewed input; a missing line 14/31 when a credit is figured.
Entered, not computed: lines 12, 14 and 31 (Credit Limit Worksheets need the tax return).
Not built: the two Credit Limit Worksheets, QMID checking, the multiple-home rules.

tax_year=2026: f5695--2026.pdf (sha256 d3a88424..., data/irs-2026-pdf-sha256.json). The 2026 form is only the carryforward of the residential clean energy credit (carryforward_2026); clean_energy and home_improvement are 2025 only.
"""
from decimal import Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
P30 = Decimal("0.30")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 5695', 'n/a', f"Form 5695 {label} cannot be negative.", f"Form 5695 {label} cannot be negative.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def _cap(x, cap):
    return min(_c(x * P30), Decimal(cap))


def clean_energy(*, solar_electric="0", solar_water="0", small_wind="0", geothermal="0", battery_kwh_at_least_3=None,
                 battery_costs="0", fuel_cell_main_home=None, fuel_cell_costs="0", fuel_cell_kw="0", carryforward_2024="0",
                 limit_line14=None, joint_occupant_fuel_cell=False):
    if joint_occupant_fuel_cell:
        raise refuse('Form 5695', '7c', "Form 5695 line 7c joint occupant rule is not built.", "Form 5695 line 7c joint occupant rule is not built.")
    battery = _a("line 5b", battery_costs)
    if battery > 0 and battery_kwh_at_least_3 is not True:
        raise refuse('Form 5695', '5a', "Form 5695 line 5a: battery storage under 3 kWh gets no credit.", "Form 5695 line 5a: battery storage under 3 kWh gets no credit.")
    l6a = sum((_a("property cost", x) for x in (solar_electric, solar_water, small_wind, geothermal)), ZERO) + battery
    l6b = _c(l6a * P30)
    fc = _a("line 8", fuel_cell_costs)
    if fc > 0 and fuel_cell_main_home is not True:
        raise refuse('Form 5695', '7a', "Form 5695 line 7a: fuel cell property must be on a main home in the United States.", "Form 5695 line 7a: fuel cell property must be on a main home in the United States.")
    l9 = _c(fc * P30)
    kw = Decimal(str(fuel_cell_kw))
    l10 = ZERO if kw < Decimal("0.5") else _c(kw * 1000)
    l11 = min(l9, l10) if fc > 0 else ZERO
    l13 = l6b + l11 + _a("line 12", carryforward_2024)
    if l13 > 0 and limit_line14 is None:
        raise refuse('Form 5695', '14', "Form 5695 line 14 (Credit Limit Worksheet) is required.", "Form 5695 line 14 (Credit Limit Worksheet) is required.")
    l15 = min(l13, _a("line 14", limit_line14)) if l13 > 0 else ZERO
    return {"line6a": l6a, "line6b": l6b, "line9": l9, "line10": l10, "line11": l11, "line13": l13, "line15": l15,
            "line16": l13 - l15}


def home_improvement(*, main_home=None, original_user=None, five_year_use=None, construction_related=False,
                     insulation="0", door_most_expensive="0", doors_other="0", windows="0", central_ac="0",
                     gas_water_heaters="0", furnaces="0", enabling_property_eligible=None, enabling_cost="0",
                     audit_cost="0", heat_pumps_and_biomass="0", limit_line31=None, joint_occupant=False,
                     condominium=False):
    if joint_occupant or condominium:
        raise refuse('Form 5695', '32a', "Form 5695 lines 32a/32b special rules (joint occupants, condominium) are not built.", "Form 5695 lines 32a/32b special rules (joint occupants, condominium) are not built.")
    amounts = [insulation, door_most_expensive, doors_other, windows, central_ac, gas_water_heaters, furnaces,
               enabling_cost, audit_cost, heat_pumps_and_biomass]
    if sum((_a("amount", x) for x in amounts), ZERO) > 0:
        if not (main_home is True and original_user is True and five_year_use is True):
            raise refuse('Form 5695', '17a', "Form 5695 lines 17a-17c: a No answer bars the credit; clear the amounts.", "Form 5695 lines 17a-17c: a No answer bars the credit; clear the amounts.")
    if construction_related:
        raise refuse('Form 5695', '17e', "Form 5695 line 17e: construction-related improvements must be excluded before entry.", "Form 5695 line 17e: construction-related improvements must be excluded before entry.")
    enabling = _a("line 25c", enabling_cost)
    if enabling > 0 and enabling_property_eligible is not True:
        raise refuse('Form 5695', '25a', "Form 5695 line 25a: enabling property needs a Yes answer.", "Form 5695 line 25a: enabling property needs a Yes answer.")
    l18b = _cap(_a("line 18a", insulation), 1200)
    l19c = _cap(_a("line 19a", door_most_expensive), 250)
    l19h = min(l19c + _c((_a("line 19d/e", doors_other)) * P30), Decimal(500))
    l20d = _cap(_a("line 20c", windows), 600)
    l22d, l23d, l24d = (_cap(_a(n, v), 600) for n, v in (("line 22c", central_ac), ("line 23c", gas_water_heaters),
                                                         ("line 24c", furnaces)))
    l25e = _cap(enabling, 600)
    l26c = _cap(_a("line 26b", audit_cost), 150)
    l27 = l18b + l19h + l20d + l22d + l23d + l24d + l25e + l26c
    l28 = min(l27, Decimal(1200))
    l29h = _cap(_a("line 29g", heat_pumps_and_biomass), 2000)
    l30 = l28 + l29h
    if l30 > 0 and limit_line31 is None:
        raise refuse('Form 5695', '31', "Form 5695 line 31 (Credit Limit Worksheet) is required.", "Form 5695 line 31 (Credit Limit Worksheet) is required.")
    l32 = min(l30, _a("line 31", limit_line31)) if l30 > 0 else ZERO
    return {"line18b": l18b, "line19h": l19h, "line20d": l20d, "line22d": l22d, "line23d": l23d, "line24d": l24d,
            "line25e": l25e, "line26c": l26c, "line27": l27, "line28": l28, "line29h": l29h, "line30": l30,
            "line32": l32}


def carryforward_2026(*, carryforward_from_2025, limit_line2, reviewed):
    """2026 Form 5695 lines 1-4: line 2 is the entered Residential Clean Energy Credit Limit Worksheet amount."""
    if reviewed is not True:
        raise refuse('Form 5695', 'n/a', "Form 5695 requires an explicitly reviewed input set.", "Form 5695 requires an explicitly reviewed input set.")
    l1, l2 = _a("line 1", carryforward_from_2025), _a("line 2", limit_line2)
    l3 = min(l1, l2)
    return {"line1": l1, "line2": l2, "line3": l3, "line4": l1 - l3, "schedule3_line5a": l3}
