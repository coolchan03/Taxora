"""Compose reviewed 2025 Form 8990 core lines with pass-through schedules.

Printed-line formulas are from the pinned Form 8990 (Rev. 12-2025), SHA-256
60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5, and its
December 2025 instructions, SHA-256 001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3.
K-1 and prior-year source amounts remain explicit reviewed inputs; Forms 1065/1120-S
do not feed this module automatically.
"""
from decimal import Decimal

from taxora.business_interest_8990 import form8990, Form8990Error
from taxora.business_interest_8990_part2 import part2_partnership
from taxora.business_interest_8990_schedules import schedule_a, schedule_b, part3_s_corp
from taxora.business_interest_8990_carryforward import roll_years, roll_partner_schedule_a


CORE_KEYS = {
    "current_bie", "carryforward", "taxable_income", "avg_gross_receipts", "bii",
    "floor_plan", "adjustments", "tax_shelter", "entity_type",
}
YEAR_KEYS = {"tax_year", "line1", "line3", "line4", "line29"}


def _json_amounts(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return [_json_amounts(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_amounts(item) for key, item in value.items()}
    return value


def compute_reviewed(inputs):
    if type(inputs) is not dict or set(inputs) != {"core", "schedule_a_rows", "schedule_b_rows"}:
        raise Form8990Error("Form 8990 inputs require core, Schedule A rows and Schedule B rows.")
    core = inputs["core"]
    if type(core) is not dict or set(core) != CORE_KEYS:
        raise Form8990Error("Form 8990 core inputs are incomplete or contain unknown fields.")
    if type(inputs["schedule_a_rows"]) is not list or type(inputs["schedule_b_rows"]) is not list:
        raise Form8990Error("Form 8990 Schedule A and Schedule B rows must be lists.")
    adjustments = core["adjustments"]
    if type(adjustments) is not dict or "14" in adjustments or "15" in adjustments:
        raise Form8990Error("Form 8990 lines 14 and 15 must come from the reviewed pass-through schedules.")
    # Decimal rates and monetary values must be evaluated under Taxora's fixed
    # arithmetic context, independent of process-global Decimal settings.
    from taxora.money import arithmetic_context
    from decimal import localcontext
    with localcontext(arithmetic_context()):
        return _compute_reviewed(inputs)


def compute_carryforward_reviewed(inputs):
    """Roll explicit, source-reviewed Form 8990 line 29 limits by tax year."""
    required = {"years", "entity_type", "opening_carryforward"}
    if type(inputs) is not dict or not required <= set(inputs) or set(inputs) - (required | {"partner_schedule_a"}):
        raise Form8990Error("Carryforward review requires years, entity_type, opening_carryforward and optional partner_schedule_a.")
    years = inputs["years"]
    if type(years) is not list or not years:
        raise Form8990Error("Form 8990 carryforward requires at least one reviewed tax year.")
    if inputs["entity_type"] not in ("nonpartnership", "partnership"):
        raise Form8990Error("Carryforward entity_type must be nonpartnership or partnership.")
    if type(inputs["opening_carryforward"]) is not str:
        raise Form8990Error("Opening carryforward must be a reviewed decimal string.")
    normalized, years_seen = [], []
    previous = None
    for row in years:
        if type(row) is not dict or set(row) != YEAR_KEYS:
            raise Form8990Error("Each year requires tax_year and reviewed Form 8990 lines 1, 3, 4 and 29.")
        year = row["tax_year"]
        if type(year) is not int or not 2010 <= year <= 2100 or (previous is not None and year != previous + 1):
            raise Form8990Error("Reviewed tax years must be consecutive integers from 2010 through 2100.")
        previous = year
        years_seen.append(year)
        normalized.append({key: row[key] for key in ("line1", "line3", "line4", "line29")})
    from taxora.money import localcontext, arithmetic_context
    with localcontext(arithmetic_context()):
        rolled = roll_years(normalized, entity_type=inputs["entity_type"],
                            opening_carryforward=inputs["opening_carryforward"])
    result = {"tax_years": years_seen, "entity_type": inputs["entity_type"],
            "years": _json_amounts(rolled), "carryforward_out": _json_amounts(rolled[-1]["carry_out"]),
            "source_evidence": [
                {"title": "IRS 2025 Form 8990, Rev. 12-2025", "path": "references/federal/irs/2025/f8990--2025.pdf",
                 "sha256": "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5"},
                {"title": "IRS Instructions for Form 8990, December 2025", "path": "references/federal/irs/2025/i8990--122025.pdf",
                 "sha256": "001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3"},
            ], "can_file": False}
    if "partner_schedule_a" in inputs:
        partner = inputs["partner_schedule_a"]
        if type(partner) is not dict or set(partner) != {"years", "opening_carryforwards"}:
            raise Form8990Error("partner_schedule_a requires years and opening_carryforwards.")
        try:
            partner_roll = roll_partner_schedule_a(
                partner["years"], opening_carryforwards=partner["opening_carryforwards"])
        except ValueError as exc:
            raise Form8990Error(f"Partner Schedule A carryforward: {exc}") from None
        result["partner_schedule_a"] = _json_amounts(partner_roll)
    return result


def _compute_reviewed(inputs):
    core = inputs["core"]
    adjustments = core["adjustments"]
    if type(inputs["schedule_a_rows"]) is not list or type(inputs["schedule_b_rows"]) is not list:
        raise Form8990Error("Form 8990 Schedule A and Schedule B rows must be lists.")

    a = schedule_a(inputs["schedule_a_rows"])
    b = schedule_b(inputs["schedule_b_rows"])
    a_totals = a["line44"]
    b_totals = b["line46"]
    adjusted = dict(adjustments)
    adjusted["14"] = f"{a_totals['f']:.2f}"
    adjusted["15"] = f"{b_totals['c']:.2f}"
    has_partner_ebie = any(row["c"] > 0 for row in a["rows"])

    result = form8990(
        current_bie=core["current_bie"], carryforward=core["carryforward"],
        taxable_income=core["taxable_income"], avg_gross_receipts=core["avg_gross_receipts"],
        bii=core["bii"], floor_plan=core["floor_plan"], adjustments=adjusted,
        partner_excess_bie=f"{a_totals['h']:.2f}", pass_through_bii=f"{a_totals['g'] + b_totals['d']:.2f}",
        tax_shelter=core["tax_shelter"],
        has_partner_excess_business_interest_expense=has_partner_ebie,
        entity_type=core["entity_type"],
    )
    result["lines"]["14"] = f"{a_totals['f']:.2f}"
    result["lines"]["15"] = f"{b_totals['c']:.2f}"
    result["schedule_a"] = a
    result["schedule_b"] = b
    if core["entity_type"] == "partnership":
        result["part_ii"] = part2_partnership(
            line1=result["lines"]["1"], line2=result["lines"]["2"],
            line3=result["lines"]["3"], line4=result["lines"]["4"],
            line5=result["lines"]["5"], line22=result["lines"]["22"],
            line25=result["lines"]["25"], line26=result["lines"]["26"],
            line31=result["lines"]["31"],
        )
    elif core["entity_type"] == "s_corporation":
        result["part_iii"] = part3_s_corp(
            line1=result["lines"]["1"], line2=result["lines"]["2"],
            line3=result["lines"]["3"], line4=result["lines"]["4"],
            line5=result["lines"]["5"], line22=result["lines"]["22"],
            line25=result["lines"]["25"], line26=result["lines"]["26"],
        )
    return _json_amounts(result)
