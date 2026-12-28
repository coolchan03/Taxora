"""2025 Form 1118 Schedule B limitation math for reviewed category workpapers.

The caller supplies completed Schedule A/J/H foreign taxable income and Schedule B
tax totals, with source IDs. This module computes Schedule B, Part II lines 6-14
and Part III lines 7-10. It does not prepare Schedules A, C-I, J, K, or L.
Sources: 2025 Form 1118 pp. 2-3 and Instructions pp. 13-15, 2025 pins in source_registry.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .money import money
from .source_registry import require_verified
from . import (form1118_schedule_a, form1118_schedule_h_assets,
               form1118_schedule_h_part_iii, form1118_schedule_k)
from .diagnostics import refuse

ZERO = Decimal("0.00")
CATEGORIES = {"PAS", "GEN", "FB"}
CATEGORY_FIELDS = {
    "code", "schedule_a_line17", "taxes_paid_accrued", "taxes_suspended_909",
    "taxes_deemed_paid", "schedule_g_reductions", "high_tax_reclass",
    "carrybacks_carryovers", "worldwide_taxable_income", "line8b_adjustment",
    "limitation_increase_960c", "schedule_j_required", "source_id", "reviewed", "schedule_k",
}
ROOT_FIELDS = {"tax_year", "reviewed", "us_tax_liability", "categories",
               "boycott_reduction", "boycott_reviewed", "boycott_source_id",
               "schedule_a_rows"}


def _amount(name, value, *, signed=False):
    try:
        result = money(value)
    except ValueError:
        raise refuse('Form 1118', 'n/a', f"Form 1118 {name} must be a decimal dollar amount.", f"Form 1118 {name} must be a decimal dollar amount.") from None
    if not signed and result < ZERO:
        raise refuse('Form 1118', 'n/a', f"Form 1118 {name} cannot be negative.", f"Form 1118 {name} cannot be negative.")
    return result


def _source_id(value, label):
    if (type(value) is not str or not value or value != value.strip() or len(value) > 160
            or not value.isprintable() or "|" in value):
        raise refuse('Form 1118', 'n/a', f"Form 1118 {label} needs a stable reviewed source ID.", f"Form 1118 {label} needs a stable reviewed source ID.")


def _round_ratio(numerator, denominator):
    # Instructions, p. 15: use as many decimal places as digits left of the
    # decimal in adjusted worldwide taxable income (line 8c).
    whole_digits = len(str(int(denominator)))
    quantum = Decimal(1).scaleb(-whole_digits)
    with localcontext() as ctx:
        ctx.prec = 40
        return (numerator / denominator).quantize(quantum, rounding=ROUND_HALF_UP)


def compute(data):
    """Compute the Schedule B foreign-tax-credit limitation from reviewed totals."""
    require_verified("f1118", 2025)
    require_verified("i1118", 2025)
    allowed_fields = {frozenset(ROOT_FIELDS),
                      frozenset(ROOT_FIELDS | {"schedule_h_assets"}),
                      frozenset(ROOT_FIELDS | {"schedule_h_part_iii"}),
                      frozenset(ROOT_FIELDS | {"schedule_h_assets", "schedule_h_part_iii"})}
    if (type(data) is not dict or frozenset(data) not in allowed_fields
            or data["tax_year"] != 2025 or data["reviewed"] is not True):
        raise refuse('Form 1118', 'n/a', "Review the complete 2025 Form 1118 Schedule A and Schedule B input set.", "Review the complete 2025 Form 1118 Schedule A and Schedule B input set.")
    schedule_a = form1118_schedule_a.compute(data["schedule_a_rows"])
    schedule_h_assets = None
    schedule_h_part_iii = None
    if "schedule_h_assets" in data:
        schedule_h_assets = form1118_schedule_h_assets.compute(data["schedule_h_assets"])
    if "schedule_h_part_iii" in data:
        schedule_h_part_iii = form1118_schedule_h_part_iii.compute(
            data["schedule_h_part_iii"], statutory_categories=set(schedule_a["categories"]))
    schedule_h_categories = {code: ZERO for code in schedule_a["categories"]}
    if schedule_h_assets is not None:
        if set(schedule_h_assets["foreign_deductions_by_category"]) != set(schedule_h_categories):
            raise refuse('Form 1118', 'n/a', "Form 1118 Schedule H Part II categories must match Schedule A categories.", "Form 1118 Schedule H Part II categories must match Schedule A categories.")
        for code, amount in schedule_h_assets["foreign_deductions_by_category"].items():
            schedule_h_categories[code] += amount
        for code, amount in schedule_h_assets["foreign_direct_interest_by_category"].items():
            category_total = schedule_a["categories"][code]
            category_total["line13k"] += amount
            category_total["line16"] += amount
            category_total["line17"] -= amount
    if schedule_h_part_iii is not None:
        for code, amount in schedule_h_part_iii["foreign_deductions_by_category"].items():
            schedule_h_categories[code] += amount
    if schedule_h_assets is not None or schedule_h_part_iii is not None:
        for code, amount in schedule_h_categories.items():
            if schedule_a["categories"][code]["line14"] != amount:
                raise refuse('Form 1118', 'n/a', f"Form 1118 {code} Schedule A column 14 must match Schedule H Part II/III.", f"Form 1118 {code} Schedule A column 14 must match Schedule H Part II/III.")
    schedule_h_schedule_a = None
    if schedule_h_assets is not None or schedule_h_part_iii is not None:
        source_groups = (schedule_h_assets["groups"] if schedule_h_assets is not None else
                         [{"code": code, "source_id": data["schedule_h_part_iii"]["source_id"]}
                          for code in sorted(schedule_h_categories)] +
                         [{"code": "US", "source_id": data["schedule_h_part_iii"]["source_id"]}])
        schedule_h_schedule_a = {
            "foreign_deductions_by_category": schedule_h_categories,
            "foreign_direct_interest_by_category": (
                schedule_h_assets["foreign_direct_interest_by_category"] if schedule_h_assets is not None
                else {code: ZERO for code in schedule_h_categories}),
            "groups": source_groups,
        }
    us_tax = _amount("line 10 U.S. income tax", data["us_tax_liability"])
    boycott = _amount("Part III line 9 boycott reduction", data["boycott_reduction"])
    if data["boycott_reviewed"] is not True:
        raise refuse('Form 1118', 'n/a', "Review whether an international boycott reduction applies.", "Review whether an international boycott reduction applies.")
    _source_id(data["boycott_source_id"], "boycott review")
    if type(data["categories"]) is not list or not data["categories"]:
        raise refuse('Form 1118', 'n/a', "Enter at least one reviewed Form 1118 separate category.", "Enter at least one reviewed Form 1118 separate category.")

    categories, seen = [], set()
    for row in data["categories"]:
        if type(row) is not dict or set(row) != CATEGORY_FIELDS or row["reviewed"] is not True:
            raise refuse('Form 1118', 'n/a', "Each Form 1118 category must have all reviewed Schedule B amounts and source IDs.", "Each Form 1118 category must have all reviewed Schedule B amounts and source IDs.")
        code = row["code"]
        if type(code) is not str or code not in CATEGORIES:
            raise refuse('Form 1118', 'n/a', "This HOA Form 1118 path supports PAS, GEN, and FB categories only.", "This HOA Form 1118 path supports PAS, GEN, and FB categories only.")
        if code in seen:
            raise refuse('Form 1118', 'n/a', "Combine income and tax workpapers for each Form 1118 category.", "Combine income and tax workpapers for each Form 1118 category.")
        seen.add(code)
        _source_id(row["source_id"], f"{code} category workpaper")
        if type(row["schedule_j_required"]) is not bool:
            raise refuse('Form 1118', 'n/a', "Review whether Schedule J adjustments apply to this category.", "Review whether Schedule J adjustments apply to this category.")
        if row["schedule_j_required"]:
            raise refuse('Form 1118', 'n/a', "Schedule J loss, recapture, or recharacterization adjustments are not computed here.", "Schedule J loss, recapture, or recharacterization adjustments are not computed here.")

        foreign_income = _amount("Schedule A line 17", row["schedule_a_line17"])
        source_total = schedule_a["categories"].get(code, {}).get("line17")
        if source_total != foreign_income:
            raise refuse('Form 1118', '17', f"Form 1118 {code} Schedule A line 17 must match the Schedule B input.", f"Form 1118 {code} Schedule A line 17 must match the Schedule B input.")
        worldwide = _amount("line 8a taxable income", row["worldwide_taxable_income"])
        adjustment_label = "line 8b adjustment"
        if schedule_h_assets is not None:
            adjustment_label = "other line 8b adjustment excluding the Schedule H section 245A amount"
        adjustment = _amount(adjustment_label, row["line8b_adjustment"], signed=True)
        if schedule_h_assets is not None:
            adjustment += schedule_h_assets["schedule_b_line8b_adjustment"]
        if schedule_h_part_iii is not None:
            adjustment += schedule_h_part_iii["schedule_b_line8b_adjustment"]
        worldwide_net = worldwide - adjustment
        if worldwide_net <= ZERO:
            raise refuse('Form 1118', '8c', "Form 1118 line 8c adjusted worldwide taxable income must be positive.", "Form 1118 line 8c adjusted worldwide taxable income must be positive.")
        if foreign_income < ZERO:
            raise refuse('Form 1118', 'n/a', "A foreign loss requires Schedule J limitation and loss-account treatment.", "A foreign loss requires Schedule J limitation and loss-account treatment.")

        paid = _amount("line 1a taxes paid or accrued", row["taxes_paid_accrued"])
        suspended = _amount("line 1b suspended taxes", row["taxes_suspended_909"])
        deemed = _amount("line 2 taxes deemed paid", row["taxes_deemed_paid"])
        reductions = _amount("line 3 Schedule G reductions", row["schedule_g_reductions"])
        reclass = _amount("line 4 high-tax reclassification", row["high_tax_reclass"], signed=True)
        carry = _amount("line 5 carryovers and carrybacks", row["carrybacks_carryovers"])
        increase = _amount("line 12 section 960(c) increase", row["limitation_increase_960c"])

        fraction = min(Decimal("1"), _round_ratio(foreign_income, worldwide_net))
        line11 = (fraction * us_tax).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        current_taxes = paid + suspended + deemed - reductions + reclass
        if current_taxes < ZERO:
            raise refuse('Form 1118', 'n/a', "Form 1118 current-year foreign taxes cannot be negative.", "Form 1118 current-year foreign taxes cannot be negative.")
        carry_schedule = form1118_schedule_k.compute(
            row["schedule_k"], current_year_foreign_taxes=current_taxes, line11_limitation=line11)
        if carry != carry_schedule["schedule_b_line5"]:
            raise refuse('Form 1118', '5', "Form 1118 Schedule B line 5 must match Schedule K carryover use.", "Form 1118 Schedule B line 5 must match Schedule K carryover use.")
        total_taxes = current_taxes + carry
        line13 = line11 + increase
        line14 = min(total_taxes, line13)
        categories.append({
            "code": code, "line1a": paid, "line1b": suspended, "line2": deemed,
            "line3": reductions, "line4": reclass, "line5": carry, "line6": total_taxes,
            "line7": foreign_income, "line8a": worldwide, "line8b": adjustment,
            "line8c": worldwide_net, "line9": fraction, "line10": us_tax,
            "line11": line11, "line12": increase, "line13": line13, "line14": line14,
            "source_id": row["source_id"], "schedule_k": carry_schedule,
        })

    if set(schedule_a["categories"]) != seen:
        raise refuse('Form 1118', 'n/a', "Form 1118 Schedule A categories must exactly match the Schedule B categories.", "Form 1118 Schedule A categories must exactly match the Schedule B categories.")

    part3_7 = sum((row["line14"] for row in categories), ZERO)
    part3_8 = min(us_tax, part3_7)
    if boycott > part3_8:
        raise refuse('Form 1118', 'n/a', "Form 1118 Part III boycott reduction cannot exceed the available credit.", "Form 1118 Part III boycott reduction cannot exceed the available credit.")
    part3_10 = part3_8 - boycott
    return {
        "tax_year": 2025, "categories": categories, "part_iii_line7": part3_7,
        "part_iii_line8": part3_8, "part_iii_line9": boycott,
        "part_iii_line10": part3_10, "source_ids": [row["source_id"] for row in categories],
        "schedule_a": schedule_a,
        "schedule_h_assets": schedule_h_assets,
        "schedule_h_part_iii": schedule_h_part_iii,
        "schedule_h_schedule_a": schedule_h_schedule_a,
        "sources": ["f1118--2025.pdf pp. 2-3", "i1118--2025.pdf pp. 13-15"],
        "limitations": ["Schedules C-I, H, J, and L remain separate reviewed workpapers.",
                        "Only PAS, GEN, and FB categories are supported.",
                        "Schedule K carryovers are computed; carryback of current-year excess and section 905(c) carryover adjustments require reviewed inputs."],
    }
