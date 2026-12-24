"""Form 8752 (Rev. December 2025), Required Payment or Refund Under Section 7519, for a partnership or S
corporation with a section 444 election, applicable election years beginning in 2025.

Sources (niche manifest): f8752 Rev. 12-2025 and i8752 (Dec. 2025), irs.gov/pub/irs-pdf, read 2026-12-24.
  - Item B: in the entity's first tax year, lines 1-10 are skipped and line 11 is -0-; item C (a terminating
    event): lines 1-9a are skipped, line 9b is -0-, lines 10-12 are completed.
  - Line 1: base year net income, not below zero; for a short base year, increased by the line 2 payments and
    multiplied by 12 over its months ("Carry out the ratio to at least 3 decimal places", here 3).
  - Line 3: months in the deferral period over 12 as a percentage, "at least the nearest tenth of a percent",
    here a tenth. The deferral period runs from the beginning of the elected year to the close of the first
    required year ending within it (a November 1 year for a calendar required year: 2 months).
  - Lines 4 and 5 multiply lines 1 and 2 by line 3; a short base year skips lines 5 and 6. Line 7: with a
    12-month base year, line 5 less line 6 (not below zero); with a short base year, the applicable payments
    made during the deferral period of the applicable election year. Line 8: line 4 plus line 7 (12-month
    base year) or line 4 less line 7 (short base year), not below zero. Line 9a = line 8 x 38%; line 9b is
    line 9a when it is more than $500 or a prior year's required payment was more than $500, else -0-.
  - Line 10: required payments made for all prior years less refunds received; line 11 = 9b - 10 when 9b is
    larger; line 12a = 10 - 9b when 10 is larger. Due May 15, 2026 for election years beginning in 2025.
Net income for line 1 (the instructions): for a partnership the 2024 Form 1065 Analysis of Net Income (Loss)
line 1 plus the Schedule K line 20c statement items, and for an S corporation the 2024 Form 1120-S Schedule K
line 18 plus the line 17d items; both not below zero. Calculations only; not a printable form.
"""
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 8752"
SOURCES = {"f8752--rev12-2025.pdf": "467d38c0fe560783d26eb134cf688d6532bb2fd5586f149c307de8cb07aa19ba",
           "f8716--rev08-2021.pdf": "17e1caa3de5f71a3f74954f6efee5a02f7ca4576732b1f2cf96fdc39e95b958b",
           "i8752--dec2025.pdf": "183f3fa6410ea2f58c12fb82c4f9182a96bd800748f6dfd3ee73c7ca08bc7714"}
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
KEYS = {"entity", "first_tax_year", "terminating_event", "base_year_net_income", "base_year_months",
        "applicable_payments_base_year", "deferral_months", "applicable_payments_deferral_base_year",
        "applicable_payments_deferral_election_year", "prior_year_payment_over_500", "prior_required_payments",
        "prior_refunds"}


