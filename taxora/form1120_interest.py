"""Form 8990 (2025) business interest limit wired to Form 1120 page 1 line 18 (calculation only).

Sources: f8990--2025.pdf (sha256 60eb4a97...cef7eaf5) and i8990--122025.pdf (Rev. 12-2025,
sha256 001d2a9c...de19a2f3), figured by `taxora/business_interest_8990.form8990`:
  - Line 6 tentative taxable income is "computed as though all of the business interest expense
    is otherwise allowable" and without prior-year disallowed carryforwards (i8990, Tentative
    taxable income). So page 1 is figured twice: first with all of this year's business interest
    on line 18 (its line 30 is Form 8990 line 6, with the charitable limit and NOL deduction that
    page gives), then with line 18 = Form 8990 line 30, the allowed deduction.
  - Line 8 adds back the business interest in line 6 (this year's interest and floor plan
    interest), line 9 the line 29a NOL deduction in line 6, line 18 takes off the business
    interest income in line 6 (Form 8990 line 23); line 20 includes floor plan interest.
  - Line 11 (depreciation, amortization, depletion of a trade or business; added back again for
    2025) defaults to page 1 lines 20 + 21; enter it when depreciation sits in cost of goods sold
    or amortization sits in other deductions.
  - Line 31 is the disallowed business interest carried to 2026.
Bounded: all business interest is on line 18 (no farming or rental interest elsewhere, so no
proportional split), no pass-through or CFC items (lines 3, 12, 14, 15, 19, 24 refused), no
Form 8993 section 250 deduction alongside a binding limit. Interest of an excepted trade or
business isn't business interest; give it as excepted_interest_expense and it goes on line 18
unlimited.
"""
from decimal import Decimal

from taxora.business_interest_8990 import form8990
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
KEYS = {"current_business_interest", "floor_plan_interest", "carryforward_from_2024",
        "business_interest_income", "excepted_interest_expense", "avg_gross_receipts",
        "tax_shelter", "adjustments"}
AUTO = {"8": "business interest in line 6", "9": "the line 29a NOL deduction",
        "18": "business interest income"}
REFUSED = {"12", "14", "15", "19"}


def _amount(raw, key):
    value = money(raw[key])
    if value < 0:
        raise refuse('Form 1120', 'n/a', f"form_8990 {key} cannot be negative.", f"form_8990 {key} cannot be negative.")
    return value


def limit(raw, run_page):
    """run_page(line18_text) -> page 1 result. Returns (final result, Form 8990 detail)."""
    if type(raw) is not dict or set(raw) != KEYS:
        raise refuse('Form 1120', 'n/a', f"form_8990 needs exactly: {', '.join(sorted(KEYS))}.", f"form_8990 needs exactly: {', '.join(sorted(KEYS))}.")
    bie = _amount(raw, "current_business_interest")
    fp = _amount(raw, "floor_plan_interest")
    cf = _amount(raw, "carryforward_from_2024")
    bii = _amount(raw, "business_interest_income")
    excepted = _amount(raw, "excepted_interest_expense")
    adjustments = raw["adjustments"]
    if type(adjustments) is not dict:
        raise refuse('Form 1120', 'n/a', "form_8990 adjustments must be an object keyed by Form 8990 line.", "form_8990 adjustments must be an object keyed by Form 8990 line.")
    for line in adjustments:
        if line in AUTO:
            raise refuse('Form 1120', 'see message', f"Form 8990 line {line} ({AUTO[line]}) is figured from page 1; don't enter it.", f"Form 8990 line {line} ({AUTO[line]}) is figured from page 1; don't enter it.")
        if line in REFUSED:
            raise refuse('Form 1120', 'see message', f"Form 8990 line {line} (pass-through or S corporation items) isn't built for Form 1120.", f"Form 8990 line {line} (pass-through or S corporation items) isn't built for Form 1120.")
    try:
        first = run_page(f"{bie + fp + excepted:.2f}")
    except ValueError as exc:
        raise refuse('Form 1120', '6', f"Form 8990 line 6 (page 1 with all business interest): {exc}", f"Form 8990 line 6 (page 1 with all business interest): {exc}") from None
    adj = dict(adjustments)
    adj["8"] = f"{bie + fp:.2f}"
    adj["9"] = f"{first['29a']:.2f}"
    adj["18"] = f"{bii:.2f}"
    if "11" not in adj:
        adj["11"] = f"{first['20'] + first['21']:.2f}"
    figured = form8990(current_bie=f"{bie:.2f}", carryforward=f"{cf:.2f}",
                       taxable_income=f"{first['30']:.2f}", avg_gross_receipts=raw["avg_gross_receipts"],
                       bii=f"{bii:.2f}", floor_plan=f"{fp:.2f}", adjustments=adj,
                       tax_shelter=raw["tax_shelter"])
    allowed = money(figured["line30"])
    final = run_page(f"{allowed + excepted:.2f}")
    if allowed != bie + fp + cf and (final.get("form_8993") is not None
                                     or final.get("schedule_c") is not None):
        raise refuse('Form 1120', '6', "A binding Form 8990 limit with Schedule C or Form 8993 special deductions "
                         "isn't built (their taxable income limits change with line 6); enter line 18 "
                         "reviewed.", "A binding Form 8990 limit with Schedule C or Form 8993 special deductions "
                         "isn't built (their taxable income limits change with line 6); enter line 18 "
                         "reviewed.")
    detail = {"lines": figured["lines"], "small_business": figured["small_business"],
              "line18": allowed + excepted, "carryforward_to_2026": money(figured["line31"]),
              "excepted_interest_expense": excepted}
    return final, detail
