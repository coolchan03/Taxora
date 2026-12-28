"""2025 Form 1118 Schedule H Part II asset-based deduction apportionment.

Computes fungible financial and nonfinancial interest, line 1b related-party
interest, and columns (c)-(e). Direct-income allocation for line 1c remains
unsupported and is refused.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .money import money
from .source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")
CATEGORIES = {"PAS", "GEN", "FB"}
GROUP_FIELDS = {"code", "assets_nonfinancial_245a", "assets_nonfinancial_other",
                "assets_financial_245a", "assets_financial_other",
                "assets_nonfinancial_related_party_245a", "assets_nonfinancial_related_party_other",
                "assets_nonfinancial_specific_245a", "assets_nonfinancial_specific_other",
                "assets_financial_related_party_245a", "assets_financial_related_party_other",
                "assets_financial_specific_245a", "assets_financial_specific_other",
                "reviewed", "source_id"}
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
        raise refuse('Form 1118', 'n/a', f"Schedule H {label} must be a dollar amount.", f"Schedule H {label} must be a dollar amount.") from None
    if result < ZERO:
        raise refuse('Form 1118', 'n/a', f"Schedule H {label} cannot be negative.", f"Schedule H {label} cannot be negative.")
    return result


def _source(value, label):
    if (type(value) is not str or not value.strip() or value != value.strip()
            or len(value) > 160 or not value.isascii() or not value.isprintable()):
        raise refuse('Form 1118', 'n/a', f"Schedule H {label} needs a stable reviewed source ID.", f"Schedule H {label} needs a stable reviewed source ID.")


def _allocate(total, rows, basis, output):
    denominator = sum((row[basis] for row in rows), ZERO)
    if total and denominator <= ZERO:
        raise refuse('Form 1118', 'n/a', f"Schedule H cannot apportion {output} without positive assets.", f"Schedule H cannot apportion {output} without positive assets.")
    if not total:
        for row in rows:
            row[output] = ZERO
        return
    positive_rows = [row for row in rows if row[basis] > ZERO]
    allocated = ZERO
    with localcontext() as context:
        context.prec = 40
        for row in rows:
            row[output] = ZERO
        for row in positive_rows[:-1]:
            amount = (total * row[basis] / denominator).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            row[output] = amount
            allocated += amount
        positive_rows[-1][output] = total - allocated


def compute(data):
    """Compute Schedule H Part II interest and asset-based expense allocations."""
    require_verified("f1118", 2025)
    require_verified("i1118", 2025)
    if (type(data) is not dict or set(data) != ROOT_FIELDS
            or data["tax_year"] != 2025 or data["reviewed"] is not True):
        raise refuse('Form 1118', 'n/a', "Review the complete 2025 Form 1118 Schedule H Part II input set.", "Review the complete 2025 Form 1118 Schedule H Part II input set.")
    if (type(data["asset_value_method"]) is not str
            or data["asset_value_method"] not in {"tax_book", "alternative_tax_book"}):
        raise refuse('Form 1118', 'n/a', "Schedule H must identify the tax book or alternative tax book asset method.", "Schedule H must identify the tax book or alternative tax book asset method.")
    _source(data["source_id"], "workpaper")
    if type(data["groups"]) is not list or not data["groups"]:
        raise refuse('Form 1118', 'n/a', "Schedule H requires reviewed assets for each statutory and residual grouping.", "Schedule H requires reviewed assets for each statutory and residual grouping.")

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
            raise refuse('Form 1118', 'n/a', "Every Schedule H grouping needs reviewed asset detail.", "Every Schedule H grouping needs reviewed asset detail.")
        code = item["code"]
        if type(code) is not str or code not in CATEGORIES | {"US"} or code in seen:
            raise refuse('Form 1118', 'n/a', "Schedule H grouping code must be unique PAS, GEN, FB, or US residual.", "Schedule H grouping code must be unique PAS, GEN, FB, or US residual.")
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
        for kind in ("nonfinancial", "financial"):
            for purpose in ("related_party", "specific"):
                for asset_type in ("245a", "other"):
                    key = f"assets_{kind}_{purpose}_{asset_type}"
                    group[key] = _amount(item[key], f"{code} {key.replace('_', ' ')}")
        if code == "FB" and (group["assets_245a"] or any(
                group[f"assets_{kind}_{purpose}_245a"]
                for kind in ("nonfinancial", "financial")
                for purpose in ("related_party", "specific"))):
            raise refuse('Form 1118', 'n/a', "Foreign branch grouping cannot include section 245A dividend assets.", "Foreign branch grouping cannot include section 245A dividend assets.")
        groups.append(group)
    if "US" not in seen:
        raise refuse('Form 1118', 'n/a', "Schedule H must include the U.S. source residual grouping.", "Schedule H must include the U.S. source residual grouping.")

    for kind in ("nonfinancial", "financial"):
        denominator = (totals[f"{kind}_asset_total"]
                       - totals[f"{kind}_related_party_assets"]
                       - totals[f"{kind}_specific_assets"]
                       - totals[f"{kind}_excluded_assets"])
        if denominator < ZERO:
            raise refuse('Form 1118', 'n/a', f"Schedule H {kind} assets excluded from apportionment exceed total assets.", f"Schedule H {kind} assets excluded from apportionment exceed total assets.")
        grouped = sum((group[f"assets_{kind}"] for group in groups), ZERO)
        if grouped != denominator:
            raise refuse('Form 1118', '2', f"Schedule H {kind} grouping assets must reconcile to line 2 assets.", f"Schedule H {kind} grouping assets must reconcile to line 2 assets.")

        for purpose in ("related_party", "specific"):
            asset_total = totals[f"{kind}_{purpose}_assets"]
            group_asset_total = sum((group[f"assets_{kind}_{purpose}_{asset_type}"]
                                     for group in groups for asset_type in ("245a", "other")), ZERO)
            if group_asset_total != asset_total:
                raise refuse('Form 1118', '1', f"Schedule H {kind} {purpose.replace('_', ' ')} assets must reconcile to line 1.", f"Schedule H {kind} {purpose.replace('_', ' ')} assets must reconcile to line 1.")
            expense = totals[f"interest_{kind}_{purpose}"]
            if purpose == "specific" and expense:
                raise refuse('Form 1118', '1c', "Schedule H line 1c interest needs its direct-income allocation workpaper.", "Schedule H line 1c interest needs its direct-income allocation workpaper.")
            if expense and asset_total <= ZERO:
                raise refuse('Form 1118', 'n/a', f"Schedule H cannot allocate {kind} {purpose.replace('_', ' ')} interest without assets.", f"Schedule H cannot allocate {kind} {purpose.replace('_', ' ')} interest without assets.")
            if purpose == "related_party":
                cells = [{"group": group, "asset_type": asset_type,
                          "basis": group[f"assets_{kind}_{purpose}_{asset_type}"]}
                         for group in groups for asset_type in ("245a", "other")]
                _allocate(expense, cells, "basis", f"interest_{kind}_{purpose}")
                for cell in cells:
                    cell["group"][f"interest_{kind}_{purpose}_{cell['asset_type']}"] = cell[
                        f"interest_{kind}_{purpose}"]
        fungible_interest = (totals[f"interest_{kind}_total"]
                             - totals[f"interest_{kind}_related_party"]
                             - totals[f"interest_{kind}_specific"])
        if fungible_interest < ZERO:
            raise refuse('Form 1118', '1b', f"Schedule H {kind} line 1b and 1c interest cannot exceed line 1a interest.", f"Schedule H {kind} line 1b and 1c interest cannot exceed line 1a interest.")
        if fungible_interest and denominator <= ZERO:
            raise refuse('Form 1118', 'n/a', f"Schedule H cannot apportion {kind} interest without positive assets.", f"Schedule H cannot apportion {kind} interest without positive assets.")

        cells = []
        for group in groups:
            for asset_type in ("245a", "other"):
                cells.append({"group": group, "asset_type": asset_type,
                              "basis": group[f"assets_{kind}_{asset_type}"]})
        _allocate(fungible_interest, cells, "basis", "interest")
        for cell in cells:
            group = cell["group"]
            group[f"interest_{kind}_{cell['asset_type']}"] = cell["interest"]
        for group in groups:
            group[f"interest_{kind}"] = (group[f"interest_{kind}_245a"]
                                           + group[f"interest_{kind}_other"]
                                           + sum((group[f"interest_{kind}_related_party_{asset_type}"]
                                                  for asset_type in ("245a", "other")), ZERO))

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
        group["direct_interest_non245a"] = sum((group[f"interest_{kind}_related_party_other"]
                                                  for kind in ("nonfinancial", "financial")), ZERO)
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
        group["section_245a_deductions"] += sum((group[f"interest_{kind}_related_party_245a"]
                                                   for kind in ("nonfinancial", "financial")), ZERO)

    foreign = {group["code"]: group["other_non245a_deductions"]
               for group in groups if group["code"] in CATEGORIES}
    by_kind = {kind: sum((group[f"{kind}_other"] for group in groups
                          if group["code"] in CATEGORIES), ZERO)
               for kind in expense_kinds}
    by_kind.update({f"interest_{kind}": sum((group[f"interest_{kind}_other"] for group in groups
                                              if group["code"] in CATEGORIES), ZERO)
                    for kind in ("nonfinancial", "financial")})
    direct_interest = {group["code"]: group["direct_interest_non245a"]
                       for group in groups if group["code"] in CATEGORIES}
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
               "assets_financial": totals["financial_related_party_assets"],
               "interest_nonfinancial": totals["interest_nonfinancial_related_party"],
               "interest_financial": totals["interest_financial_related_party"]},
        "1c": {"assets_nonfinancial": totals["nonfinancial_specific_assets"],
               "assets_financial": totals["financial_specific_assets"],
               "interest_nonfinancial": totals["interest_nonfinancial_specific"],
               "interest_financial": totals["interest_financial_specific"]},
        "1d": {"assets_nonfinancial": totals["nonfinancial_excluded_assets"],
               "assets_financial": totals["financial_excluded_assets"]},
        "2": {"assets_nonfinancial": sum((g["assets_nonfinancial"] for g in groups), ZERO),
              "assets_financial": sum((g["assets_financial"] for g in groups), ZERO),
              "interest_nonfinancial": (totals["interest_nonfinancial_total"]
                                         - totals["interest_nonfinancial_related_party"]
                                         - totals["interest_nonfinancial_specific"]),
              "interest_financial": (totals["interest_financial_total"]
                                     - totals["interest_financial_related_party"]
                                     - totals["interest_financial_specific"]),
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
            "foreign_direct_interest_by_category": direct_interest,
            "foreign_deductions_by_type": by_kind,
            "form_lines": form_lines,
            "section_245a_deductions": section_245a,
            "schedule_b_line8b_adjustment": -section_245a,
            "source_id": data["source_id"],
            "sources": ["f1118--2025.pdf p. 11", "i1118--2025.pdf pp. 28-30"],
            "limitations": ["Schedule H line 1c interest direct-income allocations and Parts I and III are not computed."]}
