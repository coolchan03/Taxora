"""2025 Form 4136 and Schedule A. Gasoline and undyed diesel use types 1, 2, and 8, plus 3c–3d."""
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
OPTIONAL_FIELDS = (*FARM_FIELDS, *TRAIN_FIELDS, *BUS_FIELDS)
RATES = {"gas": Decimal("0.183"), "diesel": Decimal("0.243")}


def compute(data):
    """i4136--2025.pdf pp. 1–4; f4136--2025.pdf pp. 1–2, lines 1a-b and 3a-d."""
    require_verified("i4136", 2025)
    attestations = {
        "farm_use_reviewed", "train_use_reviewed", "bus_use_reviewed",
        "diesel_type8_use_reviewed",
    }
    if (not isinstance(data, dict) or set(data) - {"activities", "reviewed"} - attestations
            or data["reviewed"] is not True or type(data["activities"]) is not list or not data["activities"]):
        raise ValueError("Review each qualifying Form 4136 business activity and its fuel records.")
    activities = []
    seen = set()
    for row in data["activities"]:
        present_optional = set(row) - set(FIELDS) if isinstance(row, dict) else set()
        groups = (set(FARM_FIELDS), set(TRAIN_FIELDS), set(BUS_FIELDS))
        allowed_row_fields = set(FIELDS) | set(OPTIONAL_FIELDS) | {"diesel_use_type"}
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
        if "diesel_use_type" in activity and activity["diesel_use_type"] not in ("2", "8"):
            raise ValueError("Undyed diesel line 3a supports reviewed type of use 2 or 8.")
        diesel_use_type = activity.get("diesel_use_type", "2")
        if "diesel_use_type" in activity and diesel_use_type == "8" \
                and data.get("diesel_type8_use_reviewed") is not True:
            raise ValueError(
                "Review that type 8 diesel was used other than as fuel in a train or diesel highway vehicle, "
                "and not for off-highway business use."
            )
        activity["diesel_use_type"] = diesel_use_type
        has_farm_fields = set(FARM_FIELDS).issubset(row)
        has_train_fields = set(TRAIN_FIELDS).issubset(row)
        has_bus_fields = set(BUS_FIELDS).issubset(row)
        if has_farm_fields and data.get("farm_use_reviewed") is not True:
            raise ValueError("Review that farm-use fuel was used on a farm for farming purposes.")
        if has_train_fields and data.get("train_use_reviewed") is not True:
            raise ValueError("Review that the undyed diesel was used in trains.")
        if has_bus_fields and data.get("bus_use_reviewed") is not True:
            raise ValueError("Review that the diesel qualifies for the intercity or local bus credit.")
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
        activity["total"] = sum((activity[f"{prefix}{fuel}_credit"] for prefix in ("", "farm_")
                                 for fuel in RATES), money(0))
        activity["total"] += activity["train_diesel_credit"] + activity["bus_diesel_credit"]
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
    diesel_use_types = {a["diesel_use_type"] for a in activities if a["diesel_gallons"]}
    main["diesel_use_type"] = next(iter(diesel_use_types)) if len(diesel_use_types) == 1 else None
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
        offset = int(bool(i))
        values = [identity["name"], identity["ein"]]
        if not i:
            values.append(len(activities))
        values.extend([identity["name"], identity["ein"], *(activity[k] for k in FIELDS[:4])])
        fields = {f"f1_{j}[0]": str(v) for j, v in enumerate(values, 1)}
        if not i:
            fields["c1_1[0]"] = "/1"
        schedule_names = PdfReader(BytesIO(templates[form])).get_fields() if i else {}

        def schedule_fields(values):
            if not i:
                return values
            return {next((name for name in schedule_names if name.endswith("." + key)), key): value
                    for key, value in values.items()}
        # CRNs 362 and 360 each share cost and credit boxes across bracketed rows.
        for fuel, gallons, cost in (("gas", 12, 20), ("diesel", 66, 70)):
            if activity[fuel + "_gallons"]:
                if fuel == "diesel":
                    type_field, gallon_field = ("f1_63[0]", "f1_65[0]") if i else ("f1_64[0]", "f1_66[0]")
                    if activity["diesel_use_type"] is not None:
                        fields.update(schedule_fields({type_field: activity["diesel_use_type"]}))
                    fields.update(schedule_fields({gallon_field: _gallons(activity[fuel + "_gallons"])}))
                else:
                    fields.update(schedule_fields({f"f1_{gallons-offset}[0]": _gallons(activity[fuel + "_gallons"])}))
                cost_fields, credit_fields = {}, {}
                _split(cost_fields, 1, cost - offset, activity[fuel + "_cost"])
                _split(credit_fields, 1, cost + 2 - offset, activity[fuel + "_credit"])
                fields.update(schedule_fields(cost_fields))
                fields.update(schedule_fields(credit_fields))
        for fuel, gallons, cost in (("gas", 26, 27), ("diesel", 77, 78)):
            if activity[f"farm_{fuel}_gallons"]:
                fields.update(schedule_fields({f"f1_{gallons-offset}[0]": _gallons(activity[f"farm_{fuel}_gallons"])}))
                cost_fields, credit_fields = {}, {}
                _split(cost_fields, 1, cost - offset, activity[f"farm_{fuel}_cost"])
                _split(credit_fields, 1, cost + 2 - offset, activity[f"farm_{fuel}_credit"])
                fields.update(schedule_fields(cost_fields))
                fields.update(schedule_fields(credit_fields))
        if activity["train_diesel_gallons"]:
            fields.update(schedule_fields({f"f1_{85-offset}[0]": _gallons(activity["train_diesel_gallons"])}))
            cost_fields, credit_fields = {}, {}
            _split(cost_fields, 1, 86 - offset, activity["train_diesel_cost"])
            _split(credit_fields, 1, 88 - offset, activity["train_diesel_credit"])
            fields.update(schedule_fields(cost_fields))
            fields.update(schedule_fields(credit_fields))
        if activity["bus_diesel_gallons"]:
            fields.update(schedule_fields({f"f1_{93-offset}[0]": _gallons(activity["bus_diesel_gallons"])}))
            cost_fields, credit_fields = {}, {}
            _split(cost_fields, 1, 94 - offset, activity["bus_diesel_cost"])
            _split(credit_fields, 1, 96 - offset, activity["bus_diesel_credit"])
            fields.update(schedule_fields(cost_fields))
            fields.update(schedule_fields(credit_fields))
        doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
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
