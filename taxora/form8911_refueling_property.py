"""Form 8911 (Rev. 12-2025), Alternative Fuel Vehicle Refueling Property Credit: Part I lines 1-3 and Part II lines 4-10.

Sources (pinned): f8911, data/irs-v1b-sources-sha256.json (the posted form is Rev. 12-2025, used for 2025).
  line 3 = line 1 + line 2; line 6c = 6a + 6b; line 7 = line 5 - line 6c, not below zero (stop when zero);
  line 9 = line 7 - line 8, not below zero (stop when zero); line 10 = smaller of line 4 or line 9.
Refused (ValueError): negative amounts; a line 10 limit that binds (line 9 smaller than line 4, which the form sends to the
instructions for the carryforward treatment; those instructions are not pinned); an unreviewed input.
Entered, not computed: the Schedule A (Form 8911) credit totals (lines 1 and 4), partnership/S corporation credit (line 2),
regular tax (5), the allowable credits (6a/6b) and the tentative minimum tax (8).
Not built: Schedule A (Form 8911) credit figuring (30%/6% of cost, per-item caps).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8911', 'n/a', f"Form 8911 {label} cannot be negative.", f"Form 8911 {label} cannot be negative.")
    return m


def refueling_credit(*, schedule_a_part2_credit="0", flow_through_credit="0", schedule_a_part3_credit="0",
                     regular_tax_before_credits="0", foreign_tax_credit="0", other_allowable_credits="0",
                     tentative_minimum_tax="0", reviewed=False):
    if not reviewed:
        raise refuse('Form 8911', 'n/a', "Form 8911 input must be reviewed.", "Form 8911 input must be reviewed.")
    l1, l2 = _a("line 1", schedule_a_part2_credit), _a("line 2", flow_through_credit)
    l3 = l1 + l2
    l4 = _a("line 4", schedule_a_part3_credit)
    l5 = _a("line 5", regular_tax_before_credits)
    l6c = _a("line 6a", foreign_tax_credit) + _a("line 6b", other_allowable_credits)
    l7 = max(ZERO, l5 - l6c)
    l8 = _a("line 8", tentative_minimum_tax)
    l9 = max(ZERO, l7 - l8)
    if l4 > 0 and l9 < l4:
        raise refuse('Form 8911', '10', "Form 8911 line 10: line 9 is smaller than line 4; the instructions' treatment is not pinned.", "Form 8911 line 10: line 9 is smaller than line 4; the instructions' treatment is not pinned.")
    l10 = min(l4, l9)
    return {"line3": l3, "line4": l4, "line5": l5, "line6c": l6c, "line7": l7, "line9": l9, "line10": l10,
            "schedule3_line6j": l10, "form3800_line1s": l3}
