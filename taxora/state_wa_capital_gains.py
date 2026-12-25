"""Washington 2025 capital gains tax (long-term gains of individuals). Washington has no personal income tax.

Sources (official web pages of the Department of Revenue, read 2026-12-23; web pages change, so they are cited and not pinned):
  dor.wa.gov/taxes-rates/other-taxes/capital-gains-tax: standard deduction $278,000 per person, couple or domestic partnership; charitable gifts
  over $278,000 are deductible up to $111,000; exempt assets; credits for B&O tax and for tax paid to another jurisdiction.
  Special notice of June 30, 2025, "New tiered rates for Washington's capital gains tax": 7% up to $1,000,000 of taxable gains, 9.9% above.
  Frequently asked questions: short-term losses do not offset; losses from before 2022 and exempt or unallocated losses are added back.
Readings: credits cannot be more than the tax. Spouses filing separately share one standard deduction (enter what the other spouse uses).
Refused: unreviewed input, unknown filing status, a charitable deduction for spouses filing separately (the pages do not say how to share it),
  a spouse's amount above the deduction or on another status, credits above the tax.
Not built: the return itself; it is filed only online through My DOR, so there is no form to print. Penalties and interest.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

STANDARD_DEDUCTION, GIFT_FLOOR, GIFT_LIMIT = Decimal(278000), Decimal(278000), Decimal(111000)
LOW_RATE, HIGH_RATE, TIER = Decimal("0.07"), Decimal("0.099"), Decimal(1000000)
ENTRY_CHOICES = {"filing_status": ("single", "joint", "separate")}
ENTRY_CAPTIONS = {"federal_net_long_term_gain": "Federal net long-term capital gain or loss", "gains_not_allocated": "Gains not allocated to Washington",
                  "exempt_gains": "Exempt gains (real estate, retirement and others)",
                  "losses_added_back": "Losses exempt, not allocated or from before 2022",
                  "family_business_deduction": "Gain on qualified family-owned small business", "charitable_gifts": "Gifts to Washington charities",
                  "business_tax_credit": "B&O tax paid on the same sale", "other_jurisdiction_credit": "Tax paid to another jurisdiction",
                  "standard_deduction_used_by_spouse": "Standard deduction used by spouse (separate returns)"}


def compute_wa_capital_gains(*, filing_status, federal_net_long_term_gain="0", gains_not_allocated=0, exempt_gains=0, losses_added_back=0,
                             family_business_deduction=0, charitable_gifts=0, other_deductions=0, standard_deduction_used_by_spouse=0,
                             business_tax_credit=0, other_jurisdiction_credit=0, payments=0, reviewed=False):
    require_state_package("WA")
    p = "Washington capital gains tax"
    if not reviewed:
        raise refuse('State WA Capital Gains', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if filing_status not in ENTRY_CHOICES["filing_status"]:
        raise refuse('State WA Capital Gains', 'n/a', f"{p}: unknown filing status.", f"{p}: unknown filing status.")
    separate = filing_status == "separate"
    used = nonneg(p, "standard deduction used by spouse", standard_deduction_used_by_spouse)
    gifts = nonneg(p, "charitable gifts", charitable_gifts)
    if used and (not separate or used > STANDARD_DEDUCTION):
        raise refuse('State WA Capital Gains', 'n/a', f"{p}: a spouse's deduction applies only to separate returns and cannot be more than $278,000.", f"{p}: a spouse's deduction applies only to separate returns and cannot be more than $278,000.")
    if separate and gifts > GIFT_FLOOR:
        raise refuse('State WA Capital Gains', 'n/a', f"{p}: the charitable deduction for spouses filing separately is not built.", f"{p}: the charitable deduction for spouses filing separately is not built.")
    s = Sheet(p)
    s["washington_gains"] = (signed(federal_net_long_term_gain) - nonneg(p, "gains not allocated", gains_not_allocated)
                             - nonneg(p, "exempt gains", exempt_gains) + nonneg(p, "losses added back", losses_added_back))
    s["standard_deduction"] = STANDARD_DEDUCTION - used
    s["family_business_deduction"] = nonneg(p, "family business deduction", family_business_deduction)
    s["charitable_deduction"] = min(max(gifts - GIFT_FLOOR, ZERO), GIFT_LIMIT)
    s["other_deductions"] = nonneg(p, "other deductions", other_deductions)
    s["taxable_gains"] = max(s["washington_gains"] - s["standard_deduction"] - s["family_business_deduction"] - s["charitable_deduction"]
                             - s["other_deductions"], ZERO)
    s["tax"] = whole(min(s["taxable_gains"], TIER) * LOW_RATE + max(s["taxable_gains"] - TIER, ZERO) * HIGH_RATE)
    s["credits"] = nonneg(p, "B&O credit", business_tax_credit) + nonneg(p, "other jurisdiction credit", other_jurisdiction_credit)
    if s["credits"] > s["tax"]:
        raise refuse('State WA Capital Gains', 'n/a', f"{p}: credits cannot be more than the tax.", f"{p}: credits cannot be more than the tax.")
    s["tax_after_credits"], s["payments"] = s["tax"] - s["credits"], nonneg(p, "payments", payments)
    s["amount_due"], s["overpayment"] = max(s["tax_after_credits"] - s["payments"], ZERO), max(s["payments"] - s["tax_after_credits"], ZERO)
    return dict(s)
