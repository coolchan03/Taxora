"""Texas 2025 franchise tax report by item: Form 05-158-A/B (long form, items 1-35) and Form 05-169 (EZ computation, items 1-17).

Sources: Form 05-158-A/B (Rev. 9-23/10, pinned, data/tx-2025-sources-sha256.json) and the 2025 Information and Instructions, Form 05-914 (hash in `state_tx_franchise.FORM_05_914_SOURCE`).
Amounts are whole dollars except the tax items (dollars and cents), as the form prints. Item 12 is limited to 4% of total overhead; item 15 to $450,000 a person for 12 months,
prorated by days; item 23 is the lowest of items 19 to 22. `payment_due` is not a form item: nothing is paid when item 35 is under $1,000 or annualized total revenue is $2,470,000 or less.
Typed, not computed: the exclusions (item 9) and the credits (item 32, from Form 05-160). The Form 05-169 blank was refused by the State's site (403), so that report is not printed.
Refused: combined groups, the tiered partnership election, credits above 50% of the tax, and the EZ computation above $20,000,000 of annualized revenue.
"""
from decimal import Decimal

from taxora.entry_state_tables import Box, record, rows
from taxora.release_scope import require_state_package
from taxora.state_tx_franchise import (COMP_CAP_PER_PERSON_2025, DEDUCTION_1M, EZ_REVENUE_LIMIT_2025, NO_TAX_DUE_THRESHOLD_2025, RATE_CLASSES, RATE_EZ, RATE_RETAIL_WHOLESALE,
                                       RATE_STANDARD, apportionment_factor, compute_tx_item28)
from taxora._state_business import over, read, reviewed_only, rounded, times, total
from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse

REVENUE = tuple((str(n), f"Item {n}: {t}") for n, t in enumerate(("gross receipts or sales", "dividends", "interest", "rents", "royalties", "gains or losses", "other income"), 1)) + (
    ("9", "Item 9: exclusions from gross revenue"),)
_OTHER = (("active_duty", "active duty personnel (added)"), ("aerospace", "aerospace costs (added)"), ("undocumented_worker", "undocumented worker compensation (subtracted)"))
COSTS = (("11", "Item 11: cost of goods sold"), ("overhead_allocable", "Item 12: indirect overhead allocable to goods"), ("overhead_total", "Item 12: total indirect overhead (4% limit)"),
         *((k, "Item 13: " + v) for k, v in _OTHER))
PAY_OTHER = (("16", "Item 16: employee benefits"), *((k, "Item 17: " + v) for k, v in _OTHER))
RECEIPTS = (("24", "Item 24: gross receipts in Texas"), ("25", "Item 25: gross receipts everywhere"))
ENTRY_TABLES = {"revenue": record(*REVENUE), "cost_of_goods": record(*COSTS), "wages": rows(Box("person", "Employee, officer or owner", "text", True), ("wages", "Wages and cash compensation (may be negative)")),
                "benefits_and_other": record(*PAY_OTHER), "receipts": record(*RECEIPTS)}
ENTRY_CHOICES = {"rate_class": RATE_CLASSES}
ENTRY_CAPTIONS = {"revenue": "Revenue", "cost_of_goods": "Cost of goods sold", "wages": "Item 15: compensation, one row per person", "benefits_and_other": "Benefits and other compensation",
                  "receipts": "Apportionment", "rate_class": "Item 30: rate class", "period_days": "Days in the accounting period", "solar_cost": "Item 28: solar energy device amortized cost",
                  "clean_coal_cost": "Item 28: clean coal project amortized cost", "relocation_cost": "Item 28: relocation costs (first annual report only)",
                  "deduction_criteria_met": "Item 28 criteria verified (Tax Code 171.107 to 171.109)", "credits": "Item 32: tax credits (Form 05-160 item 23)"}


def _revenue(out, revenue, days):
    out.update(read("Texas", revenue, REVENUE, ("4", "6", "7")))
    out["8"] = total(out, [str(n) for n in range(1, 8)])
    out["10"] = over(out["8"], out["9"])
    if type(days) is not int or not 1 <= days <= 366:
        raise refuse('State TX Report', 'n/a', "Texas days in the accounting period must be 1 to 366.", "Texas days in the accounting period must be 1 to 366.")
    out["annualized_revenue"] = out["10"] if days >= 365 else rounded(out["10"] / days * 365, 2)


def _payment(out, item):
    small = out[item] < 1000 or out["annualized_revenue"] <= NO_TAX_DUE_THRESHOLD_2025
    out["payment_due"] = ZERO if small else out[item]


def _other(entered, boxes, first):
    v = read("Texas", entered, boxes)
    return v, v["active_duty"] + v["aerospace"] - v["undocumented_worker"]


