"""2025 Form 1118 Schedule H Part II asset-based deduction apportionment.

Computes fungible financial and nonfinancial interest plus columns (c)-(e).
Specific interest allocations under lines 1b and 1c remain unsupported.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .money import money
from .source_registry import require_verified

ZERO = Decimal("0.00")
CATEGORIES = {"PAS", "GEN", "FB"}
GROUP_FIELDS = {"code", "assets_nonfinancial_245a", "assets_nonfinancial_other",
                "assets_financial_245a", "assets_financial_other", "reviewed", "source_id"}
ROOT_FIELDS = {"tax_year", "reviewed", "asset_value_method", "nonfinancial_asset_total",
               "nonfinancial_related_party_assets", "nonfinancial_specific_assets",
               "nonfinancial_excluded_assets", "financial_asset_total",
               "financial_related_party_assets", "financial_specific_assets",
               "financial_excluded_assets", "interest_nonfinancial_total",
               "interest_nonfinancial_related_party", "interest_nonfinancial_specific",
               "interest_financial_total", "interest_financial_related_party",
               "interest_financial_specific", "stewardship_deductions",
               "industrial_investor_damages", "other_asset_based_deductions",
               "groups", "source_id"}


def _amount(value, label):
    try:
        result = money(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"Schedule H {label} must be a dollar amount.") from None
    if result < ZERO:
        raise ValueError(f"Schedule H {label} cannot be negative.")
    return result


def _source(value, label):
    if (type(value) is not str or not value.strip() or value != value.strip()
            or len(value) > 160 or not value.isascii() or not value.isprintable()):
        raise ValueError(f"Schedule H {label} needs a stable reviewed source ID.")


def _allocate(total, rows, basis, output):
    denominator = sum((row[basis] for row in rows), ZERO)
    if total and denominator <= ZERO:
        raise ValueError(f"Schedule H cannot apportion {output} without positive assets.")
    if not total:
        for row in rows:
            row[output] = ZERO
        return
    allocated = ZERO
    with localcontext() as context:
        context.prec = 40
        for row in rows[:-1]:
            amount = (total * row[basis] / denominator).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            row[output] = amount
            allocated += amount
    rows[-1][output] = total - allocated


def compute(data):
    """Compute Schedule H Part II columns (c), (d), and (e)."""
    require_verified("f1118", 2025)
    require_verified("i1118", 2025)
    if (type(data) is not dict or set(data) != ROOT_FIELDS
            or data["tax_year"] != 2025 or data["reviewed"] is not True):
        raise ValueError("Review the complete 2025 Form 1118 Schedule H Part II input set.")
    if (type(data["asset_value_method"]) is not str
            or data["asset_value_method"] not in {"tax_book", "alternative_tax_book"}):
        raise ValueError("Schedule H must identify the tax book or alternative tax book asset method.")
    _source(data["source_id"], "workpaper")
    if type(data["groups"]) is not list or not data["groups"]:
        raise ValueError("Schedule H requires reviewed assets for each statutory and residual grouping.")

    fields = ("nonfinancial_asset_total", "nonfinancial_related_party_assets",
              "nonfinancial_specific_assets", "nonfinancial_excluded_assets",
              "financial_asset_total", "financial_related_party_assets",
              "financial_specific_assets", "financial_excluded_assets",
              "interest_nonfinancial_total", "interest_nonfinancial_related_party",
              "interest_nonfinancial_specific", "interest_financial_total",
              "interest_financial_related_party", "interest_financial_specific",
              "stewardship_deductions", "industrial_investor_damages",
              "other_asset_based_deductions")
    totals = {key: _amount(data[key], key.replace("_", " ")) for key in fields}
    groups, seen = [], set()
    for item in data["groups"]:
        if (type(item) is not dict or set(item) != GROUP_FIELDS
                or item["reviewed"] is not True):
            raise ValueError("Every Schedule H grouping needs reviewed asset detail.")
        code = item["code"]
        if type(code) is not str or code not in CATEGORIES | {"US"} or code in seen:
            raise ValueError("Schedule H grouping code must be unique PAS, GEN, FB, or US residual.")
        seen.add(code)
        _source(item["source_id"], f"{code} grouping")
        group = {"code": code, "source_id": item["source_id"]}
        for field in ("assets_nonfinancial_245a", "assets_nonfinancial_other",
                      "assets_financial_245a", "assets_financial_other"):
            group[field] = _amount(item[field], f"{code} {field.replace('_', ' ')}")
        group["assets_nonfinancial"] = group["assets_nonfinancial_245a"] + group["assets_nonfinancial_other"]
        group["assets_financial"] = group["assets_financial_245a"] + group["assets_financial_other"]
        group["assets_245a"] = group["assets_nonfinancial_245a"] + group["assets_financial_245a"]
        group["assets_other"] = group["assets_nonfinancial_other"] + group["assets_financial_other"]
        group["assets_total"] = group["assets_245a"] + group["assets_other"]
        if code == "FB" and group["assets_245a"]:
            raise ValueError("Foreign branch grouping cannot include section 245A dividend assets.")
        groups.append(group)
    if "US" not in seen:
        raise ValueError("Schedule H must include the U.S. source residual grouping.")

    for kind in ("nonfinancial", "financial"):
        denominator = (totals[f"{kind}_asset_total"]
                       - totals[f"{kind}_related_party_assets"]
                       - totals[f"{kind}_specific_assets"]
                       - totals[f"{kind}_excluded_assets"])
        if denominator < ZERO:
            raise ValueError(f"Schedule H {kind} assets excluded from apportionment exceed total assets.")
        grouped = sum((group[f"assets_{kind}"] for group in groups), ZERO)
        if grouped != denominator:
            raise ValueError(f"Schedule H {kind} grouping assets must reconcile to line 2 assets.")

        direct_related = totals[f"interest_{kind}_related_party"]
        direct_specific = totals[f"interest_{kind}_specific"]
        if direct_related or direct_specific:
            raise ValueError("Schedule H interest deductions on lines 1b and 1c need the specific-allocation workpaper.")
        if totals[f"interest_{kind}_total"] and denominator <= ZERO:
            raise ValueError(f"Schedule H cannot apportion {kind} interest without positive assets.")

        cells = []
        for group in groups:
            for asset_type in ("245a", "other"):
                cells.append({"group": group, "asset_type": asset_type,
                              "basis": group[f"assets_{kind}_{asset_type}"]})
        _allocate(totals[f"interest_{kind}_total"], cells, "basis", "interest")
        for cell in cells:
            group = cell["group"]
            group[f"interest_{kind}_{cell['asset_type']}"] = cell["interest"]
        for group in groups:
            group[f"interest_{kind}"] = group[f"interest_{kind}_245a"] + group[f"interest_{kind}_other"]

    for source, output in (("stewardship_deductions", "stewardship"),
                           ("industrial_investor_damages", "industrial_investor_damages"),
                           ("other_asset_based_deductions", "other_asset_based")):
        _allocate(totals[source], groups, "assets_total", output)

    expense_kinds = ("stewardship", "industrial_investor_damages", "other_asset_based")
    for group in groups:
        group["section_245a_deductions"] = (group["interest_nonfinancial_245a"]
                                              + group["interest_financial_245a"])
        group["other_non245a_deductions"] = (group["interest_nonfinancial_other"]
                                              + group["interest_financial_other"])
        for kind in expense_kinds:
            allocated = group[kind]
            if group["assets_total"]:
                section_245a = (allocated * group["assets_245a"] / group["assets_total"]
                                ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                section_245a = ZERO
            group[f"{kind}_245a"] = section_245a
            group[f"{kind}_other"] = allocated - section_245a
            group["section_245a_deductions"] += section_245a
            group["other_non245a_deductions"] += group[f"{kind}_other"]

    foreign = {group["code"]: group["other_non245a_deductions"]
               for group in groups if group["code"] in CATEGORIES}
    by_kind = {kind: sum((group[f"{kind}_other"] for group in groups
                          if group["code"] in CATEGORIES), ZERO)
               for kind in expense_kinds}
    by_kind.update({f"interest_{kind}": sum((group[f"interest_{kind}_other"] for group in groups
                                              if group["code"] in CATEGORIES), ZERO)
                    for kind in ("nonfinancial", "financial")})
    section_245a = sum((group["section_245a_deductions"] for group in groups), ZERO)
    form_lines = {
        "1a": {"assets_nonfinancial": totals["nonfinancial_asset_total"],
               "assets_financial": totals["financial_asset_total"],
               "interest_nonfinancial": totals["interest_nonfinancial_total"],
               "interest_financial": totals["interest_financial_total"],
               "stewardship": totals["stewardship_deductions"],
               "industrial_investor_damages": totals["industrial_investor_damages"],
               "other_asset_based": totals["other_asset_based_deductions"]},
        "1b": {"assets_nonfinancial": totals["nonfinancial_related_party_assets"],
               "assets_financial": totals["financial_related_party_assets"]},
        "1c": {"assets_nonfinancial": totals["nonfinancial_specific_assets"],
               "assets_financial": totals["financial_specific_assets"]},
        "1d": {"assets_nonfinancial": totals["nonfinancial_excluded_assets"],
               "assets_financial": totals["financial_excluded_assets"]},
        "2": {"assets_nonfinancial": sum((g["assets_nonfinancial"] for g in groups), ZERO),
              "assets_financial": sum((g["assets_financial"] for g in groups), ZERO),
              "interest_nonfinancial": totals["interest_nonfinancial_total"],
              "interest_financial": totals["interest_financial_total"],
              "stewardship": totals["stewardship_deductions"],
              "industrial_investor_damages": totals["industrial_investor_damages"],
              "other_asset_based": totals["other_asset_based_deductions"]},
    }
    for line in form_lines.values():
        line["total_expenses"] = sum((line.get(key, ZERO) for key in (
            "interest_nonfinancial", "interest_financial", "stewardship",
            "industrial_investor_damages", "other_asset_based")), ZERO)
    return {"tax_year": 2025, "asset_value_method": data["asset_value_method"],
            "groups": groups, "foreign_deductions_by_category": foreign,
            "foreign_deductions_by_type": by_kind,
            "form_lines": form_lines,
            "section_245a_deductions": section_245a,
            "schedule_b_line8b_adjustment": -section_245a,
            "source_id": data["source_id"],
            "sources": ["f1118--2025.pdf p. 11", "i1118--2025.pdf pp. 28-30"],
            "limitations": ["Specific interest allocations on lines 1b and 1c and Schedule H Parts I and III are not computed."]}
