"""Registered ultimate-vendor claims for 2025 Form 4136 lines 6-8."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import re

from .money import money
from .diagnostics import refuse


RULES = {
    "6a": (Decimal("0.243"), "360", "UV", None, "certificate"),
    "6b": (Decimal("0.17"), "350", "UB", None, "waiver"),
    "7a": (Decimal("0.243"), "346", "UV", None, "certificate"),
    "7b": (Decimal("0.243"), "346", "UP", None, "sales record"),
    "7c": (Decimal("0.17"), "347", "UB", None, "waiver"),
    "8a": (Decimal("0.175"), "355", "UA", None, "waiver"),
    "8b": (Decimal("0.200"), "417", "UA", None, "waiver"),
    "8c": (Decimal("0.025"), "418", "UA", None, "certificate"),
    "8d": (Decimal("0.243"), "346", "UA", ("1", "9", "10", "11", "13", "14", "15", "16"), "certificate-or-waiver"),
    "8e": (Decimal("0.218"), "369", "UA", ("1", "9", "10", "11", "13", "14", "15", "16"), "certificate-or-waiver"),
    "8f": (Decimal("0.001"), "433", "UA", ("9",), "waiver"),
}

ROW_FIELDS = {
    "activity_index", "line", "sale_id", "gallons", "cost", "registration",
    "use_type", "buyer_name", "buyer_tin", "buyer_address", "sale_date",
    "supporting_document_reviewed",
}


def compute(rows, activity_count, reviewed=False):
    """Validate documented vendor sales and return schedule-ready per-activity claims."""
    if type(rows) is not list:
        raise refuse('Form 4136', 'n/a', "Form 4136 ultimate-vendor sales must be a list of reviewed sale records.", "Form 4136 ultimate-vendor sales must be a list of reviewed sale records.")
    if rows and reviewed is not True:
        raise refuse('Form 4136', 'n/a', "Review registered ultimate-vendor sales, registrations, buyer certificates or waivers, and duplicate-claim controls.", "Review registered ultimate-vendor sales, registrations, buyer certificates or waivers, and duplicate-claim controls.")
    activity_claims = [dict() for _ in range(activity_count)]
    statements = []
    validated = []
    sale_records = defaultdict(list)
    for row in rows:
        if type(row) is not dict or set(row) != ROW_FIELDS:
            raise refuse('Form 4136', 'n/a', "Complete each registered ultimate-vendor sale record with the documented fields.", "Complete each registered ultimate-vendor sale record with the documented fields.")
        line = row["line"]
        if line not in RULES:
            raise refuse('Form 4136', '6a', "Registered ultimate-vendor claims support only Form 4136 lines 6a-8f.", "Registered ultimate-vendor claims support only Form 4136 lines 6a-8f.")
        rate, crn, required_prefix, allowed_types, document_kind = RULES[line]
        try:
            activity_index = int(row["activity_index"])
        except (TypeError, ValueError):
            raise refuse('Form 4136', 'n/a', "Select the Form 4136 business activity for each ultimate-vendor sale.", "Select the Form 4136 business activity for each ultimate-vendor sale.") from None
        if type(row["activity_index"]) is bool or not 1 <= activity_index <= activity_count:
            raise refuse('Form 4136', 'n/a', "Ultimate-vendor sale activity number must reference a listed Form 4136 activity.", "Ultimate-vendor sale activity number must reference a listed Form 4136 activity.")
        sale_id = row["sale_id"]
        if type(sale_id) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,39}", sale_id):
            raise refuse('Form 4136', 'n/a', "Enter a unique sale or invoice reference for each ultimate-vendor claim.", "Enter a unique sale or invoice reference for each ultimate-vendor claim.")
        if type(row["registration"]) is not str:
            raise refuse('Form 4136', 'n/a', "Enter the IRS Form 637 registration number, including its activity prefix.", "Enter the IRS Form 637 registration number, including its activity prefix.")
        registration = row["registration"].strip().upper()
        prefixes = ("UV", "UP") if line == "7b" else (("UA", "UV") if line in ("8d", "8e") and row["use_type"] == "14" else (required_prefix,))
        if not any(re.fullmatch(prefix + r"[0-9]{1,12}", registration) for prefix in prefixes):
            raise refuse('Form 4136', 'see message', f"Form 4136 line {line} requires a valid IRS Form 637 {' or '.join(prefixes)} registration number.", f"Form 4136 line {line} requires a valid IRS Form 637 {' or '.join(prefixes)} registration number.")
        raw_gallons = str(row["gallons"])
        if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,3})?", raw_gallons):
            raise refuse('Form 4136', 'n/a', "Enter positive ultimate-vendor qualified gallons with up to three decimals.", "Enter positive ultimate-vendor qualified gallons with up to three decimals.")
        gallons = Decimal(raw_gallons)
        cost = money(row["cost"])
        if gallons <= 0 or cost <= 0:
            raise refuse('Form 4136', 'n/a', "Match positive actual sale cost to positive ultimate-vendor qualified gallons.", "Match positive actual sale cost to positive ultimate-vendor qualified gallons.")
        use_type = row["use_type"]
        if allowed_types is None:
            if use_type not in ("", None):
                raise refuse('Form 4136', 'see message', f"Form 4136 line {line} does not take a type-of-use number.", f"Form 4136 line {line} does not take a type-of-use number.")
            use_type = None
        elif use_type not in allowed_types:
            raise refuse('Form 4136', 'see message', f"Form 4136 line {line} requires an allowed type-of-use number.", f"Form 4136 line {line} requires an allowed type-of-use number.")
        if line == "8f" and use_type != "9":
            raise refuse('Form 4136', '8f', "Form 4136 line 8f is limited to type 9 foreign-trade aviation use.", "Form 4136 line 8f is limited to type 9 foreign-trade aviation use.")
        name, address, tin, sale_date = (row[k] for k in ("buyer_name", "buyer_address", "buyer_tin", "sale_date"))
        for label, value, limit in (("buyer name", name, 100), ("buyer address", address, 160)):
            if type(value) is not str or not value.strip() or len(value) > limit or not value.isprintable() or "|" in value:
                raise refuse('Form 4136', 'n/a', f"Enter a printable buyer {label} for each ultimate-vendor claim.", f"Enter a printable buyer {label} for each ultimate-vendor claim.")
        if line in ("6a", "7a") and (type(tin) is not str or not re.fullmatch(r"[0-9]{9}", tin)):
            raise refuse('Form 4136', 'see message', f"Form 4136 line {line} requires the government buyer's nine-digit TIN for its attached statement.", f"Form 4136 line {line} requires the government buyer's nine-digit TIN for its attached statement.")
        if line not in ("6a", "7a") and tin not in ("", None) and (
                type(tin) is not str or not re.fullmatch(r"[0-9]{9}", tin)):
            raise refuse('Form 4136', 'n/a', "Enter a nine-digit buyer TIN or leave it blank.", "Enter a nine-digit buyer TIN or leave it blank.")
        try:
            parsed_date = date.fromisoformat(sale_date)
        except (TypeError, ValueError):
            raise refuse('Form 4136', 'n/a', "Enter each ultimate-vendor sale date in YYYY-MM-DD format.", "Enter each ultimate-vendor sale date in YYYY-MM-DD format.") from None
        if parsed_date.year != 2025:
            raise refuse('Form 4136', '6', "Form 4136 lines 6-8 include only sales made during 2025.", "Form 4136 lines 6-8 include only sales made during 2025.")
        if row["supporting_document_reviewed"] is not True:
            raise refuse('Form 4136', 'see message', f"Review the required buyer {document_kind} and sale eligibility for Form 4136 line {line}.", f"Review the required buyer {document_kind} and sale eligibility for Form 4136 line {line}.")
        if line in ("6a", "7a"):
            statements.append(f"Activity {activity_index}; line {line}; buyer {name}; TIN {tin}; gallons {gallons}")
        elif line == "7b":
            statements.append(f"Activity {activity_index}; line 7b; date {sale_date}; buyer {name}; address {address}; gallons {gallons}")
        elif line in ("8d", "8e"):
            statements.append(f"Activity {activity_index}; line {line}; sale {sale_id}; use type {use_type}; buyer {name}; gallons {gallons}")
        record = dict(row, activity_index=activity_index, line=line, sale_id=sale_id,
                      gallons=gallons, cost=cost, registration=registration, use_type=use_type,
                      rate=rate, crn=crn, buyer_name=name.strip(), buyer_tin=(tin or "").strip(),
                      buyer_address=address.strip(), sale_date=sale_date)
        validated.append(record)
        sale_records[sale_id].append(record)

    for sale_id, sale in sale_records.items():
        if len(sale) == 1:
            continue
        if len(sale) != 2 or {item["line"] for item in sale} - {"8d", "8e", "8f"}:
            raise refuse('Form 4136', '8f', "A sale reference can appear on multiple claim lines only for the additional line 8f LUST claim.", "A sale reference can appear on multiple claim lines only for the additional line 8f LUST claim.")
        lust = next((item for item in sale if item["line"] == "8f"), None)
        base = next((item for item in sale if item["line"] in ("8d", "8e")), None)
        if (lust is None or base is None or base["use_type"] != "9"
                or lust["gallons"] != base["gallons"]
                or lust["activity_index"] != base["activity_index"]
                or lust["buyer_name"] != base["buyer_name"]
                or lust["buyer_tin"] != base["buyer_tin"]
                or lust["buyer_address"] != base["buyer_address"]
                or lust["sale_date"] != base["sale_date"]
                or lust["cost"] != base["cost"]):
            raise refuse('Form 4136', '8d', "Line 8f gallons must match a same-sale, same-buyer type 9 line 8d or 8e claim.", "Line 8f gallons must match a same-sale, same-buyer type 9 line 8d or 8e claim.")

    for record in validated:
        target = activity_claims[record["activity_index"] - 1]
        line = record["line"]
        claim = target.setdefault(line, {"gallons": Decimal("0"), "cost": money(0), "credit": money(0),
                                         "rate": record["rate"], "crn": record["crn"], "use_types": set(),
                                         "registrations": set()})
        claim["gallons"] += record["gallons"]
        claim["cost"] += record["cost"]
        claim["use_types"].add(record["use_type"])
        claim["registrations"].add(record["registration"])
    total = money(0)
    for claims in activity_claims:
        for line, claim in claims.items():
            claim["credit"] = (claim["gallons"] * claim["rate"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            claim["use_type"] = next(iter(claim["use_types"])) if len(claim["use_types"]) == 1 else None
            claim["registrations"] = sorted(claim["registrations"])
            claim["use_types"] = sorted(value for value in claim["use_types"] if value is not None)
        if "7a" in claims or "7b" in claims:
            gallons = sum((claims.get(line, {}).get("gallons", Decimal("0")) for line in ("7a", "7b")), Decimal("0"))
            credit = (gallons * Decimal("0.243")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if "7a" in claims:
                claims["7a"]["credit"] = credit
            else:
                claims["7b"]["credit"] = credit
            if "7a" in claims and "7b" in claims:
                claims["7b"]["credit"] = money(0)
        total += sum((claim["credit"] for claim in claims.values()), money(0))
    return {"activities": activity_claims, "total": total, "statement": statements,
            "records": validated}
