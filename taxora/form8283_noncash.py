"""Form 8283 (Rev. December 2025), Noncash Charitable Contributions: routing of each donated item to Section A or Section B and the
required-field checks the form prints, plus the filing threshold.

Sources (pinned): f8283--2025 (Rev. December 2025) and i8283, data/irs-v1-sources-sha256.json.
  The form is attached when the total deduction for all contributed property is over $500.
  Section A: an item or group of similar items with a deduction of $5,000 or less, and publicly traded securities and certain other
    property whatever the amount; columns (e), (f), (g) (date acquired, how acquired, cost or basis) are optional when the deduction for
    the item is $500 or less. A vehicle needs the VIN unless Form 1098-C is attached.
  Section B: an item or group over $5,000 (not publicly traded securities, vehicles, intellectual property or inventory reportable in
    Section A); a qualified appraisal is required, and the form takes one form per item unless it is a group of similar items.
Refused (ValueError): negative amounts; a Section B item without a qualified appraisal marker; a vehicle in Section A without a VIN or a
Form 1098-C marker; a Section A item over $500 missing date acquired, how acquired or cost; an unknown property type; an unreviewed input.
This module routes and validates; the deduction amount itself is entered (it comes from Schedule A and the contribution limits).
Not built: Part II partial interests, Section B Part III/IV donee and appraiser declarations, Section C (over $500,000), qualified
conservation contribution relevant basis detail.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
TYPES = ("art_20000_or_more", "conservation", "historic_structure", "art_under_20000", "other_real_estate", "equipment",
         "securities", "collectibles", "intellectual_property", "vehicles", "clothing_household", "digital_assets", "other")
SECTION_A_ALWAYS = ("securities_public", "vehicle", "intellectual_property", "inventory")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8283', 'n/a', f"Form 8283 {label} cannot be negative.", f"Form 8283 {label} cannot be negative.")
    return m


def route(items, *, reviewed):
    """items: dicts with description, property_type, deduction, [publicly_traded, vehicle, vin, form_1098c, inventory,
    date_acquired, how_acquired, cost_basis, fmv, qualified_appraisal]."""
    if reviewed is not True:
        raise refuse('Form 8283', 'n/a', "Form 8283 requires an explicitly reviewed input set.", "Form 8283 requires an explicitly reviewed input set.")
    total = sum((_a("deduction", i["deduction"]) for i in items), ZERO)
    a, b = [], []
    for i in items:
        if i["property_type"] not in TYPES:
            raise refuse('Form 8283', 'n/a', "Form 8283 unknown property type: " + str(i["property_type"]), "Form 8283 unknown property type: " + str(i["property_type"]))
        ded = _a("deduction", i["deduction"])
        publicly = bool(i.get("publicly_traded")) and i["property_type"] == "securities"
        vehicle = bool(i.get("vehicle")) or i["property_type"] == "vehicles"
        always_a = publicly or vehicle or i["property_type"] == "intellectual_property" or bool(i.get("inventory"))
        if ded <= 5000 or always_a:
            if vehicle and not (i.get("vin") or i.get("form_1098c")):
                raise refuse('Form 8283', 'n/a', "Form 8283 a vehicle needs the VIN unless Form 1098-C is attached.", "Form 8283 a vehicle needs the VIN unless Form 1098-C is attached.")
            if ded > 500 and not (i.get("date_acquired") and i.get("how_acquired") and i.get("cost_basis") is not None):
                raise refuse('Form 8283', 'n/a', "Form 8283 Section A items over $500 need date acquired, how acquired and cost or basis.", "Form 8283 Section A items over $500 need date acquired, how acquired and cost or basis.")
            a.append(i)
        else:
            if i.get("qualified_appraisal") is not True:
                raise refuse('Form 8283', 'n/a', "Form 8283 Section B items over $5,000 need a qualified appraisal.", "Form 8283 Section B items over $5,000 need a qualified appraisal.")
            b.append(i)
    return {"total_deduction": total, "attach_form": total > 500, "section_a": a, "section_b": b,
            "section_b_forms": len(b)}
