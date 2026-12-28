"""Schedule OI (Form 1040-NR) 2025 Other Information: required answers, their dependencies, and the item L
treaty-exempt income total.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f1040nro--2025.pdf. "Answer all questions."
  Items A and B (countries), C, D1, D2, F, I, J, K, L2, L3 (Yes or No), E (visa type or status), G (dates
  entered and left, or Canada or Mexico commuter), H (days present in 2023, 2024 and 2025), L1 rows (country,
  treaty article, months claimed in prior years, exempt income) and L1(e) = total of column (d), which the
  form says to enter on Form 1040-NR line 1k.
  Dependencies: F Yes needs the date and nature of the change; I Yes needs the latest year and form number;
  J Yes needs the grantor trust follow-up answer; K Yes needs the alternative-method answer; any L1 row
  needs L2 and L3 answered (L3 Yes: the Competent Authority letter is attached, not checked here); M1 and M2
  can't both be checked.
Refused (ValueError): an unanswered question, a Yes without its follow-up, days present outside 0-366, an
exit date before its entry date or outside 2025, overlapping stays, a non-numeric or negative exempt amount,
a treaty row without country and article, M1 and M2 together, an unreviewed input set.
Not built: the substantial presence test and the closer connection analysis (answers H and G are recorded,
not tested), treaty article checks, and Form 8833. The return module still refuses treaty-exempt income on
line 1k (no reviewed treaty table); the L(e) total is computed here for the schedule only.
"""
from datetime import date
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
YES_NO = ("C", "D1", "D2", "F", "I", "J", "K", "L2", "L3")


def _yn(label, value):
    if value is not True and value is not False:
        raise refuse('Form 1040NR', 'n/a', f"Schedule OI item {label} needs an explicit Yes or No.", f"Schedule OI item {label} needs an explicit Yes or No.")
    return value


def _req(label, value):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise refuse('Form 1040NR', 'n/a', f"Schedule OI item {label} must be answered.", f"Schedule OI item {label} must be answered.")
    return value


def schedule_oi(*, answers, stays, days_present, treaty_rows, m1=False, m2=False, reviewed):
    """answers: {"A","B","E", yes/no items, and follow-ups "F_detail","I_detail","J_followup",
    "K_alt_method"}; stays: list of (entered, departed) dates, or "canada"/"mexico" commuter;
    days_present: {2023, 2024, 2025}; treaty_rows: [{"country","article","months","amount"}]."""
    if reviewed is not True:
        raise refuse('Form 1040NR', 'n/a', "Schedule OI requires an explicitly reviewed input set.", "Schedule OI requires an explicitly reviewed input set.")
    out = {}
    for k in ("A", "B", "E"):
        out[k] = _req(k, answers.get(k))
    for k in YES_NO:
        out[k] = _yn(k, answers.get(k))
    if out["F"]:
        _req("F (date and nature of the change)", answers.get("F_detail"))
    if out["I"]:
        _req("I (latest year and form number)", answers.get("I_detail"))
    if out["J"]:
        _yn("J (trust follow-up)", answers.get("J_followup"))
    if out["K"]:
        _yn("K (alternative method)", answers.get("K_alt_method"))
    if m1 and m2:
        raise refuse('Form 1040NR', 'n/a', "Schedule OI items M1 and M2 can't both be checked.", "Schedule OI items M1 and M2 can't both be checked.")
    if stays in ("canada", "mexico"):
        out["G"] = stays
    else:
        if not isinstance(stays, list) or not stays:
            raise refuse('Form 1040NR', 'n/a', "Schedule OI item G: list the dates entered and left, or choose Canada or "
                             "Mexico.", "Schedule OI item G: list the dates entered and left, or choose Canada or "
                             "Mexico.")
        last = None
        for entered, left in sorted(stays):
            if not (isinstance(entered, date) and isinstance(left, date)):
                raise refuse('Form 1040NR', 'n/a', "Schedule OI item G: use dates.", "Schedule OI item G: use dates.")
            if left < entered:
                raise refuse('Form 1040NR', 'n/a', "Schedule OI item G: a departure can't be before its entry.", "Schedule OI item G: a departure can't be before its entry.")
            if entered.year != 2025 and left.year != 2025:
                raise refuse('Form 1040NR', 'n/a', "Schedule OI item G lists 2025 entries and departures.", "Schedule OI item G lists 2025 entries and departures.")
            if last is not None and entered <= last:
                raise refuse('Form 1040NR', 'n/a', "Schedule OI item G: stays overlap.", "Schedule OI item G: stays overlap.")
            last = left
        out["G"] = len(stays)
    if set(days_present) != {2023, 2024, 2025}:
        raise refuse('Form 1040NR', 'n/a', "Schedule OI item H needs days present for 2023, 2024 and 2025.", "Schedule OI item H needs days present for 2023, 2024 and 2025.")
    for y, d in days_present.items():
        if not isinstance(d, int) or not 0 <= d <= 366:
            raise refuse('Form 1040NR', 'n/a', f"Schedule OI item H days for {y} must be a whole number from 0 to 366.", f"Schedule OI item H days for {y} must be a whole number from 0 to 366.")
    out["H"] = dict(days_present)
    total = ZERO
    for r in treaty_rows:
        _req("L1 country", r.get("country"))
        _req("L1 treaty article", r.get("article"))
        months = r.get("months")
        if not isinstance(months, int) or months < 0:
            raise refuse('Form 1040NR', 'n/a', "Schedule OI item L1 column (c) needs a whole number of months.", "Schedule OI item L1 column (c) needs a whole number of months.")
        amt = money(str(r.get("amount")))
        if amt < ZERO:
            raise refuse('Form 1040NR', 'n/a', "Schedule OI item L1 column (d) can't be negative.", "Schedule OI item L1 column (d) can't be negative.")
        total += amt
    out["L1_total"] = total
    out["line_1k"] = total
    out["M"] = "M1" if m1 else ("M2" if m2 else None)
    return out
