"""2025 foreign-tax carryover reconciliation (Schedule K, Form 1118).

The IRS Schedule K revision is December 2018 and remains the schedule referenced
by the 2025 Form 1118 instructions. This module computes lines 3-8 from reviewed
prior-year vintages and current Schedule B amounts. It refuses unsupported
section 951A carryovers and handles a one-year carryback only from a reviewed
prior-year excess-limitation amount.
"""
from .money import money
from .source_registry import require_verified
from .reference_files import reference_path
from hashlib import sha256
from .diagnostics import refuse

SCHEMA = "taxora/form1118-schedule-k-carryforward/1"
CATEGORIES = {"PAS", "GEN", "FB"}
ADJUSTMENT_TYPES = {"carryback_adjustment", "section905c", "reorganization", "audit", "other"}


def _amount(value, label, *, signed=False):
    try:
        amount = money(str(value))
    except (TypeError, ValueError):
        raise refuse('Form 1118', 'n/a', f"Form 1118 Schedule K {label} must be a dollar amount.", f"Form 1118 Schedule K {label} must be a dollar amount.") from None
    if not signed and amount < 0:
        raise refuse('Form 1118', 'n/a', f"Form 1118 Schedule K {label} cannot be negative.", f"Form 1118 Schedule K {label} cannot be negative.")
    return amount


def _source(value, label):
    if (type(value) is not str or not value or value != value.strip()
            or len(value) > 160 or not value.isascii() or not value.isprintable()):
        raise refuse('Form 1118', 'n/a', f"Form 1118 Schedule K {label} needs a stable source reference.", f"Form 1118 Schedule K {label} needs a stable source reference.")


