"""2025 Form 1118 Schedule H Part III reviewed deduction allocations.

Supports product/service damages under 26 CFR 1.861-8(e)(5)(ii), and reviewed
officer compensation apportioned with a reasonable gross-income method under
26 CFR 1.861-8(b)(3). Other Part III deductions remain separate.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .money import money
from .source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")
CATEGORIES = {"PAS", "GEN", "FB"}
ROOT_FIELDS = {"tax_year", "reviewed", "statutory_categories", "claims", "source_id"}
CLAIM_FIELDS = {"claim_id", "claim_type", "income_class", "expense", "gross_income_by_group",
                "source_id", "gross_income_source_id", "reviewed"}
OFFICER_FIELDS = CLAIM_FIELDS | {"section_245a_gross_income_by_group",
                                "reasonable_method_reviewed"}


def _amount(value, label):
    try:
        result = money(str(value))
    except (TypeError, ValueError):
        raise refuse('Form 1118', 'n/a', f"Schedule H Part III {label} must be a dollar amount.", f"Schedule H Part III {label} must be a dollar amount.") from None
    if result < ZERO:
        raise refuse('Form 1118', 'n/a', f"Schedule H Part III {label} cannot be negative.", f"Schedule H Part III {label} cannot be negative.")
    return result


def _source(value, label):
    if (type(value) is not str or not value.strip() or value != value.strip()
            or len(value) > 160 or not value.isascii() or not value.isprintable()):
        raise refuse('Form 1118', 'n/a', f"Schedule H Part III {label} needs a stable reviewed source ID.", f"Schedule H Part III {label} needs a stable reviewed source ID.")


def _allocate(total, groups, basis_key):
    denominator = sum((row[basis_key] for row in groups), ZERO)
    if total and denominator <= ZERO:
        raise refuse('Form 1118', 'n/a', "Schedule H Part III cannot apportion damages without related gross income.", "Schedule H Part III cannot apportion damages without related gross income.")
    allocations = {row["code"]: ZERO for row in groups}
    if not total:
        return allocations
    positive = [row for row in groups if row[basis_key] > ZERO]
    allocated = ZERO
    with localcontext() as context:
        context.prec = 40
        for row in positive[:-1]:
            amount = (total * row[basis_key] / denominator).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            allocations[row["code"]] = amount
            allocated += amount
    allocations[positive[-1]["code"]] = total - allocated
    return allocations


def compute(data, *, statutory_categories):
    """Apportion product/service damages by relevant-class gross income."""
    require_verified("f1118", 2025)
    require_verified("i1118", 2025)
    if (type(data) is not dict or set(data) != ROOT_FIELDS
            or data["tax_year"] != 2025 or data["reviewed"] is not True):
        raise refuse('Form 1118', 'n/a', "Review the complete 2025 Schedule H Part III workpaper.", "Review the complete 2025 Schedule H Part III workpaper.")
    _source(data["source_id"], "workpaper")
    if (type(statutory_categories) is not set or not statutory_categories
            or not statutory_categories <= CATEGORIES):
        raise refuse('Form 1118', 'n/a', "Schedule H Part III needs supported PAS, GEN, or FB categories.", "Schedule H Part III needs supported PAS, GEN, or FB categories.")
    if (type(data["statutory_categories"]) is not list
            or set(data["statutory_categories"]) != statutory_categories
            or len(data["statutory_categories"]) != len(statutory_categories)):
        raise refuse('Form 1118', 'n/a', "Schedule H Part III categories must match Schedule A categories.", "Schedule H Part III categories must match Schedule A categories.")
    if type(data["claims"]) is not list or not data["claims"]:
        raise refuse('Form 1118', 'n/a', "Enter at least one reviewed Schedule H Part III deduction allocation.", "Enter at least one reviewed Schedule H Part III deduction allocation.")

    group_codes = statutory_categories | {"US"}
    claims, seen = [], set()
    category_totals = {code: ZERO for code in statutory_categories}
    residual_total = ZERO
    section_245a = ZERO
    column_totals = {column: ZERO for column in ("officers_compensation", "product_liability_damages")}
    group_245a = {code: ZERO for code in group_codes}
    group_columns = {code: {"officers_compensation": ZERO,
                            "product_liability_damages": ZERO} for code in group_codes}
    for item in data["claims"]:
        if type(item) is not dict or item.get("reviewed") is not True:
            raise refuse('Form 1118', 'n/a', "Each Schedule H Part III deduction needs reviewed class and source detail.", "Each Schedule H Part III deduction needs reviewed class and source detail.")
        claim_type = item.get("claim_type")
        if claim_type not in {"product_service_sales", "officers_compensation"}:
            raise refuse('Form 1118', 'n/a', "Schedule H Part III supports reviewed product/service damages or officer compensation.", "Schedule H Part III supports reviewed product/service damages or officer compensation.")
        expected_fields = OFFICER_FIELDS if claim_type == "officers_compensation" else CLAIM_FIELDS
        if set(item) != expected_fields:
            raise refuse('Form 1118', 'n/a', "Schedule H Part III deduction fields do not match the selected deduction class.", "Schedule H Part III deduction fields do not match the selected deduction class.")
        claim_id = item["claim_id"]
        if (type(claim_id) is not str or not claim_id.strip() or claim_id != claim_id.strip()
                or len(claim_id) > 80 or claim_id in seen):
            raise refuse('Form 1118', 'n/a', "Schedule H Part III claim IDs must be stable and unique.", "Schedule H Part III claim IDs must be stable and unique.")
        seen.add(claim_id)
        if (type(item["income_class"]) is not str or not item["income_class"].strip()
                or len(item["income_class"]) > 160 or not item["income_class"].isprintable()):
            raise refuse('Form 1118', 'n/a', "Identify the gross-income class or reviewed officer compensation method.", "Identify the gross-income class or reviewed officer compensation method.")
        _source(item["source_id"], f"{claim_id} deduction")
        _source(item["gross_income_source_id"], f"{claim_id} gross-income support")
        expense = _amount(item["expense"], f"{claim_id} deduction")
        raw_income = item["gross_income_by_group"]
        if type(raw_income) is not dict or set(raw_income) != group_codes:
            raise refuse('Form 1118', 'n/a', "Each deduction needs reviewed gross income for every statutory and residual group.", "Each deduction needs reviewed gross income for every statutory and residual group.")
        groups = [{"code": code,
                   "gross_income": _amount(raw_income[code], f"{claim_id} {code} class gross income")}
                  for code in sorted(group_codes)]
        allocations = _allocate(expense, groups, "gross_income")
        allocations_245a = {code: ZERO for code in group_codes}
        if claim_type == "officers_compensation":
            if item["reasonable_method_reviewed"] is not True:
                raise refuse('Form 1118', 'n/a', "Review that gross income is a reasonable officer-compensation apportionment method.", "Review that gross income is a reasonable officer-compensation apportionment method.")
            raw_245a = item["section_245a_gross_income_by_group"]
            if type(raw_245a) is not dict or set(raw_245a) != group_codes:
                raise refuse('Form 1118', 'n/a', "Officer compensation needs reviewed section 245A dividend income by grouping.", "Officer compensation needs reviewed section 245A dividend income by grouping.")
            for group in groups:
                code = group["code"]
                dividend_income = _amount(raw_245a[code], f"{claim_id} {code} section 245A dividend income")
                if dividend_income > group["gross_income"]:
                    raise refuse('Form 1118', 'n/a', "Section 245A dividend income cannot exceed its grouping's gross income.", "Section 245A dividend income cannot exceed its grouping's gross income.")
                if group["gross_income"]:
                    allocations_245a[code] = (allocations[code] * dividend_income / group["gross_income"]).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP)
        column = "officers_compensation" if claim_type == "officers_compensation" else "product_liability_damages"
        column_totals[column] += expense
        for code in group_codes:
            group_columns[code][column] += allocations[code] - allocations_245a[code]
        for code in statutory_categories:
            category_totals[code] += allocations[code] - allocations_245a[code]
        residual_total += allocations["US"] - allocations_245a["US"]
        section_245a += sum(allocations_245a.values(), ZERO)
        for code in group_codes:
            group_245a[code] += allocations_245a[code]
        claims.append({"claim_id": claim_id, "claim_type": claim_type,
                       "income_class": item["income_class"],
                       "expense": expense, "allocations_by_group": allocations,
                       "section_245a_allocations_by_group": allocations_245a,
                       "gross_income_by_group": {row["code"]: row["gross_income"] for row in groups},
                       "source_id": item["source_id"],
                       "gross_income_source_id": item["gross_income_source_id"]})

    total_expense = sum(column_totals.values(), ZERO)
    if sum(category_totals.values(), ZERO) + residual_total + section_245a != total_expense:
        raise refuse('Form 1118', 'n/a', "Schedule H Part III allocations must reconcile to total deductions.", "Schedule H Part III allocations must reconcile to total deductions.")
    group_totals = {code: sum((claim["allocations_by_group"][code]
                               - claim["section_245a_allocations_by_group"][code] for claim in claims), ZERO)
                    for code in group_codes}
    line1 = {"officers_compensation": column_totals["officers_compensation"],
             "product_liability_damages": column_totals["product_liability_damages"],
             "section_245a_deductions": section_245a, "total_deductions": total_expense}
    group_lines = {code: {"section_245a": group_245a[code],
                          "other_officers_compensation": group_columns[code]["officers_compensation"],
                          "other_product_liability_damages": group_columns[code]["product_liability_damages"],
                          "other": group_totals[code], "other_total": group_totals[code],
                          "total": group_245a[code] + group_totals[code]}
                   for code in sorted(group_codes)}
    return {
        "tax_year": 2025, "claims": claims,
        "foreign_deductions_by_category": category_totals,
        "deductions_by_group": group_totals,
        "section_245a_deductions": section_245a,
        "schedule_b_line8b_adjustment": -section_245a,
        "form_lines": {"1": line1, "2": group_lines,
                       "3_section_245a": section_245a},
        "source_id": data["source_id"],
        "sources": ["i1118--2025.pdf p. 30", "26 CFR 1.861-8(e)(5)(ii) (2025)",
                    "26 CFR 1.861-8(b)(3) and 1.861-8T(c)(1) (2025)"],
        "limitations": ["Officer compensation uses the explicitly reviewed reasonable gross-income method; alternate factual allocation methods and other Part III deduction classes are not computed."],
    }
