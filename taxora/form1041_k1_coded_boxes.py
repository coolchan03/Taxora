"""Schedule K-1 (Form 1041) 2025 coded boxes 9, 12, 13 and 14 by beneficiary.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f1041sk1--2025.pdf page 2 code list:
    box 9  A Depreciation, B Depletion, C Amortization (directly apportioned deductions);
    box 12 A-J alternative minimum tax items;
    box 13 A-T and ZZ credits and credit recapture;
    box 14 A-M and ZZ other information.
  i1041sk1--2025.pdf: "Box 9--Directly Apportioned Deductions" (the fiduciary must attach a
    statement showing depreciation, depletion and amortization directly apportioned to the
    beneficiary for each activity reported in boxes 5 through 8), "Box 12--Alternative Minimum
    Tax Items", "Box 13--Credits and Credit Recapture" and "Box 14--Other Information".

Each code's beneficiary amounts are entries and must add up to the trust's total for that
code. Box 9 code detail must be supported by activity statement rows whose per-beneficiary,
per-code sums equal the box 9 allocations; the statement rows are validated, not generated.

Refused (ValueError): a box or code that is not on the printed 2025 form, an unsupported code
(such as a code the instructions leave to a statement only), a negative or missing amount, a
beneficiary set that differs between codes, a code total that does not tie, box 9 activity
rows that do not tie, an unreviewed input set.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
BOX_CODES = {
    "9": {"A": "Depreciation", "B": "Depletion", "C": "Amortization"},
    "12": {"A": "Adjustment for minimum tax purposes",
           "B": "AMT adjustment attributable to qualified dividends",
           "C": "AMT adjustment attributable to net short-term capital gain",
           "D": "AMT adjustment attributable to net long-term capital gain",
           "E": "AMT adjustment attributable to unrecaptured section 1250 gain",
           "F": "AMT adjustment attributable to 28% rate gain",
           "G": "Accelerated depreciation", "H": "Depletion", "I": "Amortization",
           "J": "Exclusion items"},
    "13": {**{c: c for c in "ABCDEFGHIJKLMNOPQRST"}, "ZZ": "Other credits"},
    "14": {**{c: c for c in "ABCDEFGHIJKLM"}, "ZZ": "Other information"},
}


def _amt(label, value):
    if value is None or isinstance(value, bool):
        raise refuse('Form 1041', 'n/a', f"Missing Schedule K-1 (Form 1041) entry: {label}.", f"Missing Schedule K-1 (Form 1041) entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 (Form 1041) {label} can't be negative.", f"Schedule K-1 (Form 1041) {label} can't be negative.")
    return amount


def _tie(label, by_beneficiary, total):
    if not isinstance(by_beneficiary, dict) or not by_beneficiary:
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 {label} needs beneficiary amounts; enter 0.00 for each.", f"Schedule K-1 {label} needs beneficiary amounts; enter 0.00 for each.")
    amounts = {b: _amt(f"{label} for {b}", a) for b, a in by_beneficiary.items()}
    if any(not isinstance(b, str) or not b for b in amounts):
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 {label}: beneficiary names must be non-empty strings.", f"Schedule K-1 {label}: beneficiary names must be non-empty strings.")
    if sum(amounts.values(), ZERO) != _amt(f"{label} total", total):
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 {label}: beneficiary amounts must add up to the "
                         "trust's total for the code.", f"Schedule K-1 {label}: beneficiary amounts must add up to the "
                         "trust's total for the code.")
    return amounts


def _activity_rows(rows, allocations):
    if not isinstance(rows, list) or not rows:
        raise refuse('Form 1041', 'n/a', "Box 9 code detail needs the activity statement rows required by the "
                         "form note (activity, code, beneficiary, amount).", "Box 9 code detail needs the activity statement rows required by the "
                         "form note (activity, code, beneficiary, amount).")
    expected = {(code, b): a for code, per in allocations.items() for b, a in per.items()}
    seen = {}
    for i, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or set(row) != {"activity", "code", "beneficiary", "amount"}:
            raise refuse('Form 1041', 'n/a', f"Box 9 activity statement row {i} must have exactly activity, "
                             "code, beneficiary and amount.", f"Box 9 activity statement row {i} must have exactly activity, "
                             "code, beneficiary and amount.")
        activity = row["activity"]
        if not isinstance(activity, str) or not activity.strip() or len(activity) > 100:
            raise refuse('Form 1041', 'n/a', f"Box 9 activity statement row {i}: give the activity name.", f"Box 9 activity statement row {i}: give the activity name.")
        code, beneficiary = row["code"], row["beneficiary"]
        if code not in BOX_CODES["9"]:
            raise refuse('Form 1041', 'n/a', f"Box 9 activity statement row {i}: code {code!r} is not A, B or C.", f"Box 9 activity statement row {i}: code {code!r} is not A, B or C.")
        key = (code, beneficiary)
        if key not in expected:
            raise refuse('Form 1041', 'n/a', f"Box 9 activity statement row {i}: {beneficiary!r} has no box 9 "
                             f"code {code} allocation.", f"Box 9 activity statement row {i}: {beneficiary!r} has no box 9 "
                             f"code {code} allocation.")
        seen[key] = seen.get(key, ZERO) + _amt(
            f"box 9 activity statement row {i} amount", row["amount"])
    for key, amount in expected.items():
        if seen.get(key, ZERO) != amount:
            raise refuse('Form 1041', 'n/a', f"Box 9 activity statement for beneficiary {key[1]!r} code {key[0]} "
                             f"adds up to {seen.get(key, ZERO)}, not the box 9 allocation {amount}.", f"Box 9 activity statement for beneficiary {key[1]!r} code {key[0]} "
                             f"adds up to {seen.get(key, ZERO)}, not the box 9 allocation {amount}.")


def coded_boxes(*, totals, by_beneficiary, reviewed, box9_activity_statement=None):
    """Allocate coded boxes 9, 12, 13 and 14 and return {beneficiary: {box: {code: amount}}}.

    totals: {box: {code: total}}; by_beneficiary: {box: {code: {beneficiary: amount}}}.
    Only boxes and codes entered are reported; codes that are not given are not reported.
    box9_activity_statement: list of activity statement rows, required when box 9 is given.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "Schedule K-1 (Form 1041) coded boxes require an explicitly reviewed input set.", "Schedule K-1 (Form 1041) coded boxes require an explicitly reviewed input set.")
    if not isinstance(totals, dict) or not isinstance(by_beneficiary, dict):
        raise refuse('Form 1041', 'n/a', "Coded box totals and beneficiary amounts must be dicts.", "Coded box totals and beneficiary amounts must be dicts.")
    known_boxes = set(BOX_CODES)
    extra_boxes = set(totals) - known_boxes
    if extra_boxes or set(by_beneficiary) - known_boxes:
        raise refuse('Form 1041', 'n/a', f"Unsupported Schedule K-1 coded boxes: {sorted(set(totals) | set(by_beneficiary) - known_boxes)}.", f"Unsupported Schedule K-1 coded boxes: {sorted(set(totals) | set(by_beneficiary) - known_boxes)}.")
    out = {}
    beneficiaries = None
    box9_alloc = None
    for box in ("9", "12", "13", "14"):
        box_totals = totals.get(box) or {}
        box_by = by_beneficiary.get(box) or {}
        if not isinstance(box_totals, dict) or not isinstance(box_by, dict):
            raise refuse('Form 1041', 'n/a', f"Box {box} totals and beneficiary amounts must be dicts keyed by code.", f"Box {box} totals and beneficiary amounts must be dicts keyed by code.")
        if set(box_totals) != set(box_by):
            raise refuse('Form 1041', 'n/a', f"Box {box}: every code needs both its total and beneficiary amounts.", f"Box {box}: every code needs both its total and beneficiary amounts.")
        for code in box_totals:
            if code not in BOX_CODES[box]:
                raise refuse('Form 1041', 'n/a', f"Schedule K-1 box {box} code {code!r} is not on the 2025 form; refused.", f"Schedule K-1 box {box} code {code!r} is not on the 2025 form; refused.")
        for code in sorted(box_totals):
            per = _tie(f"box {box} code {code}", box_by[code], box_totals[code])
            if beneficiaries is None:
                beneficiaries = set(per)
            elif set(per) != beneficiaries:
                raise refuse('Form 1041', 'n/a', f"Box {box} code {code} must list the same beneficiaries as the "
                                 "other coded boxes.", f"Box {box} code {code} must list the same beneficiaries as the "
                                 "other coded boxes.")
            for b, amount in per.items():
                out.setdefault(b, {}).setdefault(box, {})[code] = amount
            if box == "9":
                box9_alloc = (box9_alloc or {})
                box9_alloc[code] = per
    if beneficiaries is None:
        raise refuse('Form 1041', 'n/a', "No coded Schedule K-1 boxes were given; refused.", "No coded Schedule K-1 boxes were given; refused.")
    if box9_alloc is not None:
        _activity_rows(box9_activity_statement, box9_alloc)
    return out
