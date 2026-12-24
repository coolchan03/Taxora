"""Reviewed 2025 Form 4136 and per-activity Schedule A calculations and printing."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
import re

from pypdf import PdfReader, PdfWriter

from .money import money
from .source_registry import require_verified
from . import form4136_vendor
from . import form4136_alternative

from .diagnostics import refuse

FORM = "Form 4136"


FIELDS = ("code", "make", "model", "equipment", "gas_gallons", "gas_cost", "diesel_gallons", "diesel_cost")
FARM_FIELDS = ("farm_gas_gallons", "farm_gas_cost", "farm_diesel_gallons", "farm_diesel_cost")
TRAIN_FIELDS = ("train_diesel_gallons", "train_diesel_cost")
BUS_FIELDS = ("bus_diesel_gallons", "bus_diesel_cost")
FISH_FIELDS = ("fishing_gas_gallons", "fishing_gas_cost")
AVIATION_FIELDS = ("aviation_gallons", "aviation_cost")
AVIATION_EXPORT_FIELDS = ("aviation_export_gallons", "aviation_export_cost")
AVIATION_LUST_FIELDS = ("aviation_lust_gallons", "aviation_lust_cost")
AVIATION_COMMERCIAL_FIELDS = ("aviation_commercial_gallons", "aviation_commercial_cost")
EXPORT_FIELDS = ("export_gas_gallons", "export_gas_cost", "export_diesel_gallons", "export_diesel_cost")
KEROSENE_FIELDS = ("kerosene_gallons", "kerosene_cost")
KEROSENE_FARM_FIELDS = ("kerosene_farm_gallons", "kerosene_farm_cost")
KEROSENE_BUS_FIELDS = ("kerosene_bus_gallons", "kerosene_bus_cost")
KEROSENE_EXPORT_FIELDS = ("kerosene_export_gallons", "kerosene_export_cost")
DIESEL_WATER_FIELDS = ("diesel_water_gallons", "diesel_water_cost")
DIESEL_WATER_EXPORT_FIELDS = ("diesel_water_export_gallons", "diesel_water_export_cost")
DIESEL_WATER_BLEND_FIELDS = ("diesel_water_blender_gallons", "diesel_water_blender_cost")
DYE_EXPORT_FIELDS = (
    "export_dyed_diesel_gallons", "export_dyed_diesel_cost",
    "export_gasoline_blendstock_gallons", "export_gasoline_blendstock_cost",
    "export_dyed_kerosene_gallons", "export_dyed_kerosene_cost",
)
CARD_ISSUER_FIELDS = (
    "card_issuer_diesel_gallons", "card_issuer_diesel_cost",
    "card_issuer_kerosene_gallons", "card_issuer_kerosene_cost",
    "card_issuer_aviation_kerosene_gallons", "card_issuer_aviation_kerosene_cost",
)
KEROSENE_REDUCED_FIELDS = ("kerosene_044_gallons", "kerosene_044_cost",
                           "kerosene_219_gallons", "kerosene_219_cost")
AVIATION_KEROSENE_RATES = {
    "aviation_kerosene_commercial_200": (Decimal("0.200"), "kerosene_commercial_aviation_reviewed", None),
    "aviation_kerosene_commercial_175": (Decimal("0.175"), "kerosene_commercial_aviation_reviewed", None),
    "aviation_kerosene_noncommercial_243": (
        Decimal("0.243"), "kerosene_noncommercial_aviation_reviewed", "1|9|10|11|13|15|16"),
    "aviation_kerosene_noncommercial_218": (
        Decimal("0.218"), "kerosene_noncommercial_aviation_reviewed", "1|9|10|11|13|15|16"),
    "aviation_kerosene_lust": (Decimal("0.001"), "kerosene_aviation_lust_reviewed", None),
}
AVIATION_KEROSENE_FIELDS = tuple(
    field for name in AVIATION_KEROSENE_RATES for field in (name + "_gallons", name + "_cost")
)
AVIATION_KEROSENE_TYPES = (
    "aviation_kerosene_noncommercial_243_use_type",
    "aviation_kerosene_noncommercial_218_use_type",
)
OPTIONAL_FIELDS = (*FARM_FIELDS, *TRAIN_FIELDS, *BUS_FIELDS, *FISH_FIELDS,
                   *AVIATION_FIELDS, *AVIATION_EXPORT_FIELDS, *AVIATION_LUST_FIELDS,
                   *AVIATION_COMMERCIAL_FIELDS, *EXPORT_FIELDS, *KEROSENE_FIELDS,
                   *KEROSENE_FARM_FIELDS, *KEROSENE_BUS_FIELDS, *KEROSENE_EXPORT_FIELDS,
                   *KEROSENE_REDUCED_FIELDS, *AVIATION_KEROSENE_FIELDS,
                   *DIESEL_WATER_FIELDS, *DIESEL_WATER_EXPORT_FIELDS, *DIESEL_WATER_BLEND_FIELDS,
                   *DYE_EXPORT_FIELDS, *form4136_alternative.FIELDS)
ACTIVITY_OPTIONAL_FIELDS = (
    "diesel_use_type", "gas_other_use_type", "aviation_use_type", *FISH_FIELDS,
    "kerosene_use_type",
    *FARM_FIELDS, *TRAIN_FIELDS, *BUS_FIELDS,
    *AVIATION_FIELDS, *AVIATION_EXPORT_FIELDS, *AVIATION_LUST_FIELDS, *AVIATION_COMMERCIAL_FIELDS,
    *EXPORT_FIELDS, *KEROSENE_FIELDS, *KEROSENE_FARM_FIELDS, *KEROSENE_BUS_FIELDS,
    *KEROSENE_EXPORT_FIELDS, *KEROSENE_REDUCED_FIELDS, *AVIATION_KEROSENE_FIELDS,
    *AVIATION_KEROSENE_TYPES, *DIESEL_WATER_FIELDS, *DIESEL_WATER_EXPORT_FIELDS,
    *DIESEL_WATER_BLEND_FIELDS, *DYE_EXPORT_FIELDS,
    "diesel_water_use_type",
    *form4136_alternative.FIELDS, "alternative_fuel_use_type",
)
RATES = {"gas": Decimal("0.183"), "diesel": Decimal("0.243")}
AVIATION_GAS_RATE = Decimal("0.193")
AVIATION_EXPORT_RATE = Decimal("0.194")
AVIATION_LUST_RATE = Decimal("0.001")
AVIATION_COMMERCIAL_RATE = Decimal("0.15")
EXPORT_RATES = {"export_gas": Decimal("0.184"), "export_diesel": Decimal("0.244")}
KEROSENE_RATE = Decimal("0.243")
KEROSENE_REDUCED_RATES = {"kerosene_044": Decimal("0.043"), "kerosene_219": Decimal("0.218")}


def compute(data):
    """i4136--2025.pdf pp. 1–4; f4136--2025.pdf pp. 1–2 and Schedule A fuel rows."""
    require_verified("i4136", 2025)
    require_verified("p510", 2025)
    require_verified("f4136", 2025)
    attestations = {
        "farm_use_reviewed", "train_use_reviewed", "bus_use_reviewed",
        "diesel_type8_use_reviewed", "diesel_type67_use_reviewed", "fishing_use_reviewed",
        "diesel_other_use_reviewed", "gas_bus_use_reviewed", "gas_other_use_reviewed",
        "aviation_use_reviewed", "aviation_export_reviewed", "aviation_lust_reviewed",
        "aviation_commercial_reviewed",
        "exported_fuel_reviewed", "kerosene_use_reviewed", "kerosene_offhighway_reviewed",
        "kerosene_bus_use_reviewed", "kerosene_commercial_aviation_reviewed",
        "kerosene_noncommercial_aviation_reviewed", "kerosene_aviation_lust_reviewed",
        "diesel_water_use_reviewed", "diesel_water_export_reviewed",
        "diesel_water_blending_reviewed", "diesel_water_blender_registration",
        "dyed_fuel_export_reviewed",
        "card_issuer_registration", "card_issuer_eligibility_reviewed",
        "card_issuer_aviation_kerosene_tax_rate",
        *CARD_ISSUER_FIELDS,
        "ultimate_vendor_claims",
        "ultimate_vendor_sales_reviewed",
        "alternative_fuel_use_reviewed",
    }
    if (not isinstance(data, dict) or set(data) - {"activities", "reviewed"} - attestations
            or data["reviewed"] is not True or type(data["activities"]) is not list or not data["activities"]):
        raise refuse('Form 4136', 'n/a', "Review each qualifying Form 4136 business activity and its fuel records.", 'Review each qualifying Form 4136 business activity and its fuel records.')
    vendor_result = form4136_vendor.compute(data.get("ultimate_vendor_claims", []), len(data["activities"]),
                                             data.get("ultimate_vendor_sales_reviewed", False))
    card_registration = data.get("card_issuer_registration", "")
    if (type(card_registration) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]{0,31}", card_registration.strip())):
        card_registration = ""
    else:
        card_registration = card_registration.strip()
    card_rate = data.get("card_issuer_aviation_kerosene_tax_rate", "0.219")
    if card_rate not in ("0.219", "0.244"):
        raise refuse('Form 4136', '13c', "Choose the tax-paid rate for Form 4136 line 13c.", 'Choose the tax-paid rate for Form 4136 line 13c.')
    card_issuer_claims = {}
    for fuel in ("diesel", "kerosene", "aviation_kerosene"):
        gallons_key, cost_key = f"card_issuer_{fuel}_gallons", f"card_issuer_{fuel}_cost"
        raw = str(data.get(gallons_key, "0"))
        if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw):
            raise refuse('Form 4136', '13', "Enter nonnegative Form 4136 line 13 gallons with up to three decimals.", 'Enter nonnegative Form 4136 line 13 gallons with up to three decimals.')
        gallons, cost = Decimal(raw), money(data.get(cost_key, 0))
        if cost < 0 or bool(gallons) != bool(cost):
            raise refuse('Form 4136', '13', "Match actual fuel costs to Form 4136 line 13 qualified gallons.", 'Match actual fuel costs to Form 4136 line 13 qualified gallons.')
        if gallons and (not card_registration or data.get("card_issuer_eligibility_reviewed") is not True):
            raise refuse('Form 4136', 'n/a', "Line 13 requires the IRS issuer registration and review of every issuer eligibility condition.", 'Check that you have the IRS issuer registration and review of every issuer eligibility condition.')
        rate = {"diesel": Decimal("0.243"), "kerosene": Decimal("0.243"),
                "aviation_kerosene": Decimal("0.243") if card_rate == "0.244" else Decimal("0.218")}[fuel]
        card_issuer_claims[fuel] = {"gallons": gallons, "cost": cost,
                                    "credit": (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)}
    activities = []
    seen = set()
    for row in data["activities"]:
        present_optional = set(row) - set(FIELDS) if isinstance(row, dict) else set()
        groups = (set(FARM_FIELDS), set(TRAIN_FIELDS), set(BUS_FIELDS), set(FISH_FIELDS),
                  set(AVIATION_FIELDS), set(AVIATION_EXPORT_FIELDS), set(AVIATION_LUST_FIELDS),
                  set(AVIATION_COMMERCIAL_FIELDS), set(KEROSENE_FIELDS),
                  set(KEROSENE_FARM_FIELDS), set(KEROSENE_BUS_FIELDS), set(KEROSENE_EXPORT_FIELDS),
                  set(DIESEL_WATER_FIELDS), set(DIESEL_WATER_EXPORT_FIELDS), set(DIESEL_WATER_BLEND_FIELDS),
                  *(set((name + "_gallons", name + "_cost")) for name in (
                      "export_dyed_diesel", "export_gasoline_blendstock", "export_dyed_kerosene")),
                  *(set((name + "_gallons", name + "_cost")) for name in AVIATION_KEROSENE_RATES),
                  {"kerosene_044_gallons", "kerosene_044_cost"},
                  {"kerosene_219_gallons", "kerosene_219_cost"},
                  {"export_gas_gallons", "export_gas_cost"},
                  {"export_diesel_gallons", "export_diesel_cost"},
                  *(set((f"alternative_{fuel}_{suffix}" for suffix in ("quantity", "unit", "cost")))
                    for fuel in form4136_alternative.FUELS))
        allowed_row_fields = set(FIELDS) | set(OPTIONAL_FIELDS) | {
            "diesel_use_type", "gas_other_use_type", "aviation_use_type", "kerosene_use_type",
            *AVIATION_KEROSENE_TYPES, "diesel_water_use_type", "alternative_fuel_use_type",
        }
        if (not isinstance(row, dict) or not set(FIELDS).issubset(row)
                or not set(row).issubset(allowed_row_fields)
                or any((present_optional & group) and not group.issubset(present_optional) for group in groups)):
            raise refuse('Form 4136', 'n/a', "Complete all Form 4136 business and fuel fields.", 'Complete all Form 4136 business and fuel fields.')
        if type(row["code"]) is not str or not re.fullmatch(r"[0-9]{6}", row["code"]):
            raise refuse('Form 4136', 'n/a', "Enter the six-digit principal business activity code.", 'Enter the six-digit principal business activity code.')
        for key in ("make", "model", "equipment"):
            value = row[key]
            if (type(value) is not str or not value.strip() or not value.isprintable()
                    or "|" in value or len(value) > 36):
                raise refuse('Form 4136', 'n/a', "Enter equipment make, model and type for Form 4136.", 'Enter equipment make, model and type for Form 4136.')
        signature = tuple(str(row[k]).strip().casefold() for k in FIELDS[:4])
        if signature in seen:
            raise refuse('Form 4136', 'n/a', "Review duplicate Form 4136 activities.", 'Review duplicate Form 4136 activities.')
        seen.add(signature)
        activity = dict(row)
        alternative_reviewed = data.get("alternative_fuel_use_reviewed") is True
        activity["alternative_fuel_claims"] = form4136_alternative.compute(
            row, row.get("alternative_fuel_use_type"), alternative_reviewed)
        if "diesel_use_type" in activity and activity["diesel_use_type"] not in (
                "2", "6", "7", "8", "11", "13", "14", "15"):
            raise refuse('Form 4136', '3a', "Undyed diesel line 3a supports reviewed type of use 2, 6, 7, 8, 11, 13, 14, or 15.", 'Enter one of the listed type-of-use codes for undyed diesel line 3a.')
        diesel_use_type = activity.get("diesel_use_type", "2")
        if "diesel_use_type" in activity and diesel_use_type in ("6", "7") \
                and data.get("diesel_type67_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review that type 6 qualified local-bus or type 7 school-bus diesel qualifies.", 'Review that type 6 qualified local-bus or type 7 school-bus diesel qualifies.')
        if "diesel_use_type" in activity and diesel_use_type == "8" \
                and data.get("diesel_type8_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review that type 8 diesel was used other than as fuel in a train or diesel highway vehicle, "
                "and not for off-highway business use.", 'Review that type 8 diesel was used other than as fuel in a train or diesel highway vehicle, and not for off-highway business use.')
        if "diesel_use_type" in activity and diesel_use_type in ("11", "13", "14", "15") \
                and data.get("diesel_other_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review qualified blood-collector, nonprofit educational, government, or aircraft-museum "
                "use and claimant eligibility, including any required no-waiver condition.", 'Review qualified blood-collector, nonprofit educational, government, or aircraft-museum use and claimant eligibility, including any required no-waiver condition.')
        activity["diesel_use_type"] = diesel_use_type
        has_farm_fields = set(FARM_FIELDS).issubset(row)
        has_train_fields = set(TRAIN_FIELDS).issubset(row)
        has_bus_fields = set(BUS_FIELDS).issubset(row)
        has_fishing_fields = set(FISH_FIELDS).issubset(row)
        has_aviation_fields = set(AVIATION_FIELDS).issubset(row)
        if "aviation_use_type" in row and not has_aviation_fields:
            raise refuse('Form 4136', '2b', "Enter aviation gasoline line 2b gallons and cost with its use type.", 'Enter aviation gasoline line 2b gallons and cost with its use type.')
        aviation_gallons, aviation_cost = Decimal("0"), money(0)
        if has_aviation_fields:
            raw_aviation = str(row["aviation_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_aviation):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative aviation gasoline gallons with up to three decimals.", 'Enter nonnegative aviation gasoline gallons with up to three decimals.')
            aviation_gallons = Decimal(raw_aviation)
            aviation_cost = money(row["aviation_cost"])
            if aviation_cost < 0 or bool(aviation_gallons) != bool(aviation_cost):
                raise refuse('Form 4136', 'n/a', "Match actual aviation gasoline costs to qualified gallons.", 'Match actual aviation gasoline costs to qualified gallons.')
            aviation_type = row.get("aviation_use_type", "")
            if aviation_gallons:
                if aviation_type not in ("1", "2", "9", "10", "11", "13", "14", "15"):
                    raise refuse('Form 4136', '2b', "Aviation gasoline line 2b supports reviewed types 1, 2, 9, 10, 11, 13, 14, or 15.", 'Enter one of the listed type-of-use codes for aviation gasoline line 2b.')
                if data.get("aviation_use_reviewed") is not True:
                    raise refuse('Form 4136', 'n/a', "Review aviation gasoline use, ultimate-purchaser status and any type 13/14 no-waiver rules.", 'Review aviation gasoline use, ultimate-purchaser status and any type 13/14 no-waiver rules.')
                activity["aviation_use_type"] = aviation_type
            elif aviation_type not in ("", None):
                raise refuse('Form 4136', '2b', "Aviation gasoline line 2b type requires positive qualified gallons.", 'Enter positive qualified gallons, or clear the use type.')
            else:
                activity["aviation_use_type"] = None
        activity["aviation_gallons"] = aviation_gallons
        activity["aviation_cost"] = aviation_cost
        activity["aviation_credit"] = (aviation_gallons * AVIATION_GAS_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        has_aviation_export_fields = set(AVIATION_EXPORT_FIELDS).issubset(row)
        export_gallons, export_cost = Decimal("0"), money(0)
        if has_aviation_export_fields:
            raw_export = str(row["aviation_export_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_export):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative exported aviation gasoline gallons with up to three decimals.", 'Enter nonnegative exported aviation gasoline gallons with up to three decimals.')
            export_gallons = Decimal(raw_export)
            export_cost = money(row["aviation_export_cost"])
            if export_cost < 0 or bool(export_gallons) != bool(export_cost):
                raise refuse('Form 4136', 'n/a', "Match actual costs to exported aviation gasoline gallons.", 'Match actual costs to exported aviation gasoline gallons.')
            if export_gallons and data.get("aviation_export_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review exported aviation gasoline and retain proof of exportation.", 'Review exported aviation gasoline and retain proof of exportation.')
        activity["aviation_export_gallons"] = export_gallons
        activity["aviation_export_cost"] = export_cost
        activity["aviation_export_credit"] = (export_gallons * AVIATION_EXPORT_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        has_aviation_lust_fields = set(AVIATION_LUST_FIELDS).issubset(row)
        lust_gallons, lust_cost = Decimal("0"), money(0)
        if has_aviation_lust_fields:
            raw_lust = str(row["aviation_lust_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_lust):
                raise refuse('Form 4136', '2d', "Enter nonnegative aviation fuel gallons for line 2d.", 'Enter nonnegative aviation fuel gallons for line 2d.')
            lust_gallons = Decimal(raw_lust)
            lust_cost = money(row["aviation_lust_cost"])
            if lust_cost < 0 or bool(lust_gallons) != bool(lust_cost):
                raise refuse('Form 4136', '2d', "Match actual costs to aviation fuel gallons claimed for line 2d.", 'Match actual costs to aviation fuel gallons claimed for line 2d.')
            if lust_gallons and data.get("aviation_lust_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review that aviation fuel was used in foreign trade and LUST tax was paid.", 'Review that aviation fuel was used in foreign trade and LUST tax was paid.')
        activity["aviation_lust_gallons"] = lust_gallons
        activity["aviation_lust_cost"] = lust_cost
        activity["aviation_lust_credit"] = (lust_gallons * AVIATION_LUST_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        has_aviation_commercial_fields = set(AVIATION_COMMERCIAL_FIELDS).issubset(row)
        commercial_gallons, commercial_cost = Decimal("0"), money(0)
        if has_aviation_commercial_fields:
            raw_commercial = str(row["aviation_commercial_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_commercial):
                raise refuse('Form 4136', '2a', "Enter nonnegative commercial aviation gasoline gallons for line 2a.", 'Enter nonnegative commercial aviation gasoline gallons for line 2a.')
            commercial_gallons = Decimal(raw_commercial)
            commercial_cost = money(row["aviation_commercial_cost"])
            if commercial_cost < 0 or bool(commercial_gallons) != bool(commercial_cost):
                raise refuse('Form 4136', 'n/a', "Match actual costs to commercial aviation gasoline gallons.", 'Match actual costs to commercial aviation gasoline gallons.')
            if commercial_gallons and data.get("aviation_commercial_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review that aviation gasoline was used in commercial aviation, not foreign trade.", 'Review that aviation gasoline was used in commercial aviation, not foreign trade.')
        activity["aviation_commercial_gallons"] = commercial_gallons
        activity["aviation_commercial_cost"] = commercial_cost
        activity["aviation_commercial_credit"] = (commercial_gallons * AVIATION_COMMERCIAL_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        for fuel, rate in EXPORT_RATES.items():
            gallons_key, cost_key = fuel + "_gallons", fuel + "_cost"
            gallons, cost = Decimal("0"), money(0)
            if {gallons_key, cost_key}.issubset(row):
                raw_export = str(row[gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_export):
                    raise refuse('Form 4136', 'n/a', f"Enter nonnegative {fuel.replace('_', ' ')} gallons with up to three decimals.", f"Enter nonnegative {fuel.replace('_', ' ')} gallons with up to three decimals.")
                gallons = Decimal(raw_export)
                cost = money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise refuse('Form 4136', 'n/a', f"Match actual costs to {fuel.replace('_', ' ')} gallons.", 'Correct the entered cost or gallons so the cost matches the qualified gallons.')
                if gallons and data.get("exported_fuel_reviewed") is not True:
                    raise refuse('Form 4136', 'n/a', "Review export eligibility and retain proof of exportation for the fuel claim.", 'Review export eligibility and retain proof of exportation for the fuel claim.')
            activity[gallons_key] = gallons
            activity[cost_key] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        kerosene_gallons, kerosene_cost = Decimal("0"), money(0)
        kerosene_type = row.get("kerosene_use_type", "")
        if "kerosene_use_type" in row and not set(KEROSENE_FIELDS).issubset(row) \
                and kerosene_type not in ("", None):
            raise refuse('Form 4136', '4a', "Enter kerosene line 4a gallons and cost with its use type.", 'Enter kerosene line 4a gallons and cost with its use type.')
        if set(KEROSENE_FIELDS).issubset(row):
            raw_kerosene = str(row["kerosene_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_kerosene):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative nontaxable-use kerosene gallons with up to three decimals.", 'Enter nonnegative nontaxable-use kerosene gallons with up to three decimals.')
            kerosene_gallons = Decimal(raw_kerosene)
            kerosene_cost = money(row["kerosene_cost"])
            if kerosene_cost < 0 or bool(kerosene_gallons) != bool(kerosene_cost):
                raise refuse('Form 4136', 'n/a', "Match actual kerosene costs to qualified gallons.", 'Match actual kerosene costs to qualified gallons.')
            if kerosene_gallons and data.get("kerosene_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review eligible nontaxable kerosene use, claimant status and undyed-fuel status.", 'Review eligible nontaxable kerosene use, claimant status and undyed-fuel status.')
            if kerosene_gallons and kerosene_type not in ("2", "6", "7", "8", "11", "13", "14", "15"):
                raise refuse('Form 4136', '4a', "Kerosene line 4a requires type of use 2, 6, 7, 8, 11, 13, 14, or 15.", 'Check the entry meets: type of use 2, 6, 7, 8, 11, 13, 14, or 15.')
            if kerosene_gallons and kerosene_type in ("13", "14") and data.get("kerosene_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review that the type 13/14 kerosene claim was not waived.", 'Review that the type 13/14 kerosene claim was not waived.')
            if not kerosene_gallons and kerosene_type not in ("", None):
                raise refuse('Form 4136', '4a', "Kerosene line 4a use type requires positive qualified gallons.", 'Enter positive qualified gallons, or clear the use type.')
        activity["kerosene_gallons"] = kerosene_gallons
        activity["kerosene_cost"] = kerosene_cost
        activity["kerosene_credit"] = (kerosene_gallons * KEROSENE_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        activity["kerosene_use_type"] = kerosene_type or None
        for fuel, fields, rate, review_flag, message in (
                ("kerosene_farm", KEROSENE_FARM_FIELDS, KEROSENE_RATE, "farm_use_reviewed",
                 "Review that kerosene was used on a farm for farming purposes."),
                ("kerosene_bus", KEROSENE_BUS_FIELDS, Decimal("0.17"), "kerosene_bus_use_reviewed",
                 "Review eligible kerosene use in an intercity or local bus and ultimate-purchaser status."),
                ("kerosene_export", KEROSENE_EXPORT_FIELDS, Decimal("0.244"), "exported_fuel_reviewed",
                 "Review kerosene export eligibility and retain proof of exportation.")):
            gallons, cost = Decimal("0"), money(0)
            if set(fields).issubset(row):
                gallons_key, cost_key = fields
                raw_gallons = str(row[gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                    raise refuse('Form 4136', 'n/a', "Enter nonnegative kerosene gallons with up to three decimals.", 'Enter nonnegative kerosene gallons with up to three decimals.')
                gallons = Decimal(raw_gallons)
                cost = money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise refuse('Form 4136', 'n/a', "Match actual costs to qualified kerosene gallons.", 'Match actual costs to qualified kerosene gallons.')
                if gallons and data.get(review_flag) is not True:
                    raise refuse('Form 4136', 'n/a', message, message)
            activity[fields[0]] = gallons
            activity[fields[1]] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for fuel, rate in KEROSENE_REDUCED_RATES.items():
            gallons_key, cost_key = fuel + "_gallons", fuel + "_cost"
            gallons, cost = Decimal("0"), money(0)
            if {gallons_key, cost_key}.issubset(row):
                raw_gallons = str(row[gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                    raise refuse('Form 4136', 'n/a', "Enter nonnegative reduced-rate kerosene gallons with up to three decimals.", 'Enter nonnegative reduced-rate kerosene gallons with up to three decimals.')
                gallons = Decimal(raw_gallons)
                cost = money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise refuse('Form 4136', 'n/a', "Match actual costs to reduced-rate kerosene gallons.", 'Match actual costs to reduced-rate kerosene gallons.')
                if gallons and data.get("kerosene_offhighway_reviewed") is not True:
                    raise refuse('Form 4136', 'n/a', "Review type 2 off-highway business use and the kerosene tax rate paid.", 'Review type 2 off-highway business use and the kerosene tax rate paid.')
            activity[gallons_key] = gallons
            activity[cost_key] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for fuel, (rate, review_flag, use_types) in AVIATION_KEROSENE_RATES.items():
            gallons_key, cost_key = fuel + "_gallons", fuel + "_cost"
            gallons, cost = Decimal("0"), money(0)
            if {gallons_key, cost_key}.issubset(row):
                raw_gallons = str(row[gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                    raise refuse('Form 4136', 'n/a', "Enter nonnegative aviation kerosene gallons with up to three decimals.", 'Enter nonnegative aviation kerosene gallons with up to three decimals.')
                gallons = Decimal(raw_gallons)
                cost = money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise refuse('Form 4136', 'n/a', "Match actual costs to qualified aviation kerosene gallons.", 'Match actual costs to qualified aviation kerosene gallons.')
                if gallons and data.get(review_flag) is not True:
                    raise refuse('Form 4136', 'n/a', f"Review eligibility and claimant status for {fuel.replace('_', ' ')}.", f"Review eligibility and claimant status for {fuel.replace('_', ' ')}.")
            activity[gallons_key] = gallons
            activity[cost_key] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if use_types:
                type_key = fuel + "_use_type"
                use_type = row.get(type_key, "")
                if gallons and use_type not in use_types.split("|"):
                    raise refuse('Form 4136', 'n/a', "Noncommercial aviation kerosene requires type 1, 9, 10, 11, 13, 15, or 16.", 'Check the entry meets: type 1, 9, 10, 11, 13, 15, or 16.')
                if not gallons and use_type not in ("", None):
                    raise refuse('Form 4136', 'n/a', "Aviation kerosene use type requires positive qualified gallons.", 'Enter positive qualified gallons, or clear the use type.')
                activity[type_key] = use_type or None
        if activity["aviation_kerosene_lust_gallons"] and not any(
                activity[fuel + "_gallons"] and activity.get(fuel + "_use_type") == "9"
                for fuel in ("aviation_kerosene_noncommercial_243", "aviation_kerosene_noncommercial_218")):
            raise refuse('Form 4136', '5e', "Aviation kerosene line 5e LUST tax requires the corresponding type 9 line 5c or 5d claim.", 'Check that you have the corresponding type 9 line 5c or 5d claim.')
        diesel_water_type = row.get("diesel_water_use_type", "")
        if "diesel_water_use_type" in row and not set(DIESEL_WATER_FIELDS).issubset(row) \
                and diesel_water_type not in ("", None):
            raise refuse('Form 4136', '14a', "Enter diesel-water emulsion line 14a gallons and cost with its use type.", 'Enter diesel-water emulsion line 14a gallons and cost with its use type.')
        diesel_water_gallons, diesel_water_cost = Decimal("0"), money(0)
        if set(DIESEL_WATER_FIELDS).issubset(row):
            raw_gallons = str(row["diesel_water_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative diesel-water emulsion gallons with up to three decimals.", 'Enter nonnegative diesel-water emulsion gallons with up to three decimals.')
            diesel_water_gallons = Decimal(raw_gallons)
            diesel_water_cost = money(row["diesel_water_cost"])
            if diesel_water_cost < 0 or bool(diesel_water_gallons) != bool(diesel_water_cost):
                raise refuse('Form 4136', 'n/a', "Match actual costs to qualified diesel-water emulsion gallons.", 'Match actual costs to qualified diesel-water emulsion gallons.')
            if diesel_water_gallons and diesel_water_type not in ("1", "2", "5", "6", "7", "8", "11", "13", "14", "15"):
                raise refuse('Form 4136', '14a', "Diesel-water emulsion line 14a requires type 1, 2, 5, 6, 7, 8, 11, 13, 14, or 15.", 'Check the entry meets: type 1, 2, 5, 6, 7, 8, 11, 13, 14, or 15.')
            if diesel_water_gallons and data.get("diesel_water_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review qualified diesel-water emulsion use, ultimate-purchaser status and no-waiver rules.", 'Review qualified diesel-water emulsion use, ultimate-purchaser status and no-waiver rules.')
            if not diesel_water_gallons and diesel_water_type not in ("", None):
                raise refuse('Form 4136', 'n/a', "Diesel-water emulsion use type requires positive qualified gallons.", 'Enter positive qualified gallons, or clear the use type.')
        activity["diesel_water_gallons"] = diesel_water_gallons
        activity["diesel_water_cost"] = diesel_water_cost
        diesel_water_rate = Decimal("0.124") if diesel_water_type == "5" else Decimal("0.197")
        activity["diesel_water_credit"] = (diesel_water_gallons * diesel_water_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        activity["diesel_water_use_type"] = diesel_water_type or None
        diesel_water_export_gallons, diesel_water_export_cost = Decimal("0"), money(0)
        if set(DIESEL_WATER_EXPORT_FIELDS).issubset(row):
            raw_gallons = str(row["diesel_water_export_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative exported diesel-water emulsion gallons with up to three decimals.", 'Enter nonnegative exported diesel-water emulsion gallons with up to three decimals.')
            diesel_water_export_gallons = Decimal(raw_gallons)
            diesel_water_export_cost = money(row["diesel_water_export_cost"])
            if diesel_water_export_cost < 0 or bool(diesel_water_export_gallons) != bool(diesel_water_export_cost):
                raise refuse('Form 4136', 'n/a', "Match actual costs to exported diesel-water emulsion gallons.", 'Match actual costs to exported diesel-water emulsion gallons.')
            if diesel_water_export_gallons and data.get("diesel_water_export_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review diesel-water emulsion type 3 export and retain proof of exportation.", 'Review diesel-water emulsion type 3 export and retain proof of exportation.')
        activity["diesel_water_export_gallons"] = diesel_water_export_gallons
        activity["diesel_water_export_cost"] = diesel_water_export_cost
        activity["diesel_water_export_credit"] = (diesel_water_export_gallons * Decimal("0.198")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        diesel_water_blender_gallons, diesel_water_blender_cost = Decimal("0"), money(0)
        if set(DIESEL_WATER_BLEND_FIELDS).issubset(row):
            raw_gallons = str(row["diesel_water_blender_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative gallons of undyed diesel fuel used to produce the emulsion.", 'Enter nonnegative gallons of undyed diesel fuel used to produce the emulsion.')
            diesel_water_blender_gallons = Decimal(raw_gallons)
            diesel_water_blender_cost = money(row["diesel_water_blender_cost"])
            if diesel_water_blender_cost < 0 or bool(diesel_water_blender_gallons) != bool(diesel_water_blender_cost):
                raise refuse('Form 4136', 'n/a', "Match actual taxed-diesel cost to blender-claim gallons.", 'Match actual taxed-diesel cost to blender-claim gallons.')
            registration = data.get("diesel_water_blender_registration")
            if diesel_water_blender_gallons and (
                    type(registration) is not str or not registration.strip()
                    or len(registration.strip()) > 32 or any(ord(char) < 32 for char in registration)):
                raise refuse('Form 4136', '15', "Enter the IRS Form 637 M registration number for a line 15 blender claim.", 'Enter the IRS Form 637 M registration number for a line 15 blender claim.')
            if diesel_water_blender_gallons and not re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9 -]{0,31}", registration.strip()):
                raise refuse('Form 4136', 'n/a', "Enter the IRS Form 637 M registration number using letters, digits, spaces or hyphens.", 'Enter the IRS Form 637 M registration number using letters, digits, spaces or hyphens.')
            if diesel_water_blender_gallons and data.get("diesel_water_blending_reviewed") is not True:
                raise refuse('Form 4136', '15', "Review blender eligibility, registration and all four Form 4136 line 15 certifications.", 'Review blender eligibility, registration and all four Form 4136 line 15 certifications.')
        activity["diesel_water_blender_gallons"] = diesel_water_blender_gallons
        activity["diesel_water_blender_cost"] = diesel_water_blender_cost
        activity["diesel_water_blender_credit"] = (diesel_water_blender_gallons * Decimal("0.046")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        activity["diesel_water_blender_registration"] = data.get("diesel_water_blender_registration", "")
        dyed_claimed = False
        for fuel in ("export_dyed_diesel", "export_gasoline_blendstock", "export_dyed_kerosene"):
            gallons, cost = Decimal("0"), money(0)
            gallon_key, cost_key = fuel + "_gallons", fuel + "_cost"
            if {gallon_key, cost_key}.issubset(row):
                raw_gallons = str(row[gallon_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
                    raise refuse('Form 4136', 'n/a', "Enter nonnegative exported dyed-fuel gallons with up to three decimals.", 'Enter nonnegative exported dyed-fuel gallons with up to three decimals.')
                gallons, cost = Decimal(raw_gallons), money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise refuse('Form 4136', 'n/a', "Match actual cost to exported dyed-fuel gallons.", 'Match actual cost to exported dyed-fuel gallons.')
                dyed_claimed = dyed_claimed or bool(gallons)
            activity[gallon_key] = gallons
            activity[cost_key] = cost
            activity[fuel + "_credit"] = (gallons * Decimal("0.001")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        line16a_gallons = activity["export_dyed_diesel_gallons"] + activity["export_gasoline_blendstock_gallons"]
        activity["exported_dyed_fuel_credit"] = (line16a_gallons * Decimal("0.001")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        if dyed_claimed and data.get("dyed_fuel_export_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review exporter eligibility, dyed-fuel status, $.001 tax paid and proof of exportation.", 'Review exporter eligibility, dyed-fuel status, $.001 tax paid and proof of exportation.')
        if "gas_other_use_type" in row and not has_fishing_fields:
            raise refuse('Form 4136', '1c', "Enter gasoline line 1c gallons and cost with its use type.", 'Enter gasoline line 1c gallons and cost with its use type.')
        if has_farm_fields and data.get("farm_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review that farm-use fuel was used on a farm for farming purposes.", 'Review that farm-use fuel was used on a farm for farming purposes.')
        if has_train_fields and data.get("train_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review that the undyed diesel was used in trains.", 'Review that the undyed diesel was used in trains.')
        if has_bus_fields and data.get("bus_use_reviewed") is not True:
            raise refuse('Form 4136', 'n/a', "Review that the diesel qualifies for the intercity or local bus credit.", 'Review that the diesel qualifies for the intercity or local bus credit.')
        if has_fishing_fields:
            gas_other_use_type = row.get("gas_other_use_type", "4")
            if gas_other_use_type not in ("4", "5", "7", "11", "13", "14", "15"):
                raise refuse('Form 4136', '1c', "Gasoline line 1c supports reviewed type of use 4, 5, 7, 11, 13, 14, or 15.", 'Enter one of the listed type-of-use codes for gasoline line 1c.')
            if gas_other_use_type == "4" and data.get("fishing_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review that gasoline was used in a boat engaged in commercial fishing.", 'Review that gasoline was used in a boat engaged in commercial fishing.')
            if gas_other_use_type in ("5", "7") and data.get("gas_bus_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review that gasoline qualifies for the intercity/local or school-bus use.", 'Review that gasoline qualifies for the intercity/local or school-bus use.')
            if gas_other_use_type in ("11", "13", "14", "15") \
                    and data.get("gas_other_use_reviewed") is not True:
                raise refuse('Form 4136', 'n/a', "Review qualified blood-collector, nonprofit educational, government, or aircraft-museum "
                    "use and claimant eligibility, including any required no-waiver condition.", 'Review qualified blood-collector, nonprofit educational, government, or aircraft-museum use and claimant eligibility, including any required no-waiver condition.')
            activity["gas_other_use_type"] = gas_other_use_type
        activity["farm_use_reviewed"] = data.get("farm_use_reviewed") is True
        for fuel, rate in RATES.items():
            raw = str(row[fuel + "_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative qualified gallons with up to three decimal places.", 'Enter nonnegative qualified gallons with up to three decimal places.')
            gallons = Decimal(raw)
            cost = money(row[fuel + "_cost"])
            if cost < 0 or bool(gallons) != bool(cost):
                raise refuse('Form 4136', 'n/a', "Match actual fuel costs to qualified gallons.", 'Match actual fuel costs to qualified gallons.')
            activity[fuel + "_gallons"] = gallons
            activity[fuel + "_cost"] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            farm_gallons_key, farm_cost_key = f"farm_{fuel}_gallons", f"farm_{fuel}_cost"
            farm_gallons = Decimal("0")
            farm_cost = money(0)
            if has_farm_fields:
                raw_farm = str(row[farm_gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_farm):
                    raise refuse('Form 4136', 'n/a', "Enter nonnegative farm-use gallons with up to three decimal places.", 'Enter nonnegative farm-use gallons with up to three decimal places.')
                farm_gallons = Decimal(raw_farm)
                farm_cost = money(row[farm_cost_key])
                if farm_cost < 0 or bool(farm_gallons) != bool(farm_cost):
                    raise refuse('Form 4136', 'n/a', "Match actual fuel costs to qualified farm-use gallons.", 'Match actual fuel costs to qualified farm-use gallons.')
            activity[farm_gallons_key] = farm_gallons
            activity[farm_cost_key] = farm_cost
            activity[f"farm_{fuel}_credit"] = (farm_gallons * rate).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        train_gallons, train_cost = Decimal("0"), money(0)
        if has_train_fields:
            raw_train = str(row["train_diesel_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_train):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative train diesel gallons with up to three decimal places.", 'Enter nonnegative train diesel gallons with up to three decimal places.')
            train_gallons = Decimal(raw_train)
            train_cost = money(row["train_diesel_cost"])
            if train_cost < 0 or bool(train_gallons) != bool(train_cost):
                raise refuse('Form 4136', 'n/a', "Match actual fuel costs to qualified train diesel gallons.", 'Match actual fuel costs to qualified train diesel gallons.')
        activity["train_diesel_gallons"] = train_gallons
        activity["train_diesel_cost"] = train_cost
        activity["train_diesel_credit"] = (train_gallons * RATES["diesel"]).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        bus_gallons, bus_cost = Decimal("0"), money(0)
        if has_bus_fields:
            raw_bus = str(row["bus_diesel_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_bus):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative eligible bus diesel gallons with up to three decimal places.", 'Enter nonnegative eligible bus diesel gallons with up to three decimal places.')
            bus_gallons = Decimal(raw_bus)
            bus_cost = money(row["bus_diesel_cost"])
            if bus_cost < 0 or bool(bus_gallons) != bool(bus_cost):
                raise refuse('Form 4136', 'n/a', "Match actual fuel costs to eligible bus diesel gallons.", 'Match actual fuel costs to eligible bus diesel gallons.')
        activity["bus_diesel_gallons"] = bus_gallons
        activity["bus_diesel_cost"] = bus_cost
        activity["bus_diesel_credit"] = (bus_gallons * Decimal("0.17")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        fishing_gallons, fishing_cost = Decimal("0"), money(0)
        if has_fishing_fields:
            raw_fishing = str(row["fishing_gas_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_fishing):
                raise refuse('Form 4136', 'n/a', "Enter nonnegative commercial-fishing gasoline gallons with up to three decimals.", 'Enter nonnegative commercial-fishing gasoline gallons with up to three decimals.')
            fishing_gallons = Decimal(raw_fishing)
            fishing_cost = money(row["fishing_gas_cost"])
            if fishing_cost < 0 or bool(fishing_gallons) != bool(fishing_cost):
                raise refuse('Form 4136', 'n/a', "Match actual gasoline costs to commercial-fishing gallons.", 'Match actual gasoline costs to commercial-fishing gallons.')
        activity["fishing_gas_gallons"] = fishing_gallons
        activity["fishing_gas_cost"] = fishing_cost
        activity["fishing_gas_credit"] = (fishing_gallons * RATES["gas"]).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        activity["total"] = sum((activity[f"{prefix}{fuel}_credit"] for prefix in ("", "farm_")
                                 for fuel in RATES), money(0))
        activity["total"] += (activity["train_diesel_credit"] + activity["bus_diesel_credit"]
                              + activity["fishing_gas_credit"] + activity["aviation_credit"]
                              + activity["aviation_export_credit"] + activity["aviation_lust_credit"]
                              + activity["aviation_commercial_credit"]
                              + activity["export_gas_credit"] + activity["export_diesel_credit"]
                              + activity["kerosene_credit"]
                              + activity["kerosene_farm_credit"] + activity["kerosene_bus_credit"]
                              + activity["kerosene_export_credit"]
                              + activity["kerosene_044_credit"] + activity["kerosene_219_credit"]
                              + sum((activity[name + "_credit"] for name in AVIATION_KEROSENE_RATES), money(0))
                              + activity["diesel_water_credit"] + activity["diesel_water_export_credit"]
                              + activity["diesel_water_blender_credit"]
                              + activity["exported_dyed_fuel_credit"]
                              + activity["export_dyed_kerosene_credit"]
                              + sum((claim["credit"] for claim in activity["alternative_fuel_claims"].values()), money(0)))
        activity["vendor_claims"] = vendor_result["activities"][len(activities)]
        activity["total"] += sum((claim["credit"] for claim in activity["vendor_claims"].values()), money(0))
        if not activity["total"]:
            raise refuse('Form 4136', 'n/a', "Each Form 4136 activity needs a positive fuel credit.", 'Enter a positive fuel credit.')
        activities.append(activity)
    main = max(activities, key=lambda a: a["total"]).copy()
    for key in (*FIELDS[4:], *FARM_FIELDS, "gas_credit", "diesel_credit",
                "farm_gas_credit", "farm_diesel_credit", "total"):
        main[key] = sum((a.get(key, money(0)) for a in activities), money(0))
    main["train_diesel_gallons"] = sum((a["train_diesel_gallons"] for a in activities), Decimal("0"))
    main["card_issuer_claims"] = card_issuer_claims
    main["card_issuer_registration"] = card_registration
    main["card_issuer_aviation_kerosene_tax_rate"] = card_rate
    main["card_issuer_total"] = sum((claim["credit"] for claim in card_issuer_claims.values()), money(0))
    main["total"] += main["card_issuer_total"]
    main["train_diesel_cost"] = sum((a["train_diesel_cost"] for a in activities), money(0))
    main["train_diesel_credit"] = sum((a["train_diesel_credit"] for a in activities), money(0))
    main["bus_diesel_gallons"] = sum((a["bus_diesel_gallons"] for a in activities), Decimal("0"))
    main["bus_diesel_cost"] = sum((a["bus_diesel_cost"] for a in activities), money(0))
    main["bus_diesel_credit"] = sum((a["bus_diesel_credit"] for a in activities), money(0))
    main["fishing_gas_gallons"] = sum((a["fishing_gas_gallons"] for a in activities), Decimal("0"))
    main["fishing_gas_cost"] = sum((a["fishing_gas_cost"] for a in activities), money(0))
    main["fishing_gas_credit"] = sum((a["fishing_gas_credit"] for a in activities), money(0))
    main["aviation_gallons"] = sum((a["aviation_gallons"] for a in activities), Decimal("0"))
    main["aviation_cost"] = sum((a["aviation_cost"] for a in activities), money(0))
    main["aviation_credit"] = sum((a["aviation_credit"] for a in activities), money(0))
    main["aviation_export_gallons"] = sum((a["aviation_export_gallons"] for a in activities), Decimal("0"))
    main["aviation_export_cost"] = sum((a["aviation_export_cost"] for a in activities), money(0))
    main["aviation_export_credit"] = sum((a["aviation_export_credit"] for a in activities), money(0))
    main["aviation_lust_gallons"] = sum((a["aviation_lust_gallons"] for a in activities), Decimal("0"))
    main["aviation_lust_cost"] = sum((a["aviation_lust_cost"] for a in activities), money(0))
    main["aviation_lust_credit"] = sum((a["aviation_lust_credit"] for a in activities), money(0))
    main["aviation_commercial_gallons"] = sum(
        (a["aviation_commercial_gallons"] for a in activities), Decimal("0"))
    main["aviation_commercial_cost"] = sum(
        (a["aviation_commercial_cost"] for a in activities), money(0))
    main["aviation_commercial_credit"] = sum(
        (a["aviation_commercial_credit"] for a in activities), money(0))
    for fuel in EXPORT_RATES:
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
        key = f"kerosene_{suffix}"
        main[key] = sum((a[key] for a in activities), zero)
    for fuel in ("kerosene_farm", "kerosene_bus", "kerosene_export"):
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    for fuel in KEROSENE_REDUCED_RATES:
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    for fuel in AVIATION_KEROSENE_RATES:
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    for fuel in ("aviation_kerosene_noncommercial_243", "aviation_kerosene_noncommercial_218"):
        uses = {a.get(fuel + "_use_type") for a in activities if a[fuel + "_gallons"]}
        main[fuel + "_use_type"] = next(iter(uses)) if len(uses) == 1 else None
    for fuel in ("diesel_water", "diesel_water_export", "diesel_water_blender"):
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    for fuel in ("export_dyed_diesel", "export_gasoline_blendstock", "export_dyed_kerosene"):
        for suffix, zero in (("gallons", Decimal("0")), ("cost", money(0)), ("credit", money(0))):
            key = f"{fuel}_{suffix}"
            main[key] = sum((a[key] for a in activities), zero)
    main["exported_dyed_fuel_credit"] = sum((a["exported_dyed_fuel_credit"] for a in activities), money(0))
    main["exported_dyed_kerosene_credit"] = sum(
        (a["export_dyed_kerosene_credit"] for a in activities), money(0))
    diesel_water_types = {a.get("diesel_water_use_type") for a in activities if a["diesel_water_gallons"]}
    main["diesel_water_use_type"] = next(iter(diesel_water_types)) if len(diesel_water_types) == 1 else None
    main["diesel_water_blender_registration"] = data.get("diesel_water_blender_registration", "")
    gas_other_use_types = {a["gas_other_use_type"] for a in activities if a["fishing_gas_gallons"]}
    main["gas_other_use_type"] = next(iter(gas_other_use_types)) if len(gas_other_use_types) == 1 else None
    diesel_use_types = {a["diesel_use_type"] for a in activities if a["diesel_gallons"]}
    main["diesel_use_type"] = next(iter(diesel_use_types)) if len(diesel_use_types) == 1 else None
    aviation_use_types = {a.get("aviation_use_type") for a in activities if a["aviation_gallons"]}
    main["aviation_use_type"] = next(iter(aviation_use_types)) if len(aviation_use_types) == 1 else None
    kerosene_use_types = {a.get("kerosene_use_type") for a in activities if a["kerosene_gallons"]}
    main["kerosene_use_type"] = next(iter(kerosene_use_types)) if len(kerosene_use_types) == 1 else None
    main_vendor_claims = {}
    for activity in activities:
        for line, claim in activity["vendor_claims"].items():
            target = main_vendor_claims.setdefault(line, {"gallons": Decimal("0"), "cost": money(0),
                                                           "credit": money(0), "rate": claim["rate"],
                                                           "crn": claim["crn"], "use_types": set(),
                                                           "registrations": set()})
            for key in ("gallons", "cost", "credit"):
                target[key] += claim[key]
            target["use_types"].update(claim["use_types"])
            target["registrations"].update(claim["registrations"])
    for claim in main_vendor_claims.values():
        claim["use_type"] = next(iter(claim["use_types"])) if len(claim["use_types"]) == 1 else None
        claim["use_types"] = sorted(claim["use_types"])
        claim["registrations"] = sorted(claim["registrations"])
    main["vendor_claims"] = main_vendor_claims
    main["vendor_registrations"] = {
        section: sorted({row["registration"] for row in vendor_result["records"]
                         if row["line"].startswith(section)})
        for section in ("6", "7", "8")
    }
    main["vendor_statement"] = vendor_result["statement"]
    main["vendor_sales"] = vendor_result["records"]
    alternative_claims = {}
    for activity in activities:
        for line, claim in activity["alternative_fuel_claims"].items():
            target = alternative_claims.setdefault(line, dict(claim, quantity=Decimal("0"), gallons=Decimal("0"),
                                                               cost=money(0), credit=money(0), use_types=set()))
            for key in ("quantity", "gallons", "cost", "credit"):
                target[key] += claim[key]
            target["use_types"].add(claim["use_type"])
    for claim in alternative_claims.values():
        claim["use_type"] = next(iter(claim["use_types"])) if len(claim["use_types"]) == 1 else None
        claim["use_types"] = sorted(claim["use_types"])
    main["alternative_fuel_claims"] = alternative_claims
    main["alternative_fuel_statement"] = [
        f"Activity {index}; line {line}; type of use {claim['use_type']}; "
        f"qualified gallons or GGE/DGE {claim['gallons']}; rate ${claim['rate']}; "
        f"cost ${claim['cost']}; credit ${claim['credit']}"
        for index, activity in enumerate(activities, 1)
        for line, claim in activity["alternative_fuel_claims"].items()
        if alternative_claims[line]["use_type"] is None
    ]
    return main, activities


def _split(fields, page, start, amount):
    dollars, cents = f"{amount:.2f}".split(".")
    fields[f"f{page}_{start}[0]"] = dollars
    fields[f"f{page}_{start + 1}[0]"] = cents


def _gallons(value):
    return format(value.normalize(), "f") if value else "0"


def _overlay_vendor_claims(page, schedule, writer, activity, form_page):
    """Draw ultimate-vendor values because the IRS fuel-form widgets lack appearances."""
    from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject
    claims = activity["vendor_claims"]
    commands = []

    def registration(section, x, y):
        numbers = sorted({number for line, claim in claims.items()
                          if line.startswith(section) for number in claim["registrations"]})
        if numbers:
            commands.append(f"BT /T1_0 7 Tf {x} {y} Td ({', '.join(numbers)}) Tj ET")

    def row(line, y, *, show_cost=True, type_text=None):
        claim = claims.get(line)
        if not claim:
            return
        if type_text is not None:
            commands.append(f"BT /T1_0 7 Tf 253 {y} Td ({type_text}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 328 {y} Td ({_gallons(claim['gallons'])}) Tj ET")
        if show_cost:
            commands.append(f"BT /T1_0 8 Tf 411 {y} Td ({claim['cost']:.2f}) Tj ET")
            commands.append(f"BT /T1_0 8 Tf 490 {y} Td ({claim['credit']:.2f}) Tj ET")

    if schedule:
        if form_page == 2:
            registration("6", 465, 573.75)
            registration("7", 465, 423.75)
            registration("8", 465, 278.75)
            row("6a", 460.75)
            row("6b", 448.75)
            row("7a", 316.75, show_cost=False)
            row("7b", 304.75, show_cost=False)
            if "7a" in claims or "7b" in claims:
                cost = sum((claims[line]["cost"] for line in ("7a", "7b") if line in claims), money(0))
                credit = sum((claims[line]["credit"] for line in ("7a", "7b") if line in claims), money(0))
                commands.append(f"BT /T1_0 8 Tf 411 304.75 Td ({cost:.2f}) Tj ET")
                commands.append(f"BT /T1_0 8 Tf 490 304.75 Td ({credit:.2f}) Tj ET")
            row("7c", 292.75)
            for line, y in (("8a", 154.75), ("8b", 130.75), ("8c", 118.75),
                            ("8d", 106.75), ("8e", 94.75), ("8f", 82.75)):
                claim = claims.get(line)
                type_text = None
                if claim and line in ("8d", "8e"):
                    type_text = claim["use_type"] or "See stmt"
                row(line, y, type_text=type_text)
    elif form_page == 2:
        registration("6", 465, 399.75)
        registration("7", 465, 250.75)
        row("6a", 286.75)
        row("6b", 274.75)
        row("7a", 142.75, show_cost=False)
        row("7b", 130.75, show_cost=False)
        if "7a" in claims or "7b" in claims:
            cost = sum((claims[line]["cost"] for line in ("7a", "7b") if line in claims), money(0))
            credit = sum((claims[line]["credit"] for line in ("7a", "7b") if line in claims), money(0))
            commands.append(f"BT /T1_0 8 Tf 411 130.75 Td ({cost:.2f}) Tj ET")
            commands.append(f"BT /T1_0 8 Tf 490 130.75 Td ({credit:.2f}) Tj ET")
        row("7c", 118.75)
    else:
        registration("8", 465, 723.75)
        for line, y in (("8a", 598.75), ("8b", 574.75), ("8c", 562.75),
                        ("8d", 550.75), ("8e", 538.75), ("8f", 526.75)):
            claim = claims.get(line)
            type_text = None
            if claim and line in ("8d", "8e"):
                type_text = claim["use_type"] or "See stmt"
            row(line, y, type_text=type_text)

    if not commands:
        return
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands).encode("ascii"))
    current = page.get("/Contents")
    streams = list(current) if isinstance(current, ArrayObject) else [current]
    page[NameObject("/Contents")] = ArrayObject([*streams, writer._add_object(stream)])


def _overlay_alternative_claims(page, schedule, writer, activity):
    """Draw Form 4136 line 11 amounts and reduced type-5 rates over the IRS form."""
    claims = activity["alternative_fuel_claims"]
    if not claims:
        return
    from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject
    commands = []
    y0 = 533.97 if schedule else 305.971
    for index, line in enumerate(("11a", "11b", "11c", "11d", "11e", "11f", "11g", "11h")):
        claim = claims.get(line)
        if not claim:
            continue
        y = y0 - 12 * index
        if claim["use_type"] == "5":
            commands.append(f"q 1 1 1 rg 289 {y - 1} 33 12 re f Q")
            commands.append(f"BT /T1_0 8 Tf 294 {y + 1} Td (${claim['rate']:.3f}) Tj ET")
            commands.append(f"BT /T1_0 7 Tf 35 {y + 1} Td (Bus) Tj ET")
        elif claim["use_type"] is None:
            commands.append(f"q 1 1 1 rg 289 {y - 1} 33 12 re f Q")
            commands.append(f"BT /T1_0 7 Tf 290 {y + 1} Td (See stmt) Tj ET")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands).encode("ascii"))
    current = page.get("/Contents")
    streams = list(current) if isinstance(current, ArrayObject) else [current]
    page[NameObject("/Contents")] = ArrayObject([*streams, writer._add_object(stream)])


def _overlay_form4136_page4_claims(page, schedule, writer, activity):
    """Draw Form 4136 page 4 values over its nonrendering PDF widgets."""
    row_y = 668.756 if schedule else 326.756
    export_y = row_y - 12.5
    line17_y = 482.75 if schedule else 110.75
    x0 = 292
    y0 = row_y - 2.788
    from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject
    commands = []
    if not schedule and activity.get("card_issuer_total"):
        commands.append(f"BT /T1_0 8 Tf 465 547 Td ({activity['card_issuer_registration']}) Tj ET")
        for fuel, y in (("diesel", 464.75), ("kerosene", 440.75), ("aviation_kerosene", 416.75)):
            claim = activity["card_issuer_claims"][fuel]
            if not claim["gallons"]:
                continue
            commands.append(f"BT /T1_0 8 Tf 328 {y} Td ({_gallons(claim['gallons'])}) Tj ET")
            commands.append(f"BT /T1_0 8 Tf 411 {y} Td ({claim['cost']:.2f}) Tj ET")
            commands.append(f"BT /T1_0 8 Tf 490 {y} Td ({claim['credit']:.2f}) Tj ET")
        if activity["card_issuer_claims"]["aviation_kerosene"]["gallons"]:
            if activity["card_issuer_aviation_kerosene_tax_rate"] == "0.244":
                commands.append("q 1 1 1 rg 64 408 220 23 re f Q")
                commands.append("BT /T1_0 7 Tf 65 428 Td (Kerosene for use in aviation sold for the exclusive use of a) Tj ET")
                commands.append("BT /T1_0 7 Tf 65 416 Td (state or local government taxed at $.244) Tj ET")
                commands.append("q 1 1 1 rg 286 407 35 13 re f Q")
                commands.append("BT /T1_0 8 Tf 294 416.75 Td ($.243) Tj ET")
    if activity["diesel_water_gallons"]:
        commands.append(f"q 1 1 1 rg {x0} {y0} 32 12 re f Q")
        use_type = activity["diesel_water_use_type"]
        if use_type is not None:
            rate = ".124" if use_type == "5" else ".197"
            commands.append(f"BT /T1_0 8 Tf 293.984 {row_y} Td (${rate}) Tj ET")
            label = "Bus" if use_type == "5" else use_type
        else:
            label = "See Sch A"
        commands.append(f"BT /T1_0 8 Tf 254 {row_y} Td ({label}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 328 {row_y} Td ({_gallons(activity['diesel_water_gallons'])}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 411 {row_y} Td ({activity['diesel_water_cost']:.2f}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 490 {row_y} Td ({activity['diesel_water_credit']:.2f}) Tj ET")
    if activity["diesel_water_export_gallons"]:
        commands.append(f"BT /T1_0 8 Tf 328 {export_y} Td ({_gallons(activity['diesel_water_export_gallons'])}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 411 {export_y} Td ({activity['diesel_water_export_cost']:.2f}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 490 {export_y} Td ({activity['diesel_water_export_credit']:.2f}) Tj ET")
    commands.append(f"BT /T1_0 8 Tf 460 {line17_y} Td ({activity['total']:.2f}) Tj ET")
    line16a_gallons = (activity["export_dyed_diesel_gallons"]
                       + activity["export_gasoline_blendstock_gallons"])
    if line16a_gallons:
        line16a_y = 514.75 if schedule else 172.75
        line16a_cost = activity["export_dyed_diesel_cost"] + activity["export_gasoline_blendstock_cost"]
        line16a_credit = activity["exported_dyed_fuel_credit"]
        commands.append(f"BT /T1_0 8 Tf 328 {line16a_y} Td ({_gallons(line16a_gallons)}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 411 {line16a_y} Td ({line16a_cost:.2f}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 490 {line16a_y} Td ({line16a_credit:.2f}) Tj ET")
    if activity["export_dyed_kerosene_gallons"]:
        line16b_y = 502.75 if schedule else 160.75
        commands.append(f"BT /T1_0 8 Tf 328 {line16b_y} Td ({_gallons(activity['export_dyed_kerosene_gallons'])}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 411 {line16b_y} Td ({activity['export_dyed_kerosene_cost']:.2f}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 490 {line16b_y} Td ({activity['export_dyed_kerosene_credit']:.2f}) Tj ET")
    if activity["diesel_water_blender_gallons"]:
        registration_y = 645.75 if schedule else 303.75
        blender_y = 592.75 if schedule else 250.75
        commands.append(f"BT /T1_0 8 Tf 465 {registration_y} Td ({activity['diesel_water_blender_registration']}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 328 {blender_y} Td ({_gallons(activity['diesel_water_blender_gallons'])}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 411 {blender_y} Td ({activity['diesel_water_blender_cost']:.2f}) Tj ET")
        commands.append(f"BT /T1_0 8 Tf 490 {blender_y} Td ({activity['diesel_water_blender_credit']:.2f}) Tj ET")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands).encode("ascii"))
    current = page.get("/Contents")
    streams = list(current) if isinstance(current, ArrayObject) else [current]
    page[NameObject("/Contents")] = ArrayObject([*streams, writer._add_object(stream)])


def append_pdf(writer, root, identity, result):
    main, activities = result
    templates = {}
    for i, activity in enumerate([main] + (activities if len(activities) > 1 else [])):
        form = "f4136sa" if i else "f4136"
        if form not in templates:
            source = (root / f"{form}--2025.pdf").read_bytes()
            if sha256(source).hexdigest() != require_verified(form, 2025).sha256:
                raise refuse('Form 4136', 'n/a', "Unexpected Form 4136 or Schedule A template.", 'Use the pinned 2025 Form 4136 and Schedule A templates from the form library.')
            templates[form] = source
        doc = PdfWriter(clone_from=PdfReader(BytesIO(templates[form])))
        values = [identity["name"], identity["ein"]]
        if not i:
            values.append(len(activities))
        values.extend([identity["name"], identity["ein"], *(activity[k] for k in FIELDS[:4])])
        fields = {f"f1_{j}[0]": str(v) for j, v in enumerate(values, 1)}
        if not i:
            fields["c1_1[0]"] = "/1"
        schedule_names = PdfReader(BytesIO(templates[form])).get_fields() if i else {}

        def put(name, value):
            if i:
                name = next((key for key in schedule_names if key.endswith("." + name)), name)
            fields[name] = str(value)

        def put_money(cost_start, credit_start, cost, credit):
            cost_fields, credit_fields = {}, {}
            _split(cost_fields, 1, cost_start, cost)
            _split(credit_fields, 1, credit_start, credit)
            for key, value in {**cost_fields, **credit_fields}.items():
                put(key, value)

        def put_page_money(page, cost_start, credit_start, cost, credit):
            cost_fields, credit_fields = {}, {}
            _split(cost_fields, page, cost_start, cost)
            _split(credit_fields, page, credit_start, credit)
            for key, value in {**cost_fields, **credit_fields}.items():
                put(key, value)

        vendor_claims = activity["vendor_claims"]
        if vendor_claims:
            section_registrations = {
                section: sorted({registration for line, claim in vendor_claims.items()
                                 if line.startswith(section) for registration in claim["registrations"]})
                for section in ("6", "7", "8")
            }
            for section, main_field, schedule_field in (("6", "f2_84[0]", "f2_41[0]"),
                                                        ("7", "f2_99[0]", "f2_56[0]"),
                                                        ("8", "f3_1[0]", "f2_73[0]")):
                registrations = section_registrations[section]
                if registrations:
                    put(main_field if not i else schedule_field, ", ".join(registrations))

            for line, main_fields, schedule_fields in (
                    ("6a", (86, 87, 89), (43, 44, 46)), ("6b", (93, 94, 96), (50, 51, 53)),
                    ("7a", (101, None, None), (58, None, None)),
                    ("7b", (103, None, None), (60, None, None)),
                    ("7c", (110, 111, 113), (67, 68, 70))):
                claim = vendor_claims.get(line)
                if not claim:
                    continue
                fields_for_line = main_fields if not i else schedule_fields
                page = 2 if line.startswith("6") or line.startswith("7") else 3
                put(f"f2_{fields_for_line[0]}[0]", _gallons(claim["gallons"]))
                if fields_for_line[1] is not None:
                    put_page_money(page, fields_for_line[1], fields_for_line[2], claim["cost"], claim["credit"])

            seven_a, seven_b = vendor_claims.get("7a"), vendor_claims.get("7b")
            if seven_a or seven_b:
                cost = sum((claim["cost"] for claim in (seven_a, seven_b) if claim), money(0))
                credit = sum((claim["credit"] for claim in (seven_a, seven_b) if claim), money(0))
                cost_start, credit_start = ((85, 87) if i else (104, 106))
                put_page_money(2, cost_start, credit_start, cost, credit)

            for line, fields_main, fields_schedule, type_field_main, type_field_schedule in (
                    ("8a", (4, 5, 7), (76, 77, 79), 2, 74),
                    ("8b", (12, 13, 15), (84, 85, 87), 10, 82),
                    ("8c", (20, 21, 23), (92, 93, 95), 18, 90),
                    ("8d", (28, 29, 31), (100, 101, 103), 26, 98),
                    ("8e", (36, 37, 39), (108, 109, 111), 34, 106),
                    ("8f", (44, 45, 47), (116, 117, 119), 42, 114)):
                claim = vendor_claims.get(line)
                if not claim:
                    continue
                col = fields_main if not i else fields_schedule
                page = 3 if not i else 2
                put(f"f{page}_{col[0]}[0]", _gallons(claim["gallons"]))
                put_page_money(page, col[1], col[2], claim["cost"], claim["credit"])
                if line in ("8d", "8e"):
                    displayed_type = claim["use_type"] or ("See stmt" if line in ("8d", "8e") else "9")
                    put(f"f{page}_{type_field_main if not i else type_field_schedule}[0]", displayed_type)

        for row_index, line in enumerate(("11a", "11b", "11c", "11d", "11e", "11f", "11g", "11h")):
            claim = activity["alternative_fuel_claims"].get(line)
            if not claim:
                continue
            start = (29 if i else 79) + 8 * row_index
            put(f"f3_{start}[0]", claim["use_type"] or ("See stmt" if not i else ""))
            put(f"f3_{start + 2}[0]", _gallons(claim["gallons"]))
            put_page_money(3, start + 3, start + 5, claim["cost"], claim["credit"])

        # Gasoline lines 1a-1c share the actual-cost and credit boxes.
        gas_type, gas_gallons = ("f1_9[0]", 11) if i else ("f1_10[0]", 12)
        farm_gas_type, farm_gas_gallons = ("f1_12[0]", 14) if i else ("f1_13[0]", 15)
        fishing_type, fishing_gallons = ("f1_16[0]", 18) if i else ("f1_17[0]", 19)
        if activity["gas_gallons"]:
            put(gas_type, "2")
            put(f"f1_{gas_gallons}[0]", _gallons(activity["gas_gallons"]))
        if activity["farm_gas_gallons"]:
            put(farm_gas_type, "1")
            put(f"f1_{farm_gas_gallons}[0]", _gallons(activity["farm_gas_gallons"]))
        if activity["fishing_gas_gallons"]:
            if activity["gas_other_use_type"] is not None:
                put(fishing_type, activity["gas_other_use_type"])
            put(f"f1_{fishing_gallons}[0]", _gallons(activity["fishing_gas_gallons"]))
        gas_cost = activity["gas_cost"] + activity["farm_gas_cost"] + activity["fishing_gas_cost"]
        gas_credit = activity["gas_credit"] + activity["farm_gas_credit"] + activity["fishing_gas_credit"]
        if gas_cost:
            put_money(19 if i else 20, 21 if i else 22, gas_cost, gas_credit)

        if activity["aviation_gallons"]:
            put("f1_39[0]" if i else "f1_40[0]", activity["aviation_use_type"])
            put(f"f1_{41 if i else 42}[0]", _gallons(activity["aviation_gallons"]))
            put_money(42 if i else 43, 44 if i else 45,
                      activity["aviation_cost"], activity["aviation_credit"])
        if activity["aviation_export_gallons"]:
            put(f"f1_{49 if i else 50}[0]", _gallons(activity["aviation_export_gallons"]))
            put_money(50 if i else 51, 52 if i else 53,
                      activity["aviation_export_cost"], activity["aviation_export_credit"])
        if activity["aviation_lust_gallons"]:
            put(f"f1_{57 if i else 58}[0]", _gallons(activity["aviation_lust_gallons"]))
            put_money(58 if i else 59, 60 if i else 61,
                      activity["aviation_lust_cost"], activity["aviation_lust_credit"])
        if activity["aviation_commercial_gallons"]:
            put(f"f1_{33 if i else 34}[0]", _gallons(activity["aviation_commercial_gallons"]))
            put_money(34 if i else 35, 36 if i else 37,
                      activity["aviation_commercial_cost"], activity["aviation_commercial_credit"])
        for fuel, type_field, gallons_field, cost_start, credit_start in (
                ("export_gas", 23 if i else 24, 25 if i else 26, 26 if i else 27, 28 if i else 29),
                ("export_diesel", 90 if i else 91, 92 if i else 93, 93 if i else 94, 95 if i else 96)):
            if activity[fuel + "_gallons"]:
                put(f"f1_{type_field}[0]", "3")
                put(f"f1_{gallons_field}[0]", _gallons(activity[fuel + "_gallons"]))
                put_money(cost_start, credit_start, activity[fuel + "_cost"], activity[fuel + "_credit"])

        if activity["kerosene_gallons"]:
            # Main line 4a shares cost/credit boxes with line 4b; Schedule A is on page 1.
            put("f2_1[0]" if not i else "f1_98[0]", activity["kerosene_use_type"])
            put("f2_3[0]" if not i else "f1_100[0]", _gallons(activity["kerosene_gallons"]))
        if activity["kerosene_farm_gallons"]:
            put("f2_6[0]" if not i else "f1_103[0]", _gallons(activity["kerosene_farm_gallons"]))
        if activity["kerosene_gallons"] or activity["kerosene_farm_gallons"]:
            # Form line 4a/4b and Schedule A line 4a/4b share cost and credit boxes.
            cost = activity["kerosene_cost"] + activity["kerosene_farm_cost"]
            credit = activity["kerosene_credit"] + activity["kerosene_farm_credit"]
            if i:
                put_money(104, 106, cost, credit)
            else:
                put_page_money(2, 7, 9, cost, credit)

        for fuel, main_gallons, sched_gallons, main_cost, sched_cost, main_credit, sched_credit in (
                ("kerosene_bus", 14, 111, 15, 112, 17, 114),
                ("kerosene_export", 22, 119, 23, 120, 25, 122)):
            if activity[fuel + "_gallons"]:
                put(f"f2_{main_gallons}[0]" if not i else f"f1_{sched_gallons}[0]",
                    _gallons(activity[fuel + "_gallons"]))
                if i:
                    put_money(sched_cost, sched_credit, activity[fuel + "_cost"], activity[fuel + "_credit"])
                else:
                    put_page_money(2, main_cost, main_credit,
                                   activity[fuel + "_cost"], activity[fuel + "_credit"])

        for fuel in KEROSENE_REDUCED_RATES:
            if activity[fuel + "_gallons"]:
                # Form line 4e/4f and Schedule A line 4e/4f; both require type 2.
                main_gallons, main_cost, main_credit = ((30, 31, 33) if fuel == "kerosene_044"
                                                         else (38, 39, 41))
                schedule_gallons, schedule_cost, schedule_credit = ((127, 128, 130) if fuel == "kerosene_044"
                                                                     else (135, 136, 138))
                put(f"f2_{main_gallons}[0]" if not i else f"f1_{schedule_gallons}[0]",
                    _gallons(activity[fuel + "_gallons"]))
                main_type, schedule_type = ((28, 125) if fuel == "kerosene_044" else (36, 133))
                put(f"f2_{main_type}[0]" if not i else f"f1_{schedule_type}[0]", "2")
                if i:
                    put_money(schedule_cost, schedule_credit, activity[fuel + "_cost"], activity[fuel + "_credit"])
                else:
                    put_page_money(2, main_cost, main_credit,
                                   activity[fuel + "_cost"], activity[fuel + "_credit"])

        aviation_rows = (
            ("aviation_kerosene_commercial_200", 44, 46, 47, 49, 1, 3, 4, 6, None),
            ("aviation_kerosene_commercial_175", 52, 54, 55, 57, 9, 11, 12, 14, None),
            ("aviation_kerosene_noncommercial_243", 60, 62, 63, 65, 17, 19, 20, 22, (60, 17)),
            ("aviation_kerosene_noncommercial_218", 68, 70, 71, 73, 25, 27, 28, 30, (68, 25)),
            ("aviation_kerosene_lust", 76, 78, 79, 81, 33, 35, 36, 38, None),
        )
        for fuel, main_type, main_gallons, main_cost, main_credit, sched_type, sched_gallons, sched_cost, sched_credit, type_fields in aviation_rows:
            gallons = activity[fuel + "_gallons"]
            if not gallons:
                continue
            if type_fields:
                use_type = activity[fuel + "_use_type"]
                put(f"f2_{main_type if not i else sched_type}[0]", use_type)
            put(f"f2_{main_gallons if not i else sched_gallons}[0]", _gallons(gallons))
            put_page_money(2, main_cost if not i else sched_cost, main_credit if not i else sched_credit,
                           activity[fuel + "_cost"], activity[fuel + "_credit"])

        if activity["diesel_water_gallons"]:
            raw_type = activity["diesel_water_use_type"]
            printed_type = "Bus" if raw_type == "5" else raw_type
            put("f4_86[0]" if not i else "f4_1[0]", printed_type)
            if raw_type == "5":
                put("f4_87[0]" if not i else "f4_2[0]", ".124")
            put("f4_88[0]" if not i else "f4_3[0]", _gallons(activity["diesel_water_gallons"]))
            put_page_money(4, 89 if not i else 4, 91 if not i else 6,
                           activity["diesel_water_cost"], activity["diesel_water_credit"])
        if activity["diesel_water_export_gallons"]:
            put("f4_96[0]" if not i else "f4_11[0]",
                _gallons(activity["diesel_water_export_gallons"]))
            put_page_money(4, 97 if not i else 12, 99 if not i else 14,
                           activity["diesel_water_export_cost"], activity["diesel_water_export_credit"])
        if activity["diesel_water_blender_gallons"]:
            put("f4_102[0]" if not i else "f4_17[0]", activity["diesel_water_blender_registration"])
            put("f4_104[0]" if not i else "f4_19[0]",
                _gallons(activity["diesel_water_blender_gallons"]))
            put_page_money(4, 105 if not i else 20, 107 if not i else 22,
                           activity["diesel_water_blender_cost"], activity["diesel_water_blender_credit"])
        if not i and activity.get("card_issuer_total"):
            put("f4_64[0]", activity["card_issuer_registration"])
            for fuel, columns in (("diesel", (66, 67, 69)), ("kerosene", (73, 74, 76)),
                                  ("aviation_kerosene", (80, 81, 83))):
                claim = activity["card_issuer_claims"][fuel]
                if claim["gallons"]:
                    put(f"f4_{columns[0]}[0]", _gallons(claim["gallons"]))
                    put_page_money(4, columns[1], columns[2], claim["cost"], claim["credit"])
        line16a_gallons = activity["export_dyed_diesel_gallons"] + activity["export_gasoline_blendstock_gallons"]
        if line16a_gallons:
            put("f4_111[0]" if not i else "f4_26[0]", _gallons(line16a_gallons))
            cost = activity["export_dyed_diesel_cost"] + activity["export_gasoline_blendstock_cost"]
            credit = activity["exported_dyed_fuel_credit"]
            put_page_money(4, 112 if not i else 27, 114 if not i else 29, cost, credit)
        if activity["export_dyed_kerosene_gallons"]:
            put("f4_118[0]" if not i else "f4_33[0]",
                _gallons(activity["export_dyed_kerosene_gallons"]))
            put_page_money(4, 119 if not i else 34, 121 if not i else 36,
                           activity["export_dyed_kerosene_cost"], activity["export_dyed_kerosene_credit"])

        # Diesel lines 3a-b share cost and credit; separate line 3c and 3d boxes follow.
        diesel_type, diesel_gallons = ("f1_63[0]", 65) if i else ("f1_64[0]", 66)
        farm_diesel_type, farm_diesel_gallons = ("f1_66[0]", 68) if i else ("f1_67[0]", 69)
        if activity["diesel_gallons"]:
            if activity["diesel_use_type"] is not None:
                put(diesel_type, activity["diesel_use_type"])
            put(f"f1_{diesel_gallons}[0]", _gallons(activity["diesel_gallons"]))
        if activity["farm_diesel_gallons"]:
            put(farm_diesel_type, "1")
            put(f"f1_{farm_diesel_gallons}[0]", _gallons(activity["farm_diesel_gallons"]))
        diesel_cost = activity["diesel_cost"] + activity["farm_diesel_cost"]
        diesel_credit = activity["diesel_credit"] + activity["farm_diesel_credit"]
        if diesel_cost:
            put_money(69 if i else 70, 71 if i else 72, diesel_cost, diesel_credit)

        for fuel, gall_main, gall_schedule, cost_main, cost_schedule, credit_main, credit_schedule in (
                ("train_diesel", 77, 76, 78, 77, 80, 79),
                ("bus_diesel", 85, 84, 86, 85, 88, 87)):
            gallons = activity[fuel + "_gallons"]
            if gallons:
                put(f"f1_{gall_schedule if i else gall_main}[0]", _gallons(gallons))
                put_money(cost_schedule if i else cost_main, credit_schedule if i else credit_main,
                          activity[fuel + "_cost"], activity[fuel + "_credit"])
        doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
        if len(doc.pages) > 1:
            doc.update_page_form_field_values(doc.pages[1], fields, auto_regenerate=False)
            _overlay_vendor_claims(doc.pages[1], bool(i), doc, activity, 2)
        if len(doc.pages) > 2:
            doc.update_page_form_field_values(doc.pages[2], fields, auto_regenerate=True)
            if not i:
                _overlay_vendor_claims(doc.pages[2], False, doc, activity, 3)
            _overlay_alternative_claims(doc.pages[2], bool(i), doc, activity)
        if len(doc.pages) > 3:
            doc.update_page_form_field_values(doc.pages[3], fields, auto_regenerate=True)
            _overlay_form4136_page4_claims(doc.pages[3], bool(i), doc, activity)
        if i:
            # Schedule A line 17 subtotal is on its fourth page.
            total = {}
            _split(total, 4, 39, activity["total"])
            doc.update_page_form_field_values(doc.pages[3], total, auto_regenerate=False)
        if not i:
            total = {}
            _split(total, 4, 124, activity["total"])
            doc.update_page_form_field_values(doc.pages[3], total, auto_regenerate=False)
        buffer = BytesIO()
        doc.write(buffer)
        reader = PdfReader(buffer)
        reader.add_form_topname(f"Form4136A{i}" if i else "Form4136")
        writer.append(reader)
