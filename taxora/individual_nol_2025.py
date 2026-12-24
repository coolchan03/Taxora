"""2025 individual NOL deduction for Schedule 1 (Form 1040) line 8a (calculation only).

Source: Instructions for Form 172 (Rev. December 2024, for use with Form 172 Rev. 12-2024 or later),
"NOL deduction limitation" and "How to Claim an NOL Deduction": for tax years beginning after
December 31, 2020, the deduction can't exceed (1) NOLs carried from years beginning before 2018,
plus (2) the lesser of (a) NOLs carried from years beginning after 2017 or (b) 80% of the excess
of taxable income figured without the NOL, QBI (section 199A) and section 250 deductions over the
pre-2018 NOLs. For 2025 Form 1040 that taxable income is line 11 before the NOL less line 12e and
line 13b (the Schedule 1-A deductions); the line 13a QBI deduction is left out.
Bounded, as `nol_vintages` in `taxora/_corporate_nodes/tax_loss_continuity.py`: line 12e and
line 13b must not change with AGI (standard deduction, or itemized deductions with no AGI floor or
phase-out, and no AGI-limited Schedule 1-A amount) because the base is figured once, before the
NOL; the Form 1040 chain also refuses a line 13a QBI deduction and Schedule 1 lines 20-21 (they
depend on income after the NOL); pre-2018 NOLs larger than that base are refused (their carryover needs the Form 172 Part II
modified taxable income worksheet); farming carrybacks aren't built. The carryover to 2026 is the
carryovers less the amount used.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")


def deduction(*, agi_before_nol, line12e, line13b, pre2018_carryover, post2017_carryover,
              deductions_fixed):
    if deductions_fixed is not True:
        raise refuse("Form 1040", "12e, 13b", "Confirm deductions_fixed: lines 12e and 13b don't change with AGI "
                     "(otherwise figure the NOL deduction reviewed).",
                     "Confirm that lines 12e and 13b do not change with AGI, or figure the NOL deduction by review.")
    pre, post = money(pre2018_carryover), money(post2017_carryover)
    if pre < 0 or post < 0:
        raise refuse("Form 1040", 'n/a', "NOL carryovers cannot be negative.", 'Enter the NOL carryovers as zero or more.')
    base = money(agi_before_nol) - money(line12e) - money(line13b)
    if pre > max(base, ZERO):
        raise refuse("Form 1040", "8a", "The pre-2018 NOL is more than taxable income before the NOL; its carryover "
                     "needs the Form 172 Part II worksheet, so enter line 8a reviewed.",
                     "Complete the Form 172 Part II worksheet and enter the reviewed line 8a amount.")
    excess = max(base - pre, ZERO)
    eighty = (excess * Decimal("0.80")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    post_used = min(post, eighty)
    return {"base": base, "limit_80pct": eighty, "pre2018_used": pre, "post2017_used": post_used,
            "deduction": pre + post_used, "pre2018_carryover_out": ZERO,
            "post2017_carryover_out": post - post_used}