def _fail(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amt(line, value, *, signed=False):
    if isinstance(value, bool) or value is None:
        _fail(line, f"Line {line} needs an amount.", f"Enter line {line} (0.00 for none).")
    try:
        v = money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(line, f"Line {line} must be an amount.", f"Enter line {line} as an amount.")
    if v < 0 and not signed:
        _fail(line, f"Line {line} can't be negative.", f"Enter line {line} as zero or more.")
    return v


def deferral_months(elected_year_begins_month, required_year_ends_month=12):
    """Months from the start of the elected year to the close of the first required year ending in it."""
    for m in (elected_year_begins_month, required_year_ends_month):
        if type(m) is not int or not 1 <= m <= 12:
            _fail("3", "Months are 1 to 12.", "Give the months as numbers.")
    return (required_year_ends_month - elected_year_begins_month) % 12 + 1


def compute(q):
    if type(q) is not dict or set(q) != KEYS:
        _fail("1-12", "Form 8752 needs " + ", ".join(sorted(KEYS)) + ".", "Give every input (0.00 for none).")
    if q["entity"] not in ("partnership", "s_corporation"):
        _fail("A", "Item A is partnership or s_corporation.", "Choose one.")
    for k in ("first_tax_year", "terminating_event", "prior_year_payment_over_500"):
        if type(q[k]) is not bool:
            _fail("B-C", f"{k} must be true or false.", "Answer true or false.")
    if q["first_tax_year"] and q["terminating_event"]:
        _fail("B-C", "Items B and C can't both apply.", "Check only one of them.")
    line10 = max(_amt("10", q["prior_required_payments"]) - _amt("10", q["prior_refunds"]), ZERO)
    lines = {}
    if q["first_tax_year"]:
        return {"lines": {"11": ZERO}, "item_b": True, "due": "2026-05-15", "form": FORM}
    if q["terminating_event"]:
        line9b = ZERO
    else:
        months = q["base_year_months"]
        if type(months) is not int or not 1 <= months <= 12:
            _fail("D", "base_year_months is 1 to 12.", "Give the base year's months.")
        short = months < 12
        dm = q["deferral_months"]
        if type(dm) is not int or not 1 <= dm <= 3:
            _fail("3", "A section 444 deferral period is 1 to 3 months.", "Give the deferral period's months.")
        line2 = _amt("2", q["applicable_payments_base_year"])
        net = _amt("1", q["base_year_net_income"], signed=True)
        if short:
            ratio = (Decimal(12) / Decimal(months)).quantize(Decimal("0.001"), ROUND_HALF_UP)
            line1 = max(((net + line2) * ratio).quantize(CENT, ROUND_HALF_UP), ZERO)
        else:
            ratio = None
            line1 = max(net, ZERO)
        line3 = (Decimal(dm) / Decimal(12) * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)
        line4 = (line1 * line3 / 100).quantize(CENT, ROUND_HALF_UP)
        if short:
            line5 = line6 = None
            line7 = _amt("7", q["applicable_payments_deferral_election_year"])
            line8 = max(line4 - line7, ZERO)
        else:
            line5 = (line2 * line3 / 100).quantize(CENT, ROUND_HALF_UP)
            line6 = _amt("6", q["applicable_payments_deferral_base_year"])
            line7 = max(line5 - line6, ZERO)
            line8 = line4 + line7
        line9a = (line8 * Decimal("0.38")).quantize(CENT, ROUND_HALF_UP)
        line9b = line9a if (line9a > 500 or q["prior_year_payment_over_500"]) else ZERO
        lines.update({"1": line1, "1_ratio": ratio, "2": line2, "3": line3, "4": line4, "5": line5, "6": line6,
                      "7": line7, "8": line8, "9a": line9a})
    lines.update({"9b": line9b, "10": line10, "11": max(line9b - line10, ZERO), "12a": max(line10 - line9b, ZERO)})
    return {"lines": lines, "item_c": q["terminating_event"], "short_base_year": lines.get("5", 0) is None,
            "due": "2026-05-15", "form": FORM}


def form8716_deadline(*, tax_year_begins, tax_year_ends):
    """Form 8716 (Rev. August 2021), When To File: the earlier of the 15th day of the 5th month following the
    month that includes the first day of the elected year, and the due date (without extensions) of the return
    for that year (Forms 1065 and 1120-S: the 15th day of the 3rd month after the year ends). Regulations
    301.9100-2 then allows 12 more months from that original due date. Weekend and holiday days aren't moved."""
    from datetime import date
    try:
        b = date.fromisoformat(tax_year_begins)
        e = date.fromisoformat(tax_year_ends)
    except Exception:
        _fail("8716", "Give the elected year's first and last days as YYYY-MM-DD.", "Enter both dates.")
    if not b < e:
        _fail("8716", "The elected year must end after it begins.", "Check the dates.")

    def fifteenth(y, m, k):
        m = m + k
        return date(y + (m - 1) // 12, (m - 1) % 12 + 1, 15)

    due = min(fifteenth(b.year, b.month, 5), fifteenth(e.year, e.month, 3))
    try:
        extended = due.replace(year=due.year + 1)
    except ValueError:
        extended = due.replace(year=due.year + 1, day=28)
    return {"due": due.isoformat(), "automatic_extension_to": extended.isoformat()}

