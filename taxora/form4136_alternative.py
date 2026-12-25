"""2025 Form 4136 line 11 alternative-fuel nontaxable-use calculations."""
from decimal import Decimal, ROUND_HALF_UP

from .money import money
from .diagnostics import refuse


FUELS = {
    "lpg": {"line": "11a", "crn": "419", "units": {"gallons": Decimal("1.353"), "pounds": Decimal("5.75")},
            "rate": Decimal("0.183"), "bus_rate": Decimal("0.109")},
    "p_series": {"line": "11b", "crn": "420", "units": {"gallons": Decimal("1")},
                 "rate": Decimal("0.183"), "bus_rate": Decimal("0.110")},
    "cng": {"line": "11c", "crn": "421", "units": {"pounds": Decimal("5.66"), "cubic_feet": Decimal("123.57")},
            "rate": Decimal("0.183"), "bus_rate": Decimal("0.109")},
    "liquefied_hydrogen": {"line": "11d", "crn": "422", "units": {"gallons": Decimal("1")},
                            "rate": Decimal("0.183"), "bus_rate": Decimal("0.110")},
    "coal_liquid": {"line": "11e", "crn": "423", "units": {"gallons": Decimal("1")},
                    "rate": Decimal("0.243"), "bus_rate": Decimal("0.170")},
    "biomass_liquid": {"line": "11f", "crn": "424", "units": {"gallons": Decimal("1")},
                       "rate": Decimal("0.243"), "bus_rate": Decimal("0.170")},
    "lng": {"line": "11g", "crn": "425", "units": {"gallons": Decimal("1.71"), "pounds": Decimal("6.06")},
            "rate": Decimal("0.243"), "bus_rate": Decimal("0.169")},
    "biomass_gas": {"line": "11h", "crn": "435", "units": {"gallons": Decimal("1")},
                    "rate": Decimal("0.183"), "bus_rate": Decimal("0.110")},
}

USES = ("1", "2", "4", "5", "6", "7", "11", "13", "14", "15")
FIELDS = tuple(field for fuel in FUELS for field in
               (f"alternative_{fuel}_quantity", f"alternative_{fuel}_unit", f"alternative_{fuel}_cost",
                f"alternative_{fuel}_use_type"))


def compute(row, use_type, reviewed):
    """Return line-ready claim rows; quantities are converted to GGE/DGE as instructed."""
    claims = {}
    for fuel, rule in FUELS.items():
        quantity_key, unit_key, cost_key = (f"alternative_{fuel}_{suffix}" for suffix in ("quantity", "unit", "cost"))
        raw = str(row.get(quantity_key, "0"))
        if not raw.replace(".", "", 1).isdigit() or raw.count(".") > 1:
            raise refuse('Form 4136', '11', "Enter nonnegative line 11 fuel quantity with up to three decimals.", "Enter nonnegative line 11 fuel quantity with up to three decimals.")
        if "." in raw and len(raw.rsplit(".", 1)[1]) > 3:
            raise refuse('Form 4136', '11', "Enter nonnegative line 11 fuel quantity with up to three decimals.", "Enter nonnegative line 11 fuel quantity with up to three decimals.")
        quantity = Decimal(raw)
        unit = row.get(unit_key, "")
        cost = money(row.get(cost_key, 0))
        if quantity < 0 or cost < 0 or bool(quantity) != bool(cost):
            raise refuse('Form 4136', '11', "Match each Form 4136 line 11 fuel quantity with its actual cost.", "Match each Form 4136 line 11 fuel quantity with its actual cost.")
        if quantity and unit not in rule["units"]:
            raise refuse('Form 4136', 'n/a', f"Choose a supported measurement unit for alternative fuel {fuel}.", f"Choose a supported measurement unit for alternative fuel {fuel}.")
        if not quantity and unit not in ("", None) and unit not in rule["units"]:
            raise refuse('Form 4136', 'n/a', f"Choose a supported measurement unit for alternative fuel {fuel}.", f"Choose a supported measurement unit for alternative fuel {fuel}.")
        equivalents = ((quantity / rule["units"][unit]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                       if quantity else Decimal("0"))
        explicit_type = row.get(f"alternative_{fuel}_use_type")
        fuel_use_type = explicit_type or use_type
        if not quantity and explicit_type not in (None, ""):
            raise refuse('Form 4136', 'see message', f"Form 4136 line {rule['line']} use type requires positive qualified fuel quantity.", f"Form 4136 line {rule['line']} use type requires positive qualified fuel quantity.")
        if quantity and fuel_use_type not in USES:
            raise refuse('Form 4136', '11', "Form 4136 line 11 requires a permitted alternative-fuel type of use.", "Form 4136 line 11 requires a permitted alternative-fuel type of use.")
        rate = rule["bus_rate"] if fuel_use_type == "5" else rule["rate"]
        credit = (equivalents * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if quantity and reviewed is not True:
            raise refuse('Form 4136', '11', "Review ultimate-purchaser status, federal tax paid, eligible type of use, and no duplicate fuel credit for Form 4136 line 11.", "Review ultimate-purchaser status, federal tax paid, eligible type of use, and no duplicate fuel credit for Form 4136 line 11.")
        if quantity:
            claims[rule["line"]] = {"fuel": fuel, "quantity": quantity, "unit": unit,
                                     "gallons": equivalents, "cost": cost, "rate": rate,
                                     "credit": credit, "crn": rule["crn"], "use_type": fuel_use_type}
    if not claims and use_type not in (None, ""):
        raise refuse('Form 4136', '11', "Form 4136 line 11 shared use type requires a positive alternative-fuel quantity.", "Form 4136 line 11 shared use type requires a positive alternative-fuel quantity.")
    return claims
