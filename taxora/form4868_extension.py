"""Form 4868 (2025), Application for Automatic Extension of Time To File: Part II lines 4-9 and the extended due dates.

Sources (pinned): f4868--2025, data/irs-v1b-sources-sha256.json.
  line 6 = line 4 - line 5 (balance due, not below zero); line 7 = amount paid with the extension (entered, at most any amount);
  extension: file by April 15, 2026 for a 2025 calendar-year return; the extended due date is October 15, 2026 (six months);
  a U.S. citizen or resident out of the country on the due date (line 8) gets an automatic two-month extension to June 15, 2026
  without filing; a Form 1040-NR filer with no wages subject to withholding (line 9) has a June 15, 2026 due date.
Refused (ValueError): fiscal-year filers (the due date comes from the beginning date); negative amounts; line 7 above the balance
due plus any estimated overpayment is allowed, so only negative values are refused; an unreviewed input.
Interest still runs on tax unpaid after the original due date; this module doesn't compute it.
Not built: fiscal-year dates, the address table, electronic payment confirmation numbers.
"""
from datetime import date
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 4868', 'n/a', f"Form 4868 {label} cannot be negative.", f"Form 4868 {label} cannot be negative.")
    return m


def extension(*, estimated_total_tax, total_payments, amount_paying="0", out_of_country=False, form_1040nr_no_wages=False,
              fiscal_year=False, reviewed):
    if reviewed is not True:
        raise refuse('Form 4868', 'n/a', "Form 4868 requires an explicitly reviewed input set.", "Form 4868 requires an explicitly reviewed input set.")
    if fiscal_year:
        raise refuse('Form 4868', 'n/a', "Form 4868 fiscal-year filers are not built.", "Form 4868 fiscal-year filers are not built.")
    l4, l5, l7 = _a("line 4", estimated_total_tax), _a("line 5", total_payments), _a("line 7", amount_paying)
    original = date(2026, 6, 15) if form_1040nr_no_wages else date(2026, 4, 15)
    return {"line4": l4, "line5": l5, "line6": max(ZERO, l4 - l5), "line7": l7, "original_due_date": original,
            "automatic_out_of_country_date": date(2026, 6, 15) if out_of_country else None,
            "extended_due_date": date(2026, 10, 15)}
