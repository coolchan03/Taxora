"""Form 8810 passive-credit tax limitation for a 2025 Form 1120-H.

Sources: 2025 Form 8810 Part II and line 7 computation, plus the 2025 Instructions
for Form 8810, Part II and Computation for Line 7. Entity-level passive income,
active income, and nonpassive-credit amounts are upstream workpaper inputs; this
module computes the printed line 7 limitation from those reviewed amounts.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re
from hashlib import sha256
from io import BytesIO
from copy import deepcopy
from pypdf import PdfReader, PdfWriter

from .money import arithmetic_context, money
from .source_registry import require_verified
from .reference_files import reference_path

from .diagnostics import refuse

FORM = "Form 8810"

ZERO = Decimal("0.00")
RATES = {"condominium": Decimal("0.30"), "residential": Decimal("0.30"), "timeshare": Decimal("0.32")}
WORKSHEET1_INCOME = ("gross_receipts", "schedule_d_gains", "form_4797_gains", "other_passive_income")
WORKSHEET1_DEDUCTIONS = (
    "cost_of_goods_sold", "officer_compensation", "salaries_and_wages", "repairs_and_maintenance",
    "bad_debts", "rents", "taxes_and_licenses", "interest", "depreciation", "depletion",
    "advertising", "other_deductions", "schedule_d_losses", "form_4797_losses")
CARRYFORWARD_SCHEMA = "taxora/hoa-form8810-loss-carryforward/1"
CREDIT_CARRYFORWARD_SCHEMA = "taxora/hoa-form8810-credit-carryforward/1"


def compute_worksheets(activities):
    """Compute 2025 Form 8810 Worksheets 1 and 2 by reviewed passive activity."""
    required = {"activity_id", "income", "deductions", "prior_unallowed_losses", "reviewed"}
    optional = {"prior_unallowed_loss_lines"}
    if type(activities) is not list or not activities:
        raise refuse('Form 8810', 'n/a', "Form 8810 Worksheets 1 and 2 need at least one reviewed passive activity.", 'Add at least one reviewed passive activity with its Worksheet 1 lines.')
    rows, seen = [], set()
    for entry in activities:
        if (type(entry) is not dict or set(entry) not in (required, required | optional)
                or entry["reviewed"] is not True
                or type(entry["activity_id"]) is not str or not entry["activity_id"].strip()
                or not entry["activity_id"].isprintable() or entry["activity_id"] in seen
                or type(entry["income"]) is not dict or set(entry["income"]) != set(WORKSHEET1_INCOME)
                or type(entry["deductions"]) is not dict
                or set(entry["deductions"]) != set(WORKSHEET1_DEDUCTIONS)):
            raise refuse('Form 8810', 'n/a', "Review each Form 8810 activity and provide all Worksheet 1 income and deduction lines.", 'Review each Form 8810 activity and provide all Worksheet 1 income and deduction lines.')
        seen.add(entry["activity_id"])
        income = {key: money(str(value)) for key, value in entry["income"].items()}
        deductions = {key: money(str(value)) for key, value in entry["deductions"].items()}
        prior = money(str(entry["prior_unallowed_losses"]))
        if min(*income.values(), *deductions.values(), prior) < ZERO:
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 1 amounts and prior losses cannot be negative.", 'Enter Form 8810 Worksheet 1 amounts and prior losses as zero or more.')
        prior_lines = None
        if "prior_unallowed_loss_lines" in entry:
            if (type(entry["prior_unallowed_loss_lines"]) is not dict
                    or set(entry["prior_unallowed_loss_lines"]) != set(WORKSHEET1_DEDUCTIONS)):
                raise refuse('Form 8810', 'n/a', "Form 8810 prior losses require separate reviewed amounts for every Worksheet 1 deduction/loss line.", 'Enter a reviewed prior loss amount for every Worksheet 1 deduction/loss line.')
            prior_lines = {key: money(str(value))
                           for key, value in entry["prior_unallowed_loss_lines"].items()}
            if min(prior_lines.values()) < ZERO or sum(prior_lines.values(), ZERO) != prior:
                raise refuse('Form 8810', 'n/a', "Form 8810 prior loss line details must be nonnegative and total the reviewed prior loss.", 'Enter Form 8810 prior loss line details as zero or more.')
        income_total = sum(income.values(), ZERO)
        deduction_total = sum(deductions.values(), ZERO)
        net = income_total - deduction_total - prior
        rows.append({"activity_id": entry["activity_id"], "income": income,
                     "deductions": deductions, "prior_unallowed_losses": prior,
                     "prior_unallowed_loss_lines": prior_lines,
                     "line1a": income_total, "line1b": deduction_total, "line1c": prior,
                     "overall_gain": max(net, ZERO), "overall_loss": max(-net, ZERO)})
    totals = {key: sum((row[key] for row in rows), ZERO) for key in ("line1a", "line1b", "line1c")}
    totals["line1d"] = totals["line1a"] - totals["line1b"] - totals["line1c"]
    return {"activities": rows, "totals": totals}


def allocate_loss_worksheets(worksheets, line3):
    """Compute 2025 Form 8810 Worksheets 3 and 4 from reviewed activity lines.

    Prior-year unallowed losses must be separated by the form line on which
    they originated. Current Form 1120 deductions are allocated within line 1;
    Schedule D/Form 8949 and Form 4797 unallowed losses are allocated as
    separate return-level net-loss classes, following the IRS worked example.
    """
    if type(worksheets) is not dict or type(worksheets.get("activities")) is not list:
        raise refuse('Form 8810', 'n/a', "Form 8810 Worksheets 3 and 4 require completed Worksheets 1 and 2.", 'Complete Worksheets 1 and 2 before you fill Worksheets 3 and 4.')
    signed_line3 = money(str(line3))
    rows = worksheets["activities"]
    for row in rows:
        if row["prior_unallowed_losses"] and row["prior_unallowed_loss_lines"] is None:
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheets 3 and 4 require prior suspended losses classified by return line.", 'Enter prior suspended losses for each return line (Schedule D, Form 4797, Form 1120).')
    activity_losses = {row["activity_id"]: row["overall_loss"] for row in rows if row["overall_loss"]}
    total_activity_loss = sum(activity_losses.values(), ZERO)
    unallowed_total = max(-signed_line3, ZERO)
    if unallowed_total > total_activity_loss:
        raise refuse('Form 8810', '3', "Form 8810 line 3 unallowed loss exceeds Worksheet 2 activity losses.", 'Reduce Form 8810 line 3 unallowed loss so it is not more than Worksheet 2 activity losses.')
    if unallowed_total and not total_activity_loss:
        raise refuse('Form 8810', '3', "Form 8810 line 3 has an unallowed loss but Worksheet 2 has no activity losses.", 'Enter the Worksheet 2 activity losses, or reduce the line 3 unallowed loss to zero.')

    def prorate(total, bases):
        positive = [(key, value) for key, value in bases.items() if value > ZERO]
        base_total = sum((value for _, value in positive), ZERO)
        if total > ZERO and (not base_total or total > base_total):
            raise refuse('Form 8810', 'n/a', "Form 8810 loss allocation exceeds the reviewed loss base.", 'Reduce Form 8810 loss allocation so it is not more than the reviewed loss base.')
        result = {key: ZERO for key in bases}
        if not total:
            return result
        assigned = ZERO
        with localcontext(arithmetic_context()):
            for key, base in positive[:-1]:
                share = (total * base / base_total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                share = min(share, base, total - assigned)
                result[key] = share
                assigned += share
        result[positive[-1][0]] = total - assigned
        return result

    worksheet3_allocations = prorate(unallowed_total, activity_losses)
    worksheet3 = []
    worksheet4 = []
    form1120_keys = tuple(key for key in WORKSHEET1_DEDUCTIONS
                          if key not in ("schedule_d_losses", "form_4797_losses"))
    form1120_lines = dict(zip(form1120_keys, (f"1{chr(97 + index)}" for index in range(len(form1120_keys)))))
    for row in rows:
        activity = row["activity_id"]
        loss = row["overall_loss"]
        if loss and unallowed_total:
            ratio = loss / total_activity_loss
            worksheet3.append({"activity_id": activity, "loss": loss, "ratio": ratio,
                               "unallowed": worksheet3_allocations[activity]})
        current = row["deductions"]
        prior = row["prior_unallowed_loss_lines"] or dict.fromkeys(WORKSHEET1_DEDUCTIONS, ZERO)
        form1120_deductions = {key: current[key] + prior[key] for key in form1120_keys}
        form1120_income = row["income"]["gross_receipts"] + row["income"]["other_passive_income"]
        form1120_net_loss = max(sum(form1120_deductions.values(), ZERO) - form1120_income, ZERO)
        schedule_d_losses = current["schedule_d_losses"] + prior["schedule_d_losses"]
        schedule_d_net_loss = max(schedule_d_losses - row["income"]["schedule_d_gains"], ZERO)
        form4797_losses = current["form_4797_losses"] + prior["form_4797_losses"]
        form4797_net_loss = max(form4797_losses - row["income"]["form_4797_gains"], ZERO)
        loss_classes = {"form1120": form1120_net_loss, "schedule_d": schedule_d_net_loss,
                        "form4797": form4797_net_loss}
        activity_unallowed = worksheet3_allocations.get(activity, ZERO)
        class_unallowed = prorate(activity_unallowed, loss_classes)
        form1120_parts = prorate(class_unallowed["form1120"], form1120_deductions)
        form1120_rows = []
        for key in form1120_keys:
            amount = form1120_deductions[key]
            ratio = amount / sum(form1120_deductions.values(), ZERO) if amount and sum(form1120_deductions.values(), ZERO) else ZERO
            withheld = form1120_parts[key]
            form1120_rows.append({"line": form1120_lines[key], "source": key, "amount": amount,
                                  "ratio": ratio, "unallowed": withheld, "allowed": amount - withheld})
        worksheet4.append({"activity_id": activity,
                            "form1120_deductions": form1120_rows,
                            "form1120_unallowed": class_unallowed["form1120"],
                            "schedule_d": {"amount": schedule_d_losses, "net_loss": schedule_d_net_loss,
                                           "unallowed": class_unallowed["schedule_d"],
                                           "allowed": schedule_d_losses - class_unallowed["schedule_d"]},
                            "form4797": {"amount": form4797_losses, "net_loss": form4797_net_loss,
                                         "unallowed": class_unallowed["form4797"],
                                         "allowed": form4797_losses - class_unallowed["form4797"]},
                            "unallowed_total": activity_unallowed})
    if sum((row["unallowed"] for row in worksheet3), ZERO) != unallowed_total:
        raise refuse('Form 8810', '3', "Form 8810 Worksheet 3 activity allocations do not reconcile to line 3.", 'Correct the entries so Worksheet 3 activity allocations reconcile to line 3.')
    if sum((row["unallowed_total"] for row in worksheet4), ZERO) != unallowed_total:
        raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 allocations do not reconcile to Worksheet 3.", 'Correct the entries so Worksheet 4 allocations reconcile to Worksheet 3.')
    return {"worksheet3": worksheet3, "worksheet3_unallowed_total": unallowed_total,
            "worksheet4": worksheet4}


def build_loss_carryforward_bundle(loss_worksheets, source_year=2025):
    """Create next-year suspended-loss balances by activity and Worksheet 1 line."""
    if (type(source_year) is not int or not 1987 <= source_year <= 9998
            or type(loss_worksheets) is not dict or type(loss_worksheets.get("worksheet4")) is not list):
        raise refuse('Form 8810', 'n/a', "Form 8810 carryforward needs a valid source year and completed Worksheet 4.", 'Enter a valid source year and completed Worksheet 4.')
    activities, seen = [], set()
    for row in loss_worksheets["worksheet4"]:
        if type(row) is not dict or type(row.get("activity_id")) is not str:
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 carryforward needs a reviewed activity ID.", 'Enter a reviewed activity ID.')
        activity_id = row["activity_id"]
        if not activity_id.strip() or not activity_id.isprintable() or activity_id in seen:
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward activity IDs must be unique and printable.", 'Give each item a different printable ID.')
        seen.add(activity_id)
        lines = dict.fromkeys(WORKSHEET1_DEDUCTIONS, ZERO)
        form1120_rows = row.get("form1120_deductions")
        if type(form1120_rows) is not list:
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 must include its Form 1120 deduction rows.", 'Add the Form 1120 deduction rows to Worksheet 4.')
        seen_lines = set()
        for deduction in form1120_rows:
            if type(deduction) is not dict or not {"source", "unallowed"}.issubset(deduction):
                raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 has an incomplete deduction row.", 'Complete every field of the Worksheet 4 deduction row.')
            source = deduction.get("source")
            if source not in lines or source in seen_lines or source in ("schedule_d_losses", "form_4797_losses"):
                raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 has an unsupported Form 1120 deduction line.", 'Use a Form 1120 deduction line that Worksheet 4 supports.')
            seen_lines.add(source)
            lines[source] = money(str(deduction["unallowed"]))
        schedule_d = row.get("schedule_d")
        form4797 = row.get("form4797")
        if (type(schedule_d) is not dict or "unallowed" not in schedule_d
                or type(form4797) is not dict or "unallowed" not in form4797):
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 4 is missing Schedule D or Form 4797 balances.", 'Enter Schedule D or Form 4797 balances.')
        lines["schedule_d_losses"] = money(str(schedule_d["unallowed"]))
        lines["form_4797_losses"] = money(str(form4797["unallowed"]))
        if min(lines.values()) < ZERO or sum(lines.values(), ZERO) != money(str(row["unallowed_total"])):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward line balances must reconcile to Worksheet 4.", 'Correct the entries so carryforward line balances reconcile to Worksheet 4.')
        total = sum(lines.values(), ZERO)
        activities.append({"activity_id": activity_id,
                           "prior_unallowed_losses": str(total),
                           "prior_unallowed_loss_lines": {key: str(value) for key, value in lines.items()},
                           "reviewed": True})
    activities.sort(key=lambda item: item["activity_id"])
    return {"schema": CARRYFORWARD_SCHEMA, "source_year": source_year,
            "target_year": source_year + 1, "activities": activities, "reviewed": True}


def apply_loss_carryforward_bundle(bundle, activities, tax_year):
    """Apply a prior-year loss-balance bundle to matching reviewed activity inputs."""
    required = {"schema", "source_year", "target_year", "activities", "reviewed"}
    if (type(bundle) is not dict or set(bundle) != required
            or bundle["schema"] != CARRYFORWARD_SCHEMA or bundle["reviewed"] is not True
            or type(bundle["source_year"]) is not int or not 1987 <= bundle["source_year"] <= 9998
            or type(bundle["target_year"]) is not int
            or bundle["target_year"] != bundle["source_year"] + 1
            or type(tax_year) is not int or isinstance(tax_year, bool)
            or bundle["target_year"] != tax_year or type(bundle["activities"]) is not list
            or type(activities) is not list):
        raise refuse('Form 8810', 'n/a', "Review the Form 8810 carryforward bundle and confirm it is for this tax year.", 'Review the Form 8810 carryforward bundle and confirm it is for this tax year.')
    updated = deepcopy(activities)
    by_id = {}
    for activity in updated:
        if type(activity) is not dict or type(activity.get("activity_id")) is not str:
            raise refuse('Form 8810', 'n/a', "Current Form 8810 activities need stable IDs before importing carryforwards.", 'Give every current Form 8810 activity a unique stable ID, then import the carryforward.')
        if activity["activity_id"] in by_id:
            raise refuse('Form 8810', 'n/a', "Current Form 8810 activity IDs must be unique before importing carryforwards.", 'Give every current Form 8810 activity a different ID before importing carryforwards.')
        by_id[activity["activity_id"]] = activity
    seen = set()
    for row in bundle["activities"]:
        if (type(row) is not dict
                or set(row) != {"activity_id", "prior_unallowed_losses", "prior_unallowed_loss_lines", "reviewed"}
                or row["reviewed"] is not True or type(row["activity_id"]) is not str
                or not row["activity_id"].strip() or not row["activity_id"].isprintable()
                or row["activity_id"] in seen
                or row["activity_id"] not in by_id
                or type(row["prior_unallowed_loss_lines"]) is not dict
                or set(row["prior_unallowed_loss_lines"]) != set(WORKSHEET1_DEDUCTIONS)):
            raise refuse('Form 8810', 'n/a', "Each carryforward activity must match a current activity and contain every source line.", 'Match each carryforward activity to a current activity and enter every source line.')
        seen.add(row["activity_id"])
        lines = {key: money(str(value)) for key, value in row["prior_unallowed_loss_lines"].items()}
        total = money(str(row["prior_unallowed_losses"]))
        if min(lines.values()) < ZERO or total < ZERO or sum(lines.values(), ZERO) != total:
            raise refuse('Form 8810', 'n/a', "Form 8810 carried loss lines must reconcile to the activity total.", 'Correct the entries so carried loss lines reconcile to the activity total.')
        activity = by_id[row["activity_id"]]
        existing = money(str(activity.get("prior_unallowed_losses", 0)))
        if existing or "prior_unallowed_loss_lines" in activity:
            raise refuse('Form 8810', 'n/a', "Clear existing prior loss inputs before applying the reviewed carryforward bundle.", 'Clear existing prior loss inputs before applying the reviewed carryforward bundle.')
        activity["prior_unallowed_losses"] = str(total)
        activity["prior_unallowed_loss_lines"] = {key: str(value) for key, value in lines.items()}
    return updated


def compute(*, association_type, corporation_type, taxable_income, tax_before_credits,
            net_passive_income, net_active_income, nonpassive_credits,
            current_passive_credits=0, prior_unallowed_credits=0,
            disposition_loss=0, current_passive_income=None,
            current_passive_deductions=None, prior_unallowed_losses=None):
    """Compute Form 8810 lines 5a–9 for a 2025 Form 1120-H.

    ``corporation_type`` must be ``personal_service`` or ``closely_held``. This
    function does not determine whether an association meets either legal test,
    nor does it classify activities or compute their net income; those must be
    reviewed and supplied by the corresponding source workpapers.
    """
    source_form = require_verified("f8810", 2025)
    source_instructions = require_verified("i8810", 2025)
    if association_type not in RATES:
        raise refuse('Form 8810', 'n/a', "Form 8810 requires a reviewed 1120-H association type.", 'Select a reviewed Form 1120-H association type.')
    if corporation_type not in ("personal_service", "closely_held"):
        raise refuse('Form 8810', 'n/a', "Form 8810 applies only to a personal service or closely held corporation.", 'Use Form 8810 only for a personal service or closely held corporation; check the Form 1120-H association and corporation types.')
    active = money(str(net_active_income))
    if corporation_type == "personal_service" and active != ZERO:
        raise refuse('Form 8810', '2', "A personal service corporation must enter zero net active income on Form 8810 line 2.", 'Set net active income on Form 8810 line 2 to zero for a personal service corporation.')

    taxable = money(str(taxable_income))
    try:
        tax = Decimal(str(tax_before_credits))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise refuse('Form 8810', 'n/a', "Form 8810 tax before credits must be a calculated Form 1120-H amount.", 'Use the calculated Form 1120-H tax before credits as this amount.') from exc
    if not tax.is_finite() or tax < ZERO:
        raise refuse('Form 8810', 'n/a', "Form 8810 tax before credits must be finite and nonnegative.", 'Enter Form 8810 tax before credits as zero or more.')
    passive = money(str(net_passive_income))
    other_credits = money(str(nonpassive_credits))
    current_credits = money(str(current_passive_credits))
    prior_credits = money(str(prior_unallowed_credits))
    disposition_loss = money(str(disposition_loss))
    if min(taxable, active, other_credits, current_credits, prior_credits,
           disposition_loss) < ZERO:
        raise refuse('Form 8810', 'n/a', "Form 8810 income, tax and nonpassive credits cannot be negative.", 'Enter Form 8810 income, tax and nonpassive credits as zero or more.')
    line1a = line1b = line1c = line1d = line3 = line4 = None
    components = (current_passive_income, current_passive_deductions, prior_unallowed_losses)
    if any(value is not None for value in components):
        if any(value is None for value in components):
            raise refuse('Form 8810', '1a', "Form 8810 lines 1a-1c require current income, current deductions and prior losses.", 'Enter current income, current deductions and prior losses for lines 1a-1c.')
        line1a, line1b, line1c = (money(str(value)) for value in components)
        if min(line1a, line1b, line1c) < ZERO:
            raise refuse('Form 8810', '1a', "Form 8810 lines 1a-1c cannot be negative.", 'Enter Form 8810 lines 1a-1c as zero or more.')
        line1d = line1a - line1b - line1c
        if line1d != passive:
            raise refuse('Form 8810', '1d', "Form 8810 line 1d must equal lines 1a less 1b and 1c.", 'Correct the entries so line 1d equals lines 1a less 1b and 1c.')
        # Form 8810 line 3 is the signed combination of lines 1d and 2. A loss
        # remains negative; it is not the positive amount of the suspended loss.
        line3 = line1d + active
        line4 = line1a + active

    with localcontext(arithmetic_context()):
        tax_rate = RATES[association_type]
        def tax_on(income):
            return max(Decimal(0), income) * tax_rate

        expected_tax = tax_on(taxable)
        if tax != expected_tax:
            raise refuse('Form 8810', '20', "Form 8810 tax before credits must reconcile to Form 1120-H line 20.", 'Correct the entries so tax before credits reconciles to Form 1120-H line 20.')

        # 2025 Instructions for Form 8810, line 7: a closely held corporation
        # with a net-income line 3 fully offset by an entire-disposition loss
        # enters zero without completing the line 7 tax computation.
        if (corporation_type == "closely_held" and passive > ZERO
                and disposition_loss >= passive + active):
            return {
                "form": "8810", "line5a": current_credits, "line5b": prior_credits,
                "line6": current_credits + prior_credits, "line7": ZERO,
                "line8": money(f"{current_credits + prior_credits:.2f}"), "line9": ZERO,
                "passive_tax": ZERO, "active_tax_after_nonpassive_credits": ZERO,
                "line1a": line1a, "line1b": line1b, "line1c": line1c,
                "line1d": line1d, "line2": active, "line3": line3, "line4": line4,
                "tax_before_credits": tax, "taxable_income": taxable,
                "net_passive_income": passive, "net_active_income": active,
                "disposition_loss": disposition_loss, "nonpassive_credits": other_credits,
                "sources": [source_form, source_instructions],
            }

        passive_income = max(passive - disposition_loss, ZERO)
        remainder = max(taxable - passive_income, ZERO)
        remainder_tax = tax_on(remainder)
        passive_tax = max(tax - remainder_tax, ZERO)

        if corporation_type == "personal_service":
            line7 = passive_tax
            active_tax = ZERO
        else:
            passive_for_active = passive_income if passive > ZERO else passive
            active_plus_passive = active + passive_for_active
            income_after_activities = max(taxable - active_plus_passive, ZERO)
            tax_after_activities = tax_on(income_after_activities)
            tax_for_active = max(remainder_tax - tax_after_activities, ZERO)
            active_tax = max(tax_for_active - other_credits, ZERO)
            line7 = passive_tax + active_tax

        line7 = money(f"{line7:.2f}")
        passive_tax = money(f"{passive_tax:.2f}")
        active_tax = money(f"{active_tax:.2f}")
        total_passive_credits = current_credits + prior_credits
        unallowed_credits = max(total_passive_credits - line7, ZERO)
        allowed_credits = total_passive_credits - unallowed_credits

    return {
        "form": "8810",
        "line5a": current_credits,
        "line5b": prior_credits,
        "line6": total_passive_credits,
        "line7": line7,
        "line8": money(f"{unallowed_credits:.2f}"),
        "line9": money(f"{allowed_credits:.2f}"),
        "passive_tax": money(f"{passive_tax:.2f}"),
        "active_tax_after_nonpassive_credits": active_tax,
        "line1a": line1a, "line1b": line1b, "line1c": line1c,
        "line1d": line1d, "line2": active, "line3": line3, "line4": line4,
        "tax_before_credits": tax,
        "taxable_income": taxable,
        "net_passive_income": passive,
        "net_active_income": active,
        "disposition_loss": disposition_loss,
        "nonpassive_credits": other_credits,
        "sources": [source_form, source_instructions],
    }


def allocate_credits(result, credits):
    """Allocate Form 8810 line 8/9 by activity and Form 3800 credit line.

    ``credits`` contains reviewed current/prior amounts from Form 3800 Part III
    summary line 2, 23, or 32, with the Form 3800 destination line 3, 24, or 33.
    Worksheet 6 allocates the unallowed amount pro rata by activity and
    destination line, then splits each activity's result across originating
    years in proportion to the reviewed credit amounts, preserving cents.
    """
    if type(result) is not dict or result.get("form") != "8810" or type(credits) is not list:
        raise refuse('Form 8810', 'n/a', "Use a computed Form 8810 result and a list of reviewed passive credits.", 'Use a computed Form 8810 result and a list of reviewed passive credits.')
    required = {"activity_id", "source_line", "report_line", "origin_year", "amount", "reviewed"}
    optional = {"pass_through_ein", "part_vi_item_count", "part_iv_line", "history", "history_changed"}
    normalized = []
    seen = set()
    for row in credits:
        if (type(row) is not dict or not required <= set(row) or set(row) - required - optional
                or row["reviewed"] is not True):
            raise refuse('Form 8810', 'n/a', "Each Form 8810 credit needs activity, Form 3800 line, origin year, amount and review status.", 'Enter activity, Form 3800 line, origin year, amount and review status.')
        activity = row["activity_id"]
        source_line, report_line, year = row["source_line"], row["report_line"], row["origin_year"]
        if (type(activity) is not str or not activity.strip() or not activity.isprintable()
                or source_line not in ("2", "23", "32")
                or report_line not in ("3", "24", "33")
                or {"2": "3", "23": "24", "32": "33"}[source_line] != report_line
                or type(year) is not int or year < 2005 or year > 2025):
            raise refuse('Form 8810', 'n/a', "Check the Form 8810 activity, Form 3800 source/destination lines and 2005-2025 credit year.", 'Check the Form 8810 activity, Form 3800 source/destination lines and 2005-2025 credit year.')
        amount = money(str(row["amount"]))
        if amount <= ZERO:
            raise refuse('Form 8810', 'n/a', "Form 8810 passive credit amounts must be positive.", 'Enter Form 8810 passive credit as a positive amount.')
        key = (activity, source_line, report_line, year)
        if key in seen:
            raise refuse('Form 8810', 'n/a', "Combine passive credits for the same activity, Form 3800 line and year.", 'Combine passive credits for the same activity, Form 3800 line and year.')
        seen.add(key)
        normalized_row = {"activity_id": activity, "source_line": source_line,
                          "report_line": report_line, "origin_year": year,
                          "amount": amount, "reviewed": True}
        ein = row.get("pass_through_ein")
        item_count = row.get("part_vi_item_count")
        part_iv_line = row.get("part_iv_line")
        history = row.get("history")
        history_changed = row.get("history_changed")
        if ein is not None:
            if type(ein) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", ein):
                raise refuse('Form 8810', 'n/a', "Form 8810 pass-through EIN must use NN-NNNNNNN format.", 'Enter the EIN as NN-NNNNNNN (two digits, hyphen, seven digits).')
            normalized_row["pass_through_ein"] = ein
        if item_count is not None:
            if type(item_count) is not int or item_count < 1:
                raise refuse('Form 8810', 'n/a', "Form 8810 source item count must be a positive integer.", 'Enter a whole number of 1 or more.')
            normalized_row["part_vi_item_count"] = item_count
        if part_iv_line is not None:
            from .hoa_3800 import ORDER
            valid_line = (part_iv_line in ORDER and
                          ((report_line == "3" and part_iv_line.startswith("1"))
                           or (report_line == "24" and part_iv_line == "3")
                           or (report_line == "33" and part_iv_line.startswith("4"))))
            if not valid_line:
                raise refuse('Form 8810', 'n/a', "Form 8810 carryover has an invalid originating Form 3800 Part IV line.", 'Enter the valid Form 3800 Part IV line where this credit originated.')
            normalized_row["part_iv_line"] = part_iv_line
        elif year < 2025:
            raise refuse('Form 8810', 'n/a', "Prior-year Form 8810 credit needs its originating Form 3800 Part IV line.", 'Enter its originating Form 3800 Part IV line.')
        if history is not None:
            if type(history) is not str or not history.strip() or not history.isprintable():
                raise refuse('Form 8810', 'n/a', "Form 8810 credit history must be printable prior-year Form 3800 history.", 'Enter the prior-year Form 3800 history as printable text.')
            normalized_row["history"] = history
        if history_changed is not None:
            if type(history_changed) is not bool:
                raise refuse('Form 8810', 'n/a', "Form 8810 carryforward history-change review must be true or false.", 'Set the carryforward history-change review flag to true or false.')
            normalized_row["history_changed"] = history_changed
        normalized.append(normalized_row)

    current = sum((row["amount"] for row in normalized if row["origin_year"] == 2025), ZERO)
    prior = sum((row["amount"] for row in normalized if row["origin_year"] < 2025), ZERO)
    if current != result["line5a"] or prior != result["line5b"]:
        raise refuse('Form 8810', '5a', "Form 8810 activity credits must reconcile to lines 5a and 5b.", 'Correct the entries so activity credits reconcile to lines 5a and 5b.')
    total = current + prior
    if not total:
        if result["line8"] or result["line9"]:
            raise refuse('Form 8810', '8', "Form 8810 lines 8 and 9 must be zero when no passive credits are listed.", 'Enter the passive credits, or set lines 8 and 9 to zero.')
        return {"credits": [], "vintages": []}

    groups = {}
    for row in normalized:
        key = (row["activity_id"], row["report_line"])
        groups[key] = groups.get(key, ZERO) + row["amount"]
    unallowed_by_group = {}
    assigned = ZERO
    ordered_groups = sorted(groups)
    with localcontext(arithmetic_context()):
        for group in ordered_groups[:-1]:
            share = (result["line8"] * groups[group] / total).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            share = min(share, groups[group], result["line8"] - assigned)
            unallowed_by_group[group] = share
            assigned += share
        last = ordered_groups[-1]
        unallowed_by_group[last] = result["line8"] - assigned
    if sum(unallowed_by_group.values(), ZERO) != result["line8"]:
        raise refuse('Form 8810', '8', "Form 8810 Worksheet 6 cent allocation does not reconcile to line 8.", 'Correct the entries so Worksheet 6 cent allocation reconciles to line 8.')

    allocations = []
    vintage_allocations = []
    for group in ordered_groups:
        group_rows = [row for row in normalized
                      if (row["activity_id"], row["report_line"]) == group]
        group_unallowed = unallowed_by_group[group]
        source_lines = {row["source_line"] for row in group_rows}
        if len(source_lines) != 1:
            raise refuse('Form 8810', 'n/a', "A Form 8810 Worksheet 6 row cannot combine different Form 3800 source lines.", 'Use one Form 3800 source line for each Worksheet 6 row.')
        source_line = source_lines.pop()
        allocations.append({"activity_id": group[0], "source_line": source_line,
                            "report_line": group[1],
                            "credits": groups[group],
                            "ratio": groups[group] / total,
                            "unallowed": group_unallowed,
                            "allowed": groups[group] - group_unallowed,
                            "origin_years": sorted({row["origin_year"] for row in group_rows})})
        by_year = {}
        provenance_by_year = {}
        for row in group_rows:
            year = row["origin_year"]
            by_year[year] = by_year.get(year, ZERO) + row["amount"]
            provenance = provenance_by_year.setdefault(year, {})
            key = (row.get("pass_through_ein"), row.get("part_vi_item_count", 1),
                   row.get("part_iv_line"), row.get("history"), row.get("history_changed"))
            provenance[key] = provenance.get(key, ZERO) + row["amount"]
        assigned_vintage = ZERO
        years = sorted(by_year)
        for year in years[:-1]:
            unallowed = (group_unallowed * by_year[year] / groups[group]).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            unallowed = min(unallowed, by_year[year], group_unallowed - assigned_vintage)
            vintage_row = {"activity_id": group[0], "source_line": source_line,
                           "report_line": group[1], "origin_year": year,
                           "credits": by_year[year], "unallowed": unallowed,
                           "allowed": by_year[year] - unallowed}
            matching = list(provenance_by_year[year].items())
            if len(matching) == 1 and matching[0][0][0] is not None:
                vintage_row["pass_through_ein"] = matching[0][0][0]
                vintage_row["part_vi_item_count"] = matching[0][0][1]
            if len(matching) == 1 and matching[0][0][2] is not None:
                vintage_row["part_iv_line"] = matching[0][0][2]
            if len(matching) == 1 and matching[0][0][3] is not None:
                vintage_row["history"] = matching[0][0][3]
            if len(matching) == 1 and matching[0][0][4] is not None:
                vintage_row["history_changed"] = matching[0][0][4]
            vintage_allocations.append(vintage_row)
            assigned_vintage += unallowed
        last_year = years[-1]
        last_unallowed = group_unallowed - assigned_vintage
        last_row = {"activity_id": group[0], "source_line": source_line,
                    "report_line": group[1], "origin_year": last_year,
                    "credits": by_year[last_year], "unallowed": last_unallowed,
                    "allowed": by_year[last_year] - last_unallowed}
        matching = list(provenance_by_year[last_year].items())
        if len(matching) == 1 and matching[0][0][0] is not None:
            last_row["pass_through_ein"] = matching[0][0][0]
            last_row["part_vi_item_count"] = matching[0][0][1]
        if len(matching) == 1 and matching[0][0][2] is not None:
            last_row["part_iv_line"] = matching[0][0][2]
        if len(matching) == 1 and matching[0][0][3] is not None:
            last_row["history"] = matching[0][0][3]
        if len(matching) == 1 and matching[0][0][4] is not None:
            last_row["history_changed"] = matching[0][0][4]
        vintage_allocations.append(last_row)
    if sum((item["unallowed"] for item in allocations), ZERO) != result["line8"]:
        raise refuse('Form 8810', '8', "Form 8810 Worksheet 6 allocations do not add to line 8.", 'Correct the entries so Worksheet 6 allocations add to line 8.')
    if sum((item["allowed"] for item in allocations), ZERO) != result["line9"]:
        raise refuse('Form 8810', '9', "Form 8810 Worksheet 6 allocations do not add to line 9.", 'Correct the entries so Worksheet 6 allocations add to line 9.')
    if (sum((item["unallowed"] for item in vintage_allocations), ZERO) != result["line8"]
            or sum((item["allowed"] for item in vintage_allocations), ZERO) != result["line9"]):
        raise refuse('Form 8810', '8', "Form 8810 Worksheet 6 vintage allocations do not reconcile to lines 8 and 9.", 'Correct the entries so Worksheet 6 vintage allocations reconcile to lines 8 and 9.')
    return {"credits": allocations, "vintages": vintage_allocations}


def build_credit_carryforward_bundle(allocation, source_year=2025, basis_election=None):
    """Package Worksheet 6 unallowed credit by activity and origin year.

    A reviewed Part III basis election reduces only its selected vintage before
    the next-year bundle is emitted.
    """
    if (type(source_year) is not int or not 2005 <= source_year <= 9998
            or type(allocation) is not dict or type(allocation.get("vintages")) is not list):
        raise refuse('Form 8810', 'n/a', "Form 8810 credit carryforward needs a source year and completed Worksheet 6.", 'Enter a source year and completed Worksheet 6.')
    rows = []
    election_key = None
    election_amount = ZERO
    election_matched = False
    if basis_election is not None:
        if type(basis_election) is not dict or basis_election.get("reviewed") is not True:
            raise refuse('Form 8810', 'n/a', "Review the Form 8810 basis election before carrying passive credits forward.", 'Review the Form 8810 basis election before carrying passive credits forward.')
        election_key = (basis_election.get("activity_id"), basis_election.get("source_line"),
                        basis_election.get("report_line"), basis_election.get("origin_year"))
        election_amount = money(str(basis_election.get("amount")))
    seen = set()
    for vintage in allocation["vintages"]:
        required = {"activity_id", "source_line", "report_line", "origin_year", "credits", "unallowed", "allowed"}
        optional = {"pass_through_ein", "part_vi_item_count", "part_iv_line", "history", "history_changed"}
        if type(vintage) is not dict or not required <= set(vintage) or set(vintage) - required - optional:
            raise refuse('Form 8810', 'n/a', "Form 8810 Worksheet 6 has an incomplete credit vintage.", 'Complete every field of the Worksheet 6 credit vintage.')
        activity, source_line, report_line, year = (vintage["activity_id"], vintage["source_line"],
                                                     vintage["report_line"], vintage["origin_year"])
        key = (activity, source_line, report_line, year)
        credits = money(str(vintage["credits"]))
        amount = money(str(vintage["unallowed"]))
        allowed = money(str(vintage["allowed"]))
        if (key in seen or type(activity) is not str or not activity.strip()
                or not activity.isprintable() or source_line not in ("2", "23", "32")
                or report_line != {"2": "3", "23": "24", "32": "33"}[source_line]
                or type(year) is not int or not 2005 <= year <= source_year
                or min(credits, amount, allowed) < ZERO or credits != amount + allowed):
            raise refuse('Form 8810', 'n/a', "Review the Form 8810 unallowed credit vintage before carryforward.", 'Review the Form 8810 unallowed credit vintage before carryforward.')
        ein = vintage.get("pass_through_ein")
        item_count = vintage.get("part_vi_item_count")
        part_iv_line = vintage.get("part_iv_line")
        history = vintage.get("history")
        history_changed = vintage.get("history_changed")
        if ein is not None and (type(ein) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", ein)):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward pass-through EIN must use NN-NNNNNNN format.", 'Enter the EIN as NN-NNNNNNN (two digits, hyphen, seven digits).')
        if item_count is not None and (type(item_count) is not int or item_count < 1):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward source item count must be positive.", 'Enter the Form 8810 carryforward source item count as a whole number of 1 or more.')
        if history is not None and (type(history) is not str or not history.strip() or not history.isprintable()):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward history must be printable prior-year Form 3800 history.", 'Enter the prior-year Form 3800 history as printable text.')
        if history_changed is not None and type(history_changed) is not bool:
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward history-change review must be true or false.", 'Set the carryforward history-change review flag to true or false.')
        if part_iv_line is not None:
            from .hoa_3800 import ORDER
            valid_line = (part_iv_line in ORDER and
                          ((report_line == "3" and part_iv_line.startswith("1"))
                           or (report_line == "24" and part_iv_line == "3")
                           or (report_line == "33" and part_iv_line.startswith("4"))))
            if not valid_line:
                raise refuse('Form 8810', 'n/a', "Form 8810 carryforward originating Form 3800 line is invalid.", 'Enter the valid Form 3800 Part IV line where this credit originated.')
        elif amount > ZERO:
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward needs its originating Form 3800 Part IV line.", 'Enter its originating Form 3800 Part IV line.')
        seen.add(key)
        if key == election_key:
            if election_amount > amount:
                raise refuse('Form 8810', 'n/a', "The Form 8810 basis election exceeds the selected unallowed vintage.", 'Reduce The Form 8810 basis election so it is not more than the selected unallowed vintage.')
            amount -= election_amount
            election_amount = ZERO
            election_matched = True
        if amount:
            if part_iv_line is None:
                raise refuse('Form 8810', 'n/a', "Form 8810 carryforward needs its originating Form 3800 Part IV line.", 'Enter its originating Form 3800 Part IV line.')
            row = {"activity_id": activity, "source_line": source_line,
                   "report_line": report_line, "origin_year": year,
                   "amount": f"{amount:.2f}", "reviewed": True}
            if ein is not None:
                row["pass_through_ein"] = ein
            if item_count is not None:
                row["part_vi_item_count"] = item_count
            if part_iv_line is not None:
                row["part_iv_line"] = part_iv_line
            if history is not None:
                row["history"] = history
            if history_changed is not None:
                row["history_changed"] = history_changed
            rows.append(row)
    if election_amount or (election_key is not None and not election_matched):
        raise refuse('Form 8810', 'n/a', "The Form 8810 basis election does not match an unallowed credit vintage.", 'Correct the entries so the Form 8810 basis election matches an unallowed credit vintage.')
    rows.sort(key=lambda row: (row["activity_id"], row["source_line"], row["origin_year"]))
    return {"schema": CREDIT_CARRYFORWARD_SCHEMA, "source_year": source_year,
            "target_year": source_year + 1, "credits": rows, "reviewed": True}


def apply_credit_carryforward_bundle(bundle, activities, credits, tax_year):
    """Import a reviewed preceding-year Worksheet 6 credit package."""
    if (type(bundle) is not dict
            or set(bundle) != {"schema", "source_year", "target_year", "credits", "reviewed"}
            or bundle.get("schema") != CREDIT_CARRYFORWARD_SCHEMA
            or bundle.get("reviewed") is not True
            or type(bundle.get("source_year")) is not int
            or not 2005 <= bundle["source_year"] <= 9998
            or type(bundle.get("target_year")) is not int
            or bundle["target_year"] != bundle["source_year"] + 1
            or type(tax_year) is not int or bundle["target_year"] != tax_year
            or type(bundle.get("credits")) is not list
            or type(activities) is not list or type(credits) is not list):
        raise refuse('Form 8810', 'n/a', "Review the Form 8810 passive-credit carryforward and confirm its target year.", 'Review the Form 8810 passive-credit carryforward and confirm its target year.')
    activity_ids = set()
    for activity in activities:
        if type(activity) is not dict or type(activity.get("activity_id")) is not str:
            raise refuse('Form 8810', 'n/a', "Current Form 8810 activities need stable IDs before importing credit carryforwards.", 'Give every current Form 8810 activity a unique stable ID, then import the credit carryforward.')
        if activity["activity_id"] in activity_ids:
            raise refuse('Form 8810', 'n/a', "Current Form 8810 activity IDs must be unique before importing credit carryforwards.", 'Give every current Form 8810 activity a different ID before importing credit carryforwards.')
        activity_ids.add(activity["activity_id"])
    result = deepcopy(credits)
    seen = {(row.get("activity_id"), row.get("source_line"), row.get("report_line"), row.get("origin_year"))
            for row in result if type(row) is dict}
    for row in bundle["credits"]:
        required = {"activity_id", "source_line", "report_line", "origin_year", "amount", "reviewed"}
        optional = {"pass_through_ein", "part_vi_item_count", "part_iv_line", "history", "history_changed"}
        if (type(row) is not dict or not required <= set(row) or set(row) - required - optional
                or row["reviewed"] is not True
                or type(row["activity_id"]) is not str or row["activity_id"] not in activity_ids
                or row["source_line"] not in ("2", "23", "32")
                or row["report_line"] != {"2": "3", "23": "24", "32": "33"}[row["source_line"]]
                or type(row["origin_year"]) is not int or not 2005 <= row["origin_year"] <= bundle["source_year"]):
            raise refuse('Form 8810', 'n/a', "Each passive-credit carryforward must match a current activity and valid origin year.", 'Match each passive-credit carryforward to a current activity and a valid origin year.')
        amount = money(str(row["amount"]))
        ein = row.get("pass_through_ein")
        item_count = row.get("part_vi_item_count")
        part_iv_line = row.get("part_iv_line")
        history = row.get("history")
        history_changed = row.get("history_changed")
        if ein is not None and (type(ein) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", ein)):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward pass-through EIN must use NN-NNNNNNN format.", 'Enter the EIN as NN-NNNNNNN (two digits, hyphen, seven digits).')
        if item_count is not None and (type(item_count) is not int or item_count < 1):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward source item count must be positive.", 'Enter the Form 8810 carryforward source item count as a whole number of 1 or more.')
        if part_iv_line is not None:
            from .hoa_3800 import ORDER
            if part_iv_line not in ORDER:
                raise refuse('Form 8810', 'n/a', "Form 8810 carryforward originating Form 3800 line is invalid.", 'Enter the valid Form 3800 Part IV line where this credit originated.')
        if history is not None and (type(history) is not str or not history.strip() or not history.isprintable()):
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward history must be printable prior-year Form 3800 history.", 'Enter the prior-year Form 3800 history as printable text.')
        if history_changed is not None and type(history_changed) is not bool:
            raise refuse('Form 8810', 'n/a', "Form 8810 carryforward history-change review must be true or false.", 'Set the carryforward history-change review flag to true or false.')
        key = (row["activity_id"], row["source_line"], row["report_line"], row["origin_year"])
        if amount <= ZERO or key in seen:
            raise refuse('Form 8810', 'n/a', "Passive-credit carryforward amounts must be positive and combined by activity and vintage.", 'Enter the passive-credit carryforward as a positive amount.')
        seen.add(key)
        result.append(deepcopy(row))
    return result


def validate_basis_election(election, allocation):
    """Validate the optional Form 8810 Part III basis-restoration election.

    Eligibility and the original basis reduction are reviewed facts. The
    elected amount cannot exceed either the original reduction or the current
    unallowed credit allocated to the named activity on Worksheet 6.
    """
    required = {"activity_id", "source_line", "report_line", "origin_year",
                "property_description", "basis_reduction", "amount",
                "entire_interest_disposed", "fully_taxable_transaction", "reviewed"}
    if (type(election) is not dict or set(election) != required
            or election["reviewed"] is not True
            or election["entire_interest_disposed"] is not True
            or election["fully_taxable_transaction"] is not True):
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III requires reviewed proof of an entire-interest fully taxable disposition.", 'Attach or confirm reviewed proof of an entire-interest fully taxable disposition.')
    activity = election["activity_id"]
    source_line = election["source_line"]
    report_line = election["report_line"]
    origin_year = election["origin_year"]
    description = election["property_description"].strip() if type(election["property_description"]) is str else ""
    if (type(activity) is not str or not activity.strip() or len(activity) > 60
            or not activity.isprintable() or type(description) is not str
            or not description.strip() or len(description) > 100 or not description.isprintable()):
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III activity and credit-property description must be printable and fit the form.", 'Enter a short printable description that fits on the printed form.')
    if (source_line not in ("2", "23", "32")
            or report_line not in ("3", "24", "33")
            or {"2": "3", "23": "24", "32": "33"}.get(source_line) != report_line
            or type(origin_year) is not int or not 2005 <= origin_year <= 2025):
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III needs a valid Form 3800 source/destination and 2005-2025 origin vintage.", 'Enter a valid Form 3800 source/destination and 2005-2025 origin vintage.')
    basis_reduction = money(str(election["basis_reduction"]))
    amount = money(str(election["amount"]))
    if basis_reduction <= ZERO or amount <= ZERO:
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III basis reduction and elected amount must be positive.", 'Enter Form 8810 Part III basis reduction and elected amount as positive amounts.')
    if type(allocation) is not dict or type(allocation.get("credits")) is not list:
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III requires completed Worksheet 6 activity allocations.", 'Complete Worksheet 6 activity allocations.')
    vintage = next((row for row in allocation.get("vintages", [])
                    if row["activity_id"] == activity and row["source_line"] == source_line
                    and row["report_line"] == report_line and row["origin_year"] == origin_year), None)
    if vintage is None or not vintage["unallowed"]:
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III election does not match a vintage with unallowed passive credit.", 'Correct the entries so the Part III election matches a vintage with unallowed passive credit.')
    if amount > basis_reduction:
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III elected basis increase exceeds the original basis reduction.", 'Reduce Form 8810 Part III elected basis increase so it is not more than the original basis reduction.')
    if amount > vintage["unallowed"]:
        raise refuse('Form 8810', 'n/a', "Form 8810 Part III elected amount exceeds the selected vintage's unallowed credit.", "Reduce Form 8810 Part III elected amount so it is not more than the selected vintage's unallowed credit.")
    total_unallowed = sum((row["unallowed"] for row in allocation["vintages"]), ZERO)
    activity_unallowed = sum((row["unallowed"] for row in allocation["vintages"]
                              if row["activity_id"] == activity), ZERO)
    return {"activity_id": activity, "source_line": source_line, "report_line": report_line,
            "origin_year": origin_year, "property_description": description,
            "basis_reduction": basis_reduction, "amount": amount,
            "selected_vintage_unallowed_credit": vintage["unallowed"],
            "remaining_vintage_credit_carryforward": vintage["unallowed"] - amount,
            "remaining_activity_credit_carryforward": activity_unallowed - amount,
            "remaining_total_credit_carryforward": total_unallowed - amount,
            "entire_interest_disposed": True, "fully_taxable_transaction": True,
            "reviewed": True}


def append_pdf(writer, identity, result):
    """Attach the pinned 2025 Form 8810 and reviewed Parts I-III values."""
    source_record = require_verified("f8810", 2025)
    source_path = reference_path("federal", "irs", "2025", "f8810--2025.pdf")
    source = source_path.read_bytes()
    if sha256(source).hexdigest() != source_record.sha256:
        raise refuse('Form 8810', 'n/a', "Unexpected 2025 Form 8810 template.", 'Use the pinned 2025 Form 8810 template from the form library.')
    if type(result) is not dict or result.get("form") != "8810" or result.get("line1d") is None:
        raise refuse('Form 8810', 'n/a', "Complete Form 8810 Part I reviewed totals before attaching the form.", 'Complete Form 8810 Part I reviewed totals before attaching the form.')
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    values = {"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"]}
    mapping = {3: "line1a", 4: "line1b", 5: "line1c", 6: "line1d", 7: "line2",
               8: "line3", 9: "line4", 10: "line5a", 11: "line5b", 12: "line6",
               13: "line7", 14: "line8", 15: "line9"}
    for field, key in mapping.items():
        values[f"f1_{field}[0]"] = str(result[key])
    election = result.get("basis_election")
    if election is not None:
        if type(election) is not dict or election.get("reviewed") is not True:
            raise refuse('Form 8810', 'n/a', "Validate the Form 8810 Part III basis election before attaching it.", 'Validate the Form 8810 Part III basis election before attaching it.')
        description = election["property_description"]
        if len(description) > 34:
            split = description.rfind(" ", 0, 35)
            if split <= 0:
                split = 34
                first_line, second_line = description[:split], description[split:]
            else:
                first_line, second_line = description[:split], description[split + 1:]
        else:
            first_line, second_line = description, ""
        values.update({"f1_16[0]": election["activity_id"],
                       "f1_17[0]": first_line,
                       "f1_18[0]": second_line,
                       "f1_19[0]": f"{election['amount']:.2f}",
                       "c1_1[0]": "/1"})
    document.update_page_form_field_values(document.pages[0], values, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form8810")
    writer.append(reader)
