"""Schedule A (Form 1040-NR) 2025 itemized deductions: lines 1a-8.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f1040nra--2025.pdf: Schedule A lines 1a, 1b, 2-7 and 8 (8 goes to Form 1040-NR line 12).
  i1040nr--2025.pdf, "Instructions for Schedule A (Form 1040-NR)": state and local taxes
    only on income connected with a U.S. trade or business (line 1a); line 1b is the smaller of
    line 1a or $40,000 ($20,000 if married filing separately); gifts to U.S. organizations under
    lines 2-4 (Pub. 526 limits: 30% / 20% of line 11b, gifts of $250+ need an acknowledgment);
    casualty and theft (line 6, Form 4684); line 7 "other" from the instruction list; only
    deductions properly allocated to effectively connected income, except the charitable and
    casualty exceptions; line 1b phase-down thresholds and floor ($500,000 / $250,000 MFS;
    $10,000 / $5,000 MFS).
  i1040sca--2025.pdf, State and Local Tax Deduction Worksheet (lines 1-10): the limit is reduced
    by 30% of the excess over the threshold, not below the floor; for MFS the worksheet halves
    the line 9 limit (so the cap is $20,000 less 15% of the excess over $250,000, floor $5,000).
    The 1040-NR instructions give the thresholds and floor but not the percentage, so the same
    section 164 limit worksheet supplies the 30% rate. Line 1b uses Form 1040-NR line 11b.

Refused (ValueError), never estimated:
  - no reviewed flag. Lines 2-4 and 6 must already be limited under Pub. 526 and allocated to
    effectively connected income by the preparer; this module adds them up and does not check the
    percentage limits.
  - a negative entry; a missing entry (zero must be entered); an unlabeled line 7 item.
Line 8 is the total the form prints on Form 1040-NR line 12 when itemizing.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
CAP = {"single": Decimal("40000.00"), "qss": Decimal("40000.00"), "mfs": Decimal("20000.00")}
PHASE_DOWN_THRESHOLD = {"single": Decimal("500000.00"), "qss": Decimal("500000.00"),
                        "mfs": Decimal("250000.00")}
PHASE_DOWN_RATE = Decimal("0.30")
PHASE_DOWN_CEILING = Decimal("40000.00")
PHASE_DOWN_FLOOR = Decimal("10000.00")
REQUIRED = ("1a", "2", "3", "4", "6")


def _amt(label, value):
    if value is None:
        raise refuse('Form 1040NR', 'n/a', f"Missing Schedule A (Form 1040-NR) entry: {label}.", f"Missing Schedule A (Form 1040-NR) entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 1040NR', 'n/a', f"Schedule A (Form 1040-NR) {label} can't be negative.", f"Schedule A (Form 1040-NR) {label} can't be negative.")
    return amount


def schedule_a(*, filing_status, line11b, entries, other_items=(), reviewed):
    """Schedule A (Form 1040-NR) lines 1a-8.

    filing_status: "single", "qss" or "mfs" (other statuses are refused).
    line11b: Form 1040-NR line 11b, used only for the line 1b threshold.
    entries: amounts for "1a", "2", "3", "4", "6" (each required; enter 0.00 when none).
    other_items: line 7 items as (label, amount) pairs; the label names the item from the
        instruction list and is required.
    reviewed: must be True.
    """
    if reviewed is not True:
        raise refuse('Form 1040NR', 'n/a', "Schedule A (Form 1040-NR) requires an explicitly reviewed input set.", "Schedule A (Form 1040-NR) requires an explicitly reviewed input set.")
    if filing_status not in CAP:
        raise refuse('Form 1040NR', 'n/a', "Schedule A (Form 1040-NR) here covers single, qss and mfs; refused.", "Schedule A (Form 1040-NR) here covers single, qss and mfs; refused.")
    missing = [k for k in REQUIRED if entries.get(k) is None]
    if missing:
        raise refuse('Form 1040NR', 'n/a', f"Missing Schedule A (Form 1040-NR) entries: {missing}.", f"Missing Schedule A (Form 1040-NR) entries: {missing}.")
    extra = set(entries) - set(REQUIRED)
    if extra:
        raise refuse('Form 1040NR', 'n/a', f"Unknown Schedule A (Form 1040-NR) lines: {sorted(extra)}.", f"Unknown Schedule A (Form 1040-NR) lines: {sorted(extra)}.")

    l11b = _amt("line 11b", line11b)
    v = {k: _amt(f"line {k}", entries[k]) for k in REQUIRED}

    threshold = PHASE_DOWN_THRESHOLD[filing_status]
    excess = max(ZERO, l11b - threshold)
    reduction = (excess * PHASE_DOWN_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    line9 = max(PHASE_DOWN_CEILING - reduction, PHASE_DOWN_FLOOR)
    allowed_cap = (line9 / 2) if filing_status == "mfs" else line9
    allowed_cap = allowed_cap.quantize(CENT, rounding=ROUND_HALF_UP)
    l1b = min(v["1a"], allowed_cap)
    l5 = v["2"] + v["3"] + v["4"]

    l7_total = ZERO
    items = []
    for label, amount in other_items:
        if not str(label).strip():
            raise refuse('Form 1040NR', '7', "Schedule A (Form 1040-NR) line 7 item needs a label.", "Schedule A (Form 1040-NR) line 7 item needs a label.")
        a = _amt(f"line 7 item {label}", amount)
        items.append({"label": str(label).strip(), "amount": a})
        l7_total += a

    l8 = l1b + l5 + v["6"] + l7_total
    return {"1a": v["1a"], "1b": l1b, "2": v["2"], "3": v["3"], "4": v["4"], "5": l5,
            "6": v["6"], "7_items": items, "7": l7_total,
            "8": l8.quantize(CENT, rounding=ROUND_HALF_UP),
            "filing_status": filing_status, "line11b": l11b,
            "line1b_phase_down": {"threshold": threshold, "excess": excess,
                                  "reduction": reduction, "allowed_cap": allowed_cap}}
