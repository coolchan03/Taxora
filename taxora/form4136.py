"""2025 Form 4136 and Schedule A. Off-highway business use, type 2."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
import re

from pypdf import PdfReader, PdfWriter

from .money import money
from .source_registry import require_verified


FIELDS = ("code", "make", "model", "equipment", "gas_gallons", "gas_cost", "diesel_gallons", "diesel_cost")
RATES = {"gas": Decimal("0.183"), "diesel": Decimal("0.243")}


def compute(data):
    """i4136--2025.pdf pp. 1–4, lines 1a and 3a. Sum Schedule A credits after rounding."""
    require_verified("i4136", 2025)
    if (not isinstance(data, dict) or set(data) != {"activities", "reviewed"}
            or data["reviewed"] is not True or type(data["activities"]) is not list or not data["activities"]):
        raise ValueError("Review each qualifying Form 4136 business activity and its fuel records.")
    activities = []
    seen = set()
    for row in data["activities"]:
        if not isinstance(row, dict) or set(row) != set(FIELDS):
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
        activity["total"] = activity["gas_credit"] + activity["diesel_credit"]
        if not activity["total"]:
            raise ValueError("Each Form 4136 activity needs a positive fuel credit.")
        activities.append(activity)
    main = max(activities, key=lambda a: a["total"]).copy()
    for key in (*FIELDS[4:], "gas_credit", "diesel_credit", "total"):
        main[key] = sum(a[key] for a in activities)
    return main, activities


def _split(fields, page, start, amount):
    dollars, cents = f"{amount:.2f}".split(".")
    fields[f"f{page}_{start}[0]"] = dollars
    fields[f"f{page}_{start + 1}[0]"] = cents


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
        # CRNs 362 and 360 each share cost and credit boxes across bracketed rows.
        for fuel, gallons, cost in (("gas", 12, 20), ("diesel", 66, 70)):
            if activity[fuel + "_gallons"]:
                if fuel == "diesel":
                    fields[f"f1_{64-offset}[0]"] = "2"
                fields[f"f1_{gallons-offset}[0]"] = str(activity[fuel + "_gallons"])
                _split(fields, 1, cost - offset, activity[fuel + "_cost"])
                _split(fields, 1, cost + 2 - offset, activity[fuel + "_credit"])
        doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
        total = {}
        _split(total, 4, 39 if i else 124, activity["total"])
        doc.update_page_form_field_values(doc.pages[3], total, auto_regenerate=False)
        buffer = BytesIO()
        doc.write(buffer)
        reader = PdfReader(buffer)
        reader.add_form_topname(f"Form4136A{i}" if i else "Form4136")
        writer.append(reader)
