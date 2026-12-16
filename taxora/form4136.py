"""Reviewed 2025 Form 4136 and per-activity Schedule A calculations and printing."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
import re

from pypdf import PdfReader, PdfWriter

from .money import money
from .source_registry import require_verified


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
OPTIONAL_FIELDS = (*FARM_FIELDS, *TRAIN_FIELDS, *BUS_FIELDS, *FISH_FIELDS,
                   *AVIATION_FIELDS, *AVIATION_EXPORT_FIELDS, *AVIATION_LUST_FIELDS,
                   *AVIATION_COMMERCIAL_FIELDS, *EXPORT_FIELDS, *KEROSENE_FIELDS)
ACTIVITY_OPTIONAL_FIELDS = (
    "diesel_use_type", "gas_other_use_type", "aviation_use_type", *FISH_FIELDS,
    *FARM_FIELDS, *TRAIN_FIELDS, *BUS_FIELDS,
    *AVIATION_FIELDS, *AVIATION_EXPORT_FIELDS, *AVIATION_LUST_FIELDS, *AVIATION_COMMERCIAL_FIELDS,
    *EXPORT_FIELDS, *KEROSENE_FIELDS,
)
RATES = {"gas": Decimal("0.183"), "diesel": Decimal("0.243")}
AVIATION_GAS_RATE = Decimal("0.193")
AVIATION_EXPORT_RATE = Decimal("0.194")
AVIATION_LUST_RATE = Decimal("0.001")
AVIATION_COMMERCIAL_RATE = Decimal("0.15")
EXPORT_RATES = {"export_gas": Decimal("0.184"), "export_diesel": Decimal("0.244")}
KEROSENE_RATE = Decimal("0.243")


def compute(data):
    """i4136--2025.pdf pp. 1–4; f4136--2025.pdf pp. 1–2, lines 1a-c and 3a-d."""
    require_verified("i4136", 2025)
    attestations = {
        "farm_use_reviewed", "train_use_reviewed", "bus_use_reviewed",
        "diesel_type8_use_reviewed", "diesel_type67_use_reviewed", "fishing_use_reviewed",
        "diesel_other_use_reviewed", "gas_bus_use_reviewed", "gas_other_use_reviewed",
        "aviation_use_reviewed", "aviation_export_reviewed", "aviation_lust_reviewed",
        "aviation_commercial_reviewed",
        "exported_fuel_reviewed", "kerosene_use_reviewed",
    }
    if (not isinstance(data, dict) or set(data) - {"activities", "reviewed"} - attestations
            or data["reviewed"] is not True or type(data["activities"]) is not list or not data["activities"]):
        raise ValueError("Review each qualifying Form 4136 business activity and its fuel records.")
    activities = []
    seen = set()
    for row in data["activities"]:
        present_optional = set(row) - set(FIELDS) if isinstance(row, dict) else set()
        groups = (set(FARM_FIELDS), set(TRAIN_FIELDS), set(BUS_FIELDS), set(FISH_FIELDS),
                  set(AVIATION_FIELDS), set(AVIATION_EXPORT_FIELDS), set(AVIATION_LUST_FIELDS),
                  set(AVIATION_COMMERCIAL_FIELDS), set(KEROSENE_FIELDS),
                  {"export_gas_gallons", "export_gas_cost"},
                  {"export_diesel_gallons", "export_diesel_cost"})
        allowed_row_fields = set(FIELDS) | set(OPTIONAL_FIELDS) | {
            "diesel_use_type", "gas_other_use_type", "aviation_use_type",
        }
        if (not isinstance(row, dict) or not set(FIELDS).issubset(row)
                or not set(row).issubset(allowed_row_fields)
                or any((present_optional & group) and not group.issubset(present_optional) for group in groups)):
            raise ValueError("Complete all Form 4136 business and fuel fields.")
        if type(row["code"]) is not str or not re.fullmatch(r"[0-9]{6}", row["code"]):
            raise ValueError("Enter the six-digit principal business activity code.")
        for key in ("make", "model", "equipment"):
            value = row[key]
            if (type(value) is not str or not value.strip() or not value.isprintable()
                    or "|" in value or len(value) > 36):
                raise ValueError("Enter equipment make, model and type for Form 4136.")
        signature = tuple(str(row[k]).strip().casefold() for k in FIELDS[:4])
        if signature in seen:
            raise ValueError("Review duplicate Form 4136 activities.")
        seen.add(signature)
        activity = dict(row)
        if "diesel_use_type" in activity and activity["diesel_use_type"] not in (
                "2", "6", "7", "8", "11", "13", "14", "15"):
            raise ValueError("Undyed diesel line 3a supports reviewed type of use 2, 6, 7, 8, 11, 13, 14, or 15.")
        diesel_use_type = activity.get("diesel_use_type", "2")
        if "diesel_use_type" in activity and diesel_use_type in ("6", "7") \
                and data.get("diesel_type67_use_reviewed") is not True:
            raise ValueError("Review that type 6 qualified local-bus or type 7 school-bus diesel qualifies.")
        if "diesel_use_type" in activity and diesel_use_type == "8" \
                and data.get("diesel_type8_use_reviewed") is not True:
            raise ValueError(
                "Review that type 8 diesel was used other than as fuel in a train or diesel highway vehicle, "
                "and not for off-highway business use."
            )
        if "diesel_use_type" in activity and diesel_use_type in ("11", "13", "14", "15") \
                and data.get("diesel_other_use_reviewed") is not True:
            raise ValueError(
                "Review qualified blood-collector, nonprofit educational, government, or aircraft-museum "
                "use and claimant eligibility, including any required no-waiver condition."
            )
        activity["diesel_use_type"] = diesel_use_type
        has_farm_fields = set(FARM_FIELDS).issubset(row)
        has_train_fields = set(TRAIN_FIELDS).issubset(row)
        has_bus_fields = set(BUS_FIELDS).issubset(row)
        has_fishing_fields = set(FISH_FIELDS).issubset(row)
        has_aviation_fields = set(AVIATION_FIELDS).issubset(row)
        if "aviation_use_type" in row and not has_aviation_fields:
            raise ValueError("Enter aviation gasoline line 2b gallons and cost with its use type.")
        aviation_gallons, aviation_cost = Decimal("0"), money(0)
        if has_aviation_fields:
            raw_aviation = str(row["aviation_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_aviation):
                raise ValueError("Enter nonnegative aviation gasoline gallons with up to three decimals.")
            aviation_gallons = Decimal(raw_aviation)
            aviation_cost = money(row["aviation_cost"])
            if aviation_cost < 0 or bool(aviation_gallons) != bool(aviation_cost):
                raise ValueError("Match actual aviation gasoline costs to qualified gallons.")
            aviation_type = row.get("aviation_use_type", "")
            if aviation_gallons:
                if aviation_type not in ("1", "2", "9", "10", "11", "13", "14", "15"):
                    raise ValueError("Aviation gasoline line 2b supports reviewed types 1, 2, 9, 10, 11, 13, 14, or 15.")
                if data.get("aviation_use_reviewed") is not True:
                    raise ValueError("Review aviation gasoline use, ultimate-purchaser status and any type 13/14 no-waiver rules.")
                activity["aviation_use_type"] = aviation_type
            elif aviation_type not in ("", None):
                raise ValueError("Aviation gasoline line 2b type requires positive qualified gallons.")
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
                raise ValueError("Enter nonnegative exported aviation gasoline gallons with up to three decimals.")
            export_gallons = Decimal(raw_export)
            export_cost = money(row["aviation_export_cost"])
            if export_cost < 0 or bool(export_gallons) != bool(export_cost):
                raise ValueError("Match actual costs to exported aviation gasoline gallons.")
            if export_gallons and data.get("aviation_export_reviewed") is not True:
                raise ValueError("Review exported aviation gasoline and retain proof of exportation.")
        activity["aviation_export_gallons"] = export_gallons
        activity["aviation_export_cost"] = export_cost
        activity["aviation_export_credit"] = (export_gallons * AVIATION_EXPORT_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        has_aviation_lust_fields = set(AVIATION_LUST_FIELDS).issubset(row)
        lust_gallons, lust_cost = Decimal("0"), money(0)
        if has_aviation_lust_fields:
            raw_lust = str(row["aviation_lust_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_lust):
                raise ValueError("Enter nonnegative aviation fuel gallons for line 2d.")
            lust_gallons = Decimal(raw_lust)
            lust_cost = money(row["aviation_lust_cost"])
            if lust_cost < 0 or bool(lust_gallons) != bool(lust_cost):
                raise ValueError("Match actual costs to aviation fuel gallons claimed for line 2d.")
            if lust_gallons and data.get("aviation_lust_reviewed") is not True:
                raise ValueError("Review that aviation fuel was used in foreign trade and LUST tax was paid.")
        activity["aviation_lust_gallons"] = lust_gallons
        activity["aviation_lust_cost"] = lust_cost
        activity["aviation_lust_credit"] = (lust_gallons * AVIATION_LUST_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        has_aviation_commercial_fields = set(AVIATION_COMMERCIAL_FIELDS).issubset(row)
        commercial_gallons, commercial_cost = Decimal("0"), money(0)
        if has_aviation_commercial_fields:
            raw_commercial = str(row["aviation_commercial_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_commercial):
                raise ValueError("Enter nonnegative commercial aviation gasoline gallons for line 2a.")
            commercial_gallons = Decimal(raw_commercial)
            commercial_cost = money(row["aviation_commercial_cost"])
            if commercial_cost < 0 or bool(commercial_gallons) != bool(commercial_cost):
                raise ValueError("Match actual costs to commercial aviation gasoline gallons.")
            if commercial_gallons and data.get("aviation_commercial_reviewed") is not True:
                raise ValueError("Review that aviation gasoline was used in commercial aviation, not foreign trade.")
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
                    raise ValueError(f"Enter nonnegative {fuel.replace('_', ' ')} gallons with up to three decimals.")
                gallons = Decimal(raw_export)
                cost = money(row[cost_key])
                if cost < 0 or bool(gallons) != bool(cost):
                    raise ValueError(f"Match actual costs to {fuel.replace('_', ' ')} gallons.")
                if gallons and data.get("exported_fuel_reviewed") is not True:
                    raise ValueError("Review export eligibility and retain proof of exportation for the fuel claim.")
            activity[gallons_key] = gallons
            activity[cost_key] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        kerosene_gallons, kerosene_cost = Decimal("0"), money(0)
        if set(KEROSENE_FIELDS).issubset(row):
            raw_kerosene = str(row["kerosene_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_kerosene):
                raise ValueError("Enter nonnegative nontaxable-use kerosene gallons with up to three decimals.")
            kerosene_gallons = Decimal(raw_kerosene)
            kerosene_cost = money(row["kerosene_cost"])
            if kerosene_cost < 0 or bool(kerosene_gallons) != bool(kerosene_cost):
                raise ValueError("Match actual kerosene costs to qualified gallons.")
            if kerosene_gallons and data.get("kerosene_use_reviewed") is not True:
                raise ValueError("Review nontaxable non-aviation kerosene use and that the fuel was undyed.")
        activity["kerosene_gallons"] = kerosene_gallons
        activity["kerosene_cost"] = kerosene_cost
        activity["kerosene_credit"] = (kerosene_gallons * KEROSENE_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        if "gas_other_use_type" in row and not has_fishing_fields:
            raise ValueError("Enter gasoline line 1c gallons and cost with its use type.")
        if has_farm_fields and data.get("farm_use_reviewed") is not True:
            raise ValueError("Review that farm-use fuel was used on a farm for farming purposes.")
        if has_train_fields and data.get("train_use_reviewed") is not True:
            raise ValueError("Review that the undyed diesel was used in trains.")
        if has_bus_fields and data.get("bus_use_reviewed") is not True:
            raise ValueError("Review that the diesel qualifies for the intercity or local bus credit.")
        if has_fishing_fields:
            gas_other_use_type = row.get("gas_other_use_type", "4")
            if gas_other_use_type not in ("4", "5", "7", "11", "13", "14", "15"):
                raise ValueError("Gasoline line 1c supports reviewed type of use 4, 5, 7, 11, 13, 14, or 15.")
            if gas_other_use_type == "4" and data.get("fishing_use_reviewed") is not True:
                raise ValueError("Review that gasoline was used in a boat engaged in commercial fishing.")
            if gas_other_use_type in ("5", "7") and data.get("gas_bus_use_reviewed") is not True:
                raise ValueError("Review that gasoline qualifies for the intercity/local or school-bus use.")
            if gas_other_use_type in ("11", "13", "14", "15") \
                    and data.get("gas_other_use_reviewed") is not True:
                raise ValueError(
                    "Review qualified blood-collector, nonprofit educational, government, or aircraft-museum "
                    "use and claimant eligibility, including any required no-waiver condition."
                )
            activity["gas_other_use_type"] = gas_other_use_type
        activity["farm_use_reviewed"] = data.get("farm_use_reviewed") is True
        for fuel, rate in RATES.items():
            raw = str(row[fuel + "_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw):
                raise ValueError("Enter nonnegative qualified gallons with up to three decimal places.")
            gallons = Decimal(raw)
            cost = money(row[fuel + "_cost"])
            if cost < 0 or bool(gallons) != bool(cost):
                raise ValueError("Match actual fuel costs to qualified gallons.")
            activity[fuel + "_gallons"] = gallons
            activity[fuel + "_cost"] = cost
            activity[fuel + "_credit"] = (gallons * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            farm_gallons_key, farm_cost_key = f"farm_{fuel}_gallons", f"farm_{fuel}_cost"
            farm_gallons = Decimal("0")
            farm_cost = money(0)
            if has_farm_fields:
                raw_farm = str(row[farm_gallons_key])
                if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_farm):
                    raise ValueError("Enter nonnegative farm-use gallons with up to three decimal places.")
                farm_gallons = Decimal(raw_farm)
                farm_cost = money(row[farm_cost_key])
                if farm_cost < 0 or bool(farm_gallons) != bool(farm_cost):
                    raise ValueError("Match actual fuel costs to qualified farm-use gallons.")
            activity[farm_gallons_key] = farm_gallons
            activity[farm_cost_key] = farm_cost
            activity[f"farm_{fuel}_credit"] = (farm_gallons * rate).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        train_gallons, train_cost = Decimal("0"), money(0)
        if has_train_fields:
            raw_train = str(row["train_diesel_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_train):
                raise ValueError("Enter nonnegative train diesel gallons with up to three decimal places.")
            train_gallons = Decimal(raw_train)
            train_cost = money(row["train_diesel_cost"])
            if train_cost < 0 or bool(train_gallons) != bool(train_cost):
                raise ValueError("Match actual fuel costs to qualified train diesel gallons.")
        activity["train_diesel_gallons"] = train_gallons
        activity["train_diesel_cost"] = train_cost
        activity["train_diesel_credit"] = (train_gallons * RATES["diesel"]).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        bus_gallons, bus_cost = Decimal("0"), money(0)
        if has_bus_fields:
            raw_bus = str(row["bus_diesel_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_bus):
                raise ValueError("Enter nonnegative eligible bus diesel gallons with up to three decimal places.")
            bus_gallons = Decimal(raw_bus)
            bus_cost = money(row["bus_diesel_cost"])
            if bus_cost < 0 or bool(bus_gallons) != bool(bus_cost):
                raise ValueError("Match actual fuel costs to eligible bus diesel gallons.")
        activity["bus_diesel_gallons"] = bus_gallons
        activity["bus_diesel_cost"] = bus_cost
        activity["bus_diesel_credit"] = (bus_gallons * Decimal("0.17")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        fishing_gallons, fishing_cost = Decimal("0"), money(0)
        if has_fishing_fields:
            raw_fishing = str(row["fishing_gas_gallons"])
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_fishing):
                raise ValueError("Enter nonnegative commercial-fishing gasoline gallons with up to three decimals.")
            fishing_gallons = Decimal(raw_fishing)
            fishing_cost = money(row["fishing_gas_cost"])
            if fishing_cost < 0 or bool(fishing_gallons) != bool(fishing_cost):
                raise ValueError("Match actual gasoline costs to commercial-fishing gallons.")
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
                              + activity["kerosene_credit"])
        if not activity["total"]:
            raise ValueError("Each Form 4136 activity needs a positive fuel credit.")
        activities.append(activity)
    main = max(activities, key=lambda a: a["total"]).copy()
    for key in (*FIELDS[4:], *FARM_FIELDS, "gas_credit", "diesel_credit",
                "farm_gas_credit", "farm_diesel_credit", "total"):
        main[key] = sum((a.get(key, money(0)) for a in activities), money(0))
    main["train_diesel_gallons"] = sum((a["train_diesel_gallons"] for a in activities), Decimal("0"))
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
    gas_other_use_types = {a["gas_other_use_type"] for a in activities if a["fishing_gas_gallons"]}
    main["gas_other_use_type"] = next(iter(gas_other_use_types)) if len(gas_other_use_types) == 1 else None
    diesel_use_types = {a["diesel_use_type"] for a in activities if a["diesel_gallons"]}
    main["diesel_use_type"] = next(iter(diesel_use_types)) if len(diesel_use_types) == 1 else None
    aviation_use_types = {a.get("aviation_use_type") for a in activities if a["aviation_gallons"]}
    main["aviation_use_type"] = next(iter(aviation_use_types)) if len(aviation_use_types) == 1 else None
    return main, activities


def _split(fields, page, start, amount):
    dollars, cents = f"{amount:.2f}".split(".")
    fields[f"f{page}_{start}[0]"] = dollars
    fields[f"f{page}_{start + 1}[0]"] = cents


def _gallons(value):
    return format(value.normalize(), "f") if value else "0"


def append_pdf(writer, root, identity, result):
    main, activities = result
    templates = {}
    for i, activity in enumerate([main] + (activities if len(activities) > 1 else [])):
        form = "f4136sa" if i else "f4136"
        if form not in templates:
            source = (root / f"{form}--2025.pdf").read_bytes()
            if sha256(source).hexdigest() != require_verified(form, 2025).sha256:
                raise ValueError("Unexpected Form 4136 or Schedule A template.")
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
            # Main line 4a shares cost/credit boxes with line 4b; Schedule A line 5c is separate.
            put("f2_3[0]" if not i else "f2_19[0]", _gallons(activity["kerosene_gallons"]))
            if i:
                put_page_money(2, 20, 22, activity["kerosene_cost"], activity["kerosene_credit"])
            else:
                put_page_money(2, 7, 9, activity["kerosene_cost"], activity["kerosene_credit"])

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