def compute(data, *, current_year_foreign_taxes, line11_limitation):
    """Compute Schedule K lines 1-8, use oldest available credit first."""
    form = require_verified("f1118sk", 2025)
    instructions = require_verified("i1118sk", 2025)
    for source, filename in ((form, "f1118sk--2018.pdf"), (instructions, "i1118sk--2018.pdf")):
        path = reference_path("federal", "irs", "2025", filename)
        if sha256(path.read_bytes()).hexdigest() != source.sha256:
            raise refuse('Form 1118', 'n/a', "Unexpected IRS Schedule K source revision or hash.", "Unexpected IRS Schedule K source revision or hash.")
    required = {"schema", "tax_year", "category", "opening_vintages", "adjustments",
                "adjustments_reviewed", "adjustments_source_id", "carryback_to_prior_year", "reviewed"}
    if type(data) is not dict or set(data) != required or data["schema"] != SCHEMA:
        raise refuse('Form 1118', 'n/a', "Provide the reviewed 2025 Schedule K carryover workpaper.", "Provide the reviewed 2025 Schedule K carryover workpaper.")
    if data["tax_year"] != 2025 or data["reviewed"] is not True:
        raise refuse('Form 1118', 'n/a', "Schedule K is supported here only for a reviewed 2025 return.", "Schedule K is supported here only for a reviewed 2025 return.")
    if type(data["category"]) is not str or data["category"] not in CATEGORIES:
        raise refuse('Form 1118', 'n/a', "Schedule K applies only to PAS, GEN, or FB categories in this HOA path.", "Schedule K applies only to PAS, GEN, or FB categories in this HOA path.")
    opening = data["opening_vintages"]
    if type(opening) is not list or len(opening) != 10:
        raise refuse('Form 1118', 'n/a', "Schedule K needs a reviewed opening balance for every origin year 2015-2024.", "Schedule K needs a reviewed opening balance for every origin year 2015-2024.")
    expected_years = set(range(2015, 2025))
    balances = {}
    for row in opening:
        if (type(row) is not dict or set(row) != {"origin_year", "amount", "source_id", "reviewed"}
                or row["reviewed"] is not True or type(row["origin_year"]) is not int
                or row["origin_year"] not in expected_years or row["origin_year"] in balances):
            raise refuse('Form 1118', 'n/a', "Schedule K opening vintage rows must cover each year 2015-2024 exactly once.", "Schedule K opening vintage rows must cover each year 2015-2024 exactly once.")
        _source(row["source_id"], "opening vintage")
        balances[row["origin_year"]] = _amount(row["amount"], "opening vintage")
    if set(balances) != expected_years:
        raise refuse('Form 1118', 'n/a', "Schedule K opening vintage rows must cover each year 2015-2024 exactly once.", "Schedule K opening vintage rows must cover each year 2015-2024 exactly once.")
    if data["adjustments_reviewed"] is not True:
        raise refuse('Form 1118', 'n/a', "Review adjustments to prior-year carryover balances.", "Review adjustments to prior-year carryover balances.")
    _source(data["adjustments_source_id"], "adjustments review")
    if type(data["adjustments"]) is not list:
        raise refuse('Form 1118', 'n/a', "Schedule K prior-year adjustments must be a list of reviewed entries.", "Schedule K prior-year adjustments must be a list of reviewed entries.")
    adjustments = {year: money(0) for year in expected_years}
    adjustment_kinds = {kind: {year: money(0) for year in expected_years}
                        for kind in ADJUSTMENT_TYPES}
    for row in data["adjustments"]:
        required_adjustment = {"origin_year", "kind", "amount", "source_id", "reviewed", "description"}
        if (type(row) is not dict or set(row) != required_adjustment or row["reviewed"] is not True
                or type(row["origin_year"]) is not int or row["origin_year"] not in expected_years
                or type(row["kind"]) is not str or row["kind"] not in ADJUSTMENT_TYPES):
            raise refuse('Form 1118', 'n/a', "Schedule K adjustments need a valid vintage, type and review source.", "Schedule K adjustments need a valid vintage, type and review source.")
        if (type(row["description"]) is not str or not row["description"].isascii()
                or not row["description"].isprintable() or len(row["description"]) > 40
                or (row["kind"] == "other" and not row["description"].strip())):
            raise refuse('Form 1118', 'n/a', "Schedule K adjustments need a printable description for the carryover schedule.", "Schedule K adjustments need a printable description for the carryover schedule.")
        _source(row["source_id"], "adjustment")
        adjustment_amount = _amount(row["amount"], "adjustment", signed=True)
        adjustments[row["origin_year"]] += adjustment_amount
        adjustment_kinds[row["kind"]][row["origin_year"]] += adjustment_amount
    adjusted = {year: balances[year] + adjustments[year] for year in expected_years}
    if min(adjusted.values()) < 0:
        raise refuse('Form 1118', 'n/a', "Schedule K adjustments cannot reduce a vintage below zero.", "Schedule K adjustments cannot reduce a vintage below zero.")

    current = _amount(current_year_foreign_taxes, "current-year foreign taxes")
    limitation = _amount(line11_limitation, "Schedule B line 11 limitation")
    excess_limitation = max(limitation - current, money(0))
    remaining_limit = excess_limitation
    used = {year: money(0) for year in expected_years}
    for year in sorted(expected_years):
        used[year] = min(adjusted[year], remaining_limit)
        remaining_limit -= used[year]
    expired = max(adjusted[2015] - used[2015], money(0))
    current_excess = max(current - limitation, money(0))

    carryback = data["carryback_to_prior_year"]
    if (type(carryback) is not dict
            or set(carryback) != {"amount", "prior_year_excess_limitation", "source_id", "reviewed"}
            or carryback["reviewed"] is not True):
        raise refuse('Form 1118', 'n/a', "Review the prior-year excess limitation before deciding the Schedule K carryback.", "Review the prior-year excess limitation before deciding the Schedule K carryback.")
    _source(carryback["source_id"], "carryback review")
    carryback_amount = _amount(carryback["amount"], "line 7 carryback")
    prior_limit = _amount(carryback["prior_year_excess_limitation"], "prior-year excess limitation")
    if carryback_amount > min(current_excess, prior_limit):
        raise refuse('Form 1118', '7', "Schedule K line 7 cannot exceed current excess foreign taxes or prior-year excess limitation.", "Schedule K line 7 cannot exceed current excess foreign taxes or prior-year excess limitation.")

    closing = {year: adjusted[year] - used[year] for year in expected_years}
    closing[2015] = money(0)  # tenth preceding year expires after current-year utilization
    closing[2025] = current_excess - carryback_amount
    if carryback_amount and prior_limit <= 0:
        raise refuse('Form 1118', 'n/a', "Schedule K cannot carry taxes back to a year without excess limitation.", "Schedule K cannot carry taxes back to a year without excess limitation.")
    total_closing = sum(closing.values(), money(0))
    line3 = sum(adjusted.values(), money(0))
    line4 = sum(used.values(), money(0))
    line8 = line3 - line4 - expired + current_excess - carryback_amount
    if total_closing != line8 or min(closing.values()) < 0:
        raise refuse('Form 1118', '8', "Schedule K line 8 carryforward vintages do not reconcile to lines 3-7.", "Schedule K line 8 carryforward vintages do not reconcile to lines 3-7.")
    bundle = {"schema": SCHEMA, "source_year": 2025, "target_year": 2026,
              "category": data["category"],
              "vintages": [{"origin_year": year, "amount": str(closing[year]),
                            "source_id": "schedule-k-2025", "reviewed": True}
                           for year in sorted(closing) if closing[year]],
              "reviewed": True}
    return {"category": data["category"], "line1": balances, "line2": adjustments,
            "line3": adjusted, "line4_used": line4, "line4": {year: -amount for year, amount in used.items()},
            "line5_expired": expired, "line6_generated": current_excess,
            "line7_carryback": -carryback_amount, "line8": closing,
            "adjustments_by_type": adjustment_kinds,
            "adjustment_entries": [dict(origin_year=row["origin_year"], kind=row["kind"],
                                         amount=_amount(row["amount"], "adjustment", signed=True),
                                         description=row["description"])
                                   for row in data["adjustments"]],
            "line1_total": sum(balances.values(), money(0)),
            "line2_total": sum(adjustments.values(), money(0)),
            "line3_total": line3, "line4_total": -line4, "line5_total": -expired,
            "line6_total": current_excess, "line7_total": -carryback_amount,
            "line8_total": line8, "schedule_b_line5": line4,
            "current_year_foreign_taxes": current,
            "excess_limitation": excess_limitation, "carryforward_bundle": bundle,
            "sources": ["f1118sk--2018.pdf lines 1-8",
                        "i1118sk--2018.pdf pp. 1-2",
                        "i1118--2025.pdf pp. 2, 13-15"]}
