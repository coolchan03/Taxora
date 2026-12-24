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

ZERO = Decimal("0.00")
CATEGORIES = {"PAS", "GEN", "FB", "951A"}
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
        raise ValueError(f"Form 1118 {name} must be a decimal dollar amount.") from None
    if not signed and result < ZERO:
        raise ValueError(f"Form 1118 {name} cannot be negative.")
    return result


def _source_id(value, label):
    if (type(value) is not str or not value or value != value.strip() or len(value) > 160
            or not value.isprintable() or "|" in value):
        raise ValueError(f"Form 1118 {label} needs a stable reviewed source ID.")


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
    sj_input = data.get("schedule_j") if type(data) is dict else None
    if type(data) is dict and "schedule_j" in data:
        data = {k: v for k, v in data.items() if k != "schedule_j"}
    if (type(data) is not dict or frozenset(data) not in allowed_fields
            or data["tax_year"] != 2025 or data["reviewed"] is not True):
        raise ValueError("Review the complete 2025 Form 1118 Schedule A and Schedule B input set.")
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
            raise ValueError("Form 1118 Schedule H Part II categories must match Schedule A categories.")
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
                raise ValueError(f"Form 1118 {code} Schedule A column 14 must match Schedule H Part II/III.")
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
    sched_j = None
    if sj_input is not None:
        # Schedule J (Form 1118) Part I line 11 is each category's numerator on Schedule B Part II line 7;
        # its line 1 is the category's Schedule A total and column (vi) comes from line 8c.
        from taxora.form1118_schedule_j import schedule_j
        if type(sj_input) is not dict or "line1" in sj_input or "line8c" not in sj_input:
            raise ValueError("Form 1118 schedule_j takes line8c and the Schedule J balances; line 1 comes from "
                             "Schedule A.")
        sched_j = schedule_j(line1={code: f"{v['line17']:.2f}" for code, v in schedule_a["categories"].items()},
                             reviewed=True, **sj_input)
    boycott = _amount("Part III line 9 boycott reduction", data["boycott_reduction"])
    if data["boycott_reviewed"] is not True:
        raise ValueError("Review whether an international boycott reduction applies.")
    _source_id(data["boycott_source_id"], "boycott review")
    if type(data["categories"]) is not list or not data["categories"]:
        raise ValueError("Enter at least one reviewed Form 1118 separate category.")

    categories, seen = [], set()
    for row in data["categories"]:
        if type(row) is not dict or set(row) - {"schedule_c", "schedule_d", "schedule_e", "schedule_g", "schedule_i"} != CATEGORY_FIELDS or row["reviewed"] is not True:
            raise ValueError("Each Form 1118 category must have all reviewed Schedule B amounts and source IDs.")
        code = row["code"]
        if type(code) is not str or code not in CATEGORIES:
            raise ValueError("This Form 1118 path supports PAS, GEN, FB and 951A categories only (PAS, GEN, and FB plus 951A).")
        if code in seen:
            raise ValueError("Combine income and tax workpapers for each Form 1118 category.")
        seen.add(code)
        _source_id(row["source_id"], f"{code} category workpaper")
        if type(row["schedule_j_required"]) is not bool:
            raise ValueError("Review whether Schedule J adjustments apply to this category.")
        if row["schedule_j_required"] and sched_j is None:
            raise ValueError("Schedule J adjustments apply to this category; give schedule_j (taxora.form1118_schedule_j).")

        foreign_income = _amount("Schedule A line 17", row["schedule_a_line17"], signed=sched_j is not None)
        source_total = schedule_a["categories"].get(code, {}).get("line17")
        if source_total != foreign_income:
            raise ValueError(f"Form 1118 {code} Schedule A line 17 must match the Schedule B input.")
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
            raise ValueError("Form 1118 line 8c adjusted worldwide taxable income must be positive.")
        if sched_j is not None:
            if worldwide_net != _amount("Schedule J line 8c", sj_input["line8c"], signed=True):
                raise ValueError(f"Form 1118 {code} line 8c must equal the line 8c given to Schedule J.")
            foreign_income = sched_j["11"][code]  # Schedule B Part II line 7
        if foreign_income < ZERO:
            raise ValueError("A foreign loss requires Schedule J limitation and loss-account treatment.")

        paid = _amount("line 1a taxes paid or accrued", row["taxes_paid_accrued"])
        suspended = _amount("line 1b suspended taxes", row["taxes_suspended_909"])
        deemed = _amount("line 2 taxes deemed paid", row["taxes_deemed_paid"])
        from taxora.form1118_deemed_paid import schedule_c, schedule_e, schedule_g
        sched_e = schedule_e(**row["schedule_e"]) if "schedule_e" in row else None
        if "schedule_c" in row or sched_e is not None:
            # f1118 Schedules C and E Part I: the Schedule C column 10 and Schedule E column 11 amounts go in
            # Schedule B, Part I, column 3 (taxes deemed paid).
            want = (schedule_c(row["schedule_c"])["total"] if "schedule_c" in row else ZERO) + (
                sched_e["totals"]["11"] if sched_e else ZERO)
            if want != deemed:
                raise ValueError(f"Form 1118 {code} taxes deemed paid ({deemed}) must equal Schedule C column 10 plus "
                                 f"Schedule E column 11 ({want}).")
        if "schedule_d" in row:
            # f1118 Schedule D Part II column 4 goes on the "951A" line of Schedule B, Part I, column 3.
            from taxora.form1118_deemed_paid import schedule_d
            if code != "951A" or "schedule_c" in row or "schedule_e" in row:
                raise ValueError("Form 1118 Schedule D goes with the 951A category alone.")
            if schedule_d(**row["schedule_d"])["part2"]["4"] != deemed:
                raise ValueError(f"Form 1118 951A taxes deemed paid must equal Schedule D Part II column 4.")
        if "schedule_g" in row:
            sched_g = schedule_g(row["schedule_g"], schedule_e_result=sched_e)
            if sched_g["total"] != _amount("line 3 Schedule G reductions", row["schedule_g_reductions"]):
                raise ValueError(f"Form 1118 {code} Schedule G total ({sched_g['total']}) must equal Schedule B Part II "
                                 "line 3.")
        sched_i = None
        if "schedule_i" in row:
            from taxora.form1118_schedule_i import schedule_i
            if "schedule_g" not in row:
                raise ValueError(f"Form 1118 {code}: Schedule I's reduction goes on Schedule G line B, so give "
                                 "schedule_g too.")
            sched_i = schedule_i(**row["schedule_i"], reviewed=True)
            if _amount("Schedule G line B", row["schedule_g"].get("B", "0")) != sched_i["to_schedule_g_line_b"]:
                raise ValueError(f"Form 1118 {code} Schedule G line B must equal Schedule I Part II line 4 "
                                 f"({sched_i['to_schedule_g_line_b']}).")
        reductions = _amount("line 3 Schedule G reductions", row["schedule_g_reductions"])
        reclass = _amount("line 4 high-tax reclassification", row["high_tax_reclass"], signed=True)
        carry = _amount("line 5 carryovers and carrybacks", row["carrybacks_carryovers"])
        increase = _amount("line 12 section 960(c) increase", row["limitation_increase_960c"])

        fraction = min(Decimal("1"), _round_ratio(foreign_income, worldwide_net))
        line11 = (fraction * us_tax).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        current_taxes = paid + suspended + deemed - reductions + reclass
        if current_taxes < ZERO:
            raise ValueError("Form 1118 current-year foreign taxes cannot be negative.")
        if code == "951A":
            # Section 904(c): no carryback or carryover of taxes for the section 951A category, so no Schedule K.
            if row["schedule_k"] is not None or carry:
                raise ValueError("Form 1118 951A category: excess taxes aren't carried back or over (section 904(c)); "
                                 "give schedule_k None and line 5 as 0.")
            carry_schedule = None
        oil_gas_carry = sched_i["to_schedule_b_line5"] if sched_i is not None else ZERO
        if code == "951A" and oil_gas_carry:
            raise ValueError("Form 1118 951A category: no carryover goes on line 5 (section 904(c)).")
        if code != "951A":
            # Schedule I Part III line 2: section 907(f) applies before section 904(c), so the oil and gas
            # carryover takes the room under line 11 first and Schedule K uses what is left.
            oil_gas_used = min(oil_gas_carry, max(line11 - current_taxes, ZERO))
            carry_schedule = form1118_schedule_k.compute(
                row["schedule_k"], current_year_foreign_taxes=current_taxes + oil_gas_used,
                line11_limitation=line11)
        # i1118 Schedule B line 5: "the sum of any carryover of foreign taxes (from Schedule K, line 3, column
        # (xiv), and from Schedule I, Part III, line 3)"; line 14 then caps the total at the limitation.
        if carry_schedule is not None and carry != carry_schedule["line3_total"] + oil_gas_carry:
            raise ValueError("Form 1118 Schedule B line 5 must equal Schedule K line 3 column (xiv) plus Schedule I "
                             "Part III line 3.")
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
        raise ValueError("Form 1118 Schedule A categories must exactly match the Schedule B categories.")

    part3_7 = sum((row["line14"] for row in categories), ZERO)
    part3_8 = min(us_tax, part3_7)
    if boycott > part3_8:
        raise ValueError("Form 1118 Part III boycott reduction cannot exceed the available credit.")
    part3_10 = part3_8 - boycott
    return {
        "tax_year": 2025, "categories": categories, "part_iii_line7": part3_7,
        "part_iii_line8": part3_8, "part_iii_line9": boycott,
        "part_iii_line10": part3_10, "source_ids": [row["source_id"] for row in categories],
        "schedule_a": schedule_a, "schedule_j": sched_j,
        "schedule_h_assets": schedule_h_assets,
        "schedule_h_part_iii": schedule_h_part_iii,
        "schedule_h_schedule_a": schedule_h_schedule_a,
        "sources": ["f1118--2025.pdf pp. 2-3", "i1118--2025.pdf pp. 13-15"],
        "limitations": ["Schedules C-I, H, J, and L remain separate reviewed workpapers.",
                        "PAS, GEN, FB and 951A categories are supported.",
                        "Schedule K carryovers are computed; carryback of current-year excess and section 905(c) carryover adjustments require reviewed inputs."],
    }