def compute_tx_05_158(*, revenue=None, cost_of_goods=None, wages=None, benefits_and_other=None, receipts=None, solar_cost="0", clean_coal_cost="0", relocation_cost="0",
                      deduction_criteria_met=False, first_annual_report=False, rate_class="standard", credits="0", period_days=365, reviewed=False):
    require_state_package("TX")
    reviewed_only("Texas", "Form 05-158", reviewed)
    if rate_class not in RATE_CLASSES:
        raise refuse('State TX Report', 'n/a', "Texas rate class must be one of " + ", ".join(RATE_CLASSES) + ".", "Texas rate class must be one of " + ", ".join(RATE_CLASSES) + ".")
    out = {}
    _revenue(out, revenue, period_days)
    cost, out["13"] = _other(cost_of_goods, COSTS, "13")
    if cost["overhead_allocable"] > cost["overhead_total"]:
        raise refuse('State TX Report', 'n/a', "Texas item 12: enter the total indirect overhead; the allocable part cannot be more.", "Texas item 12: enter the total indirect overhead; the allocable part cannot be more.")
    out["11"], out["12"] = cost["11"], min(cost["overhead_allocable"], times(cost["overhead_total"], "0.04"))
    out["14"] = total(out, ("11", "12", "13"))
    pay, out["17"] = _other(benefits_and_other, PAY_OTHER, "17")
    cap = COMP_CAP_PER_PERSON_2025 if period_days >= 365 else whole(COMP_CAP_PER_PERSON_2025 * period_days / 365)
    out["15"] = sum((min(signed(str(row.get("wages") or "0")), cap) for row in wages or ()), ZERO)
    out["16"] = pay["16"]
    out["18"] = total(out, ("15", "16", "17"))
    out["19"] = times(out["10"], "0.70")
    out["20"], out["21"], out["22"] = over(out["10"], out["14"]), over(out["10"], out["18"]), over(out["10"], DEDUCTION_1M)
    out["23"] = min(out[k] for k in ("19", "20", "21", "22"))
    out.update(read("Texas", receipts, RECEIPTS))
    out["26"] = apportionment_factor(out["24"], out["25"])
    out["27"] = times(out["23"], out["26"])
    solar, coal, move = (amount("Texas", "item 28 cost", str(v or "0")) for v in (solar_cost, clean_coal_cost, relocation_cost))
    out["28"] = whole(compute_tx_item28(apportioned_margin=out["27"], solar_amortized_cost=solar, solar_criteria_met=deduction_criteria_met, clean_coal_amortized_cost=coal,
                                        clean_coal_criteria_met=deduction_criteria_met, relocation_costs=move, relocation_criteria_met=deduction_criteria_met,
                                        first_annual_report=first_annual_report)["item28_deduction"])
    out["29"] = over(out["27"], out["28"])
    out["30"] = RATE_RETAIL_WHOLESALE if rate_class == "retail_wholesale" else RATE_STANDARD
    out["31"] = rounded(out["29"] * out["30"], 2)
    out["32"] = rounded(Decimal(str(credits or "0")), 2)
    if not 0 <= out["32"] <= rounded(out["31"] / 2, 2):
        raise refuse('State TX Report', 'n/a', "Texas item 32: credits cannot be more than 50% of the tax due.", "Texas item 32: credits cannot be more than 50% of the tax due.")
    out["33"] = out["31"] - out["32"]
    out["34"], out["35"] = ZERO, out["33"]
    _payment(out, "35")
    return out


def compute_tx_05_169(*, revenue=None, receipts=None, period_days=365, reviewed=False):
    """EZ computation: total revenue x factor x 0.331%; no margin deduction and no credits.

    Item 14 is rounded to whole dollars even though the form labels it "(Dollars and cents)"; item 15 is
    0.331% of item 14. Review against the official 05-169 instructions if cents are needed on item 14.
    """
    require_state_package("TX")
    reviewed_only("Texas", "Form 05-169", reviewed)
    out = {}
    _revenue(out, revenue, period_days)
    if out["annualized_revenue"] > EZ_REVENUE_LIMIT_2025:
        raise refuse('State TX Report', 'n/a', "Texas EZ computation is for annualized total revenue of $20,000,000 or less.", "Texas EZ computation is for annualized total revenue of $20,000,000 or less.")
    entered = read("Texas", receipts, RECEIPTS)
    out["11"], out["12"] = entered["24"], entered["25"]
    out["13"] = apportionment_factor(out["11"], out["12"])
    out["14"] = times(out["10"], out["13"])
    out["15"] = rounded(out["14"] * RATE_EZ, 2)
    out["16"], out["17"] = ZERO, out["15"]
    _payment(out, "17")
    return out
