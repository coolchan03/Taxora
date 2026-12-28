"""Schedule K-1 (Form 1041) 2025 boxes 9, 10 and 11 by beneficiary: directly apportioned
deductions, estate tax deduction, and final-year deductions and carryovers.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f1041sk1--2025.pdf: box 9 "Directly apportioned deductions", box 10 "Estate tax deduction",
    box 11 "Final year deductions" with codes A-F (A and B excess deductions on termination;
    C and D unused capital loss; E and F NOL carryover).
  i1041sk1--2025.pdf: "Box 9--Directly Apportioned Deductions", "Box 11, Code A", "Box 11, Code B",
    "Box 11, Codes C and D", "Box 11, Codes E and F".

Each beneficiary's amount is an entry; the module requires that the beneficiaries' amounts add up
to the trust's total for that box (an unallocated or over-allocated amount is refused, nothing is
forced to tie). Box 11 is allowed only in the final year (item E checked).

Refused (ValueError): a negative amount, a beneficiary with no entry where a total is given, a
box total that doesn't tie, a box 11 code outside A-F, box 11 used without item E, and
inconsistent coded box detail (boxes 9, 12, 13 and 14 are handled by
taxora.form1041_k1_coded_boxes and attached under "coded"; box 9 single amounts must equal the
beneficiary's box 9 code sum when both are given).
"""
from decimal import Decimal

from taxora.form1041_k1_coded_boxes import coded_boxes
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
BOX11_CODES = ("A", "B", "C", "D", "E", "F")


def _amt(label, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Schedule K-1 (Form 1041) entry: {label}.", f"Missing Schedule K-1 (Form 1041) entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 (Form 1041) {label} can't be negative.", f"Schedule K-1 (Form 1041) {label} can't be negative.")
    return amount


def _tie(label, by_beneficiary, total):
    if not by_beneficiary:
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 {label} needs beneficiary amounts; enter 0.00 for each.", f"Schedule K-1 {label} needs beneficiary amounts; enter 0.00 for each.")
    amounts = {b: _amt(f"{label} for {b}", a) for b, a in by_beneficiary.items()}
    if sum(amounts.values(), ZERO) != _amt(f"{label} total", total):
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 {label}: beneficiary amounts must add up to the trust's "
                         "total for the box.", f"Schedule K-1 {label}: beneficiary amounts must add up to the trust's "
                         "total for the box.")
    return amounts


def direct_boxes(*, box9_total=None, box9_by_beneficiary=None, box10_total, box10_by_beneficiary,
                 final_year, box11_totals=None, box11_by_beneficiary=None, reviewed,
                 coded_totals=None, coded_by_beneficiary=None, box9_activity_statement=None):
    """Return {beneficiary: {"9": amount, "10": amount, "11": {code: amount}}}.

    box11_totals: {code: total} and box11_by_beneficiary: {code: {beneficiary: amount}}; only when
    final_year is True. Codes not given are not reported.

    Optional coded boxes 9, 12, 13 and 14 (coded_totals and coded_by_beneficiary, plus the box 9
    activity statement rows) are validated through taxora.form1041_k1_coded_boxes and attached to
    each beneficiary under "coded". When box 9 code detail is given and box9_total /
    box9_by_beneficiary are omitted, the box 9 single amount is the sum of each beneficiary's
    box 9 codes; if both are given they must agree.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "Schedule K-1 (Form 1041) boxes 9-11 require an explicitly reviewed input set.", "Schedule K-1 (Form 1041) boxes 9-11 require an explicitly reviewed input set.")
    coded = None
    if coded_totals is not None or coded_by_beneficiary is not None:
        if coded_totals is None or coded_by_beneficiary is None:
            raise refuse('Form 1041', 'n/a', "Coded boxes need both totals and beneficiary amounts.", "Coded boxes need both totals and beneficiary amounts.")
        coded = coded_boxes(totals=coded_totals, by_beneficiary=coded_by_beneficiary,
                            reviewed=reviewed, box9_activity_statement=box9_activity_statement)
    elif box9_activity_statement is not None:
        raise refuse('Form 1041', 'n/a', "Box 9 activity statement rows need coded box 9 detail.", "Box 9 activity statement rows need coded box 9 detail.")
    box9_from_codes = None
    if coded is not None:
        if any("9" in boxes for boxes in coded.values()):
            box9_from_codes = {b: sum(boxes.get("9", {}).values(), ZERO) for b, boxes in coded.items()}
    if box9_total is None and box9_by_beneficiary is None:
        if box9_from_codes is None:
            raise refuse('Form 1041', 'n/a', "Schedule K-1 box 9 needs a total and beneficiary amounts.", "Schedule K-1 box 9 needs a total and beneficiary amounts.")
        box9_total = sum(box9_from_codes.values(), ZERO)
        box9_by_beneficiary = box9_from_codes
    elif box9_total is None or box9_by_beneficiary is None:
        raise refuse('Form 1041', 'n/a', "Schedule K-1 box 9 needs both its total and beneficiary amounts.", "Schedule K-1 box 9 needs both its total and beneficiary amounts.")
    b9 = _tie("box 9", box9_by_beneficiary, box9_total)
    if coded is not None and set(coded) != set(b9):
        raise refuse('Form 1041', 'n/a', "Coded boxes must list the same beneficiaries as boxes 9 and 10.", "Coded boxes must list the same beneficiaries as boxes 9 and 10.")
    if box9_from_codes is not None:
        if set(box9_from_codes) != set(b9) or any(box9_from_codes[b] != b9[b] for b in b9):
            raise refuse('Form 1041', 'n/a', "Box 9 single amounts must equal the sum of box 9 code detail for each beneficiary.", "Box 9 single amounts must equal the sum of box 9 code detail for each beneficiary.")
    b10 = _tie("box 10", box10_by_beneficiary, box10_total)
    if set(b9) != set(b10):
        raise refuse('Form 1041', 'n/a', "Boxes 9 and 10 must list the same beneficiaries.", "Boxes 9 and 10 must list the same beneficiaries.")
    out = {b: {"9": b9[b], "10": b10[b], "11": {}} for b in b9}

    box11_totals = box11_totals or {}
    box11_by_beneficiary = box11_by_beneficiary or {}
    if box11_totals or box11_by_beneficiary:
        if final_year is not True:
            raise refuse('Form 1041', 'n/a', "Box 11 final-year amounts need item E (final Form 1041) checked.", "Box 11 final-year amounts need item E (final Form 1041) checked.")
    for code in set(box11_totals) | set(box11_by_beneficiary):
        if code not in BOX11_CODES:
            raise refuse('Form 1041', 'n/a', f"Schedule K-1 box 11 code {code} isn't built here; refused.", f"Schedule K-1 box 11 code {code} isn't built here; refused.")
        if code not in box11_totals or code not in box11_by_beneficiary:
            raise refuse('Form 1041', 'n/a', f"Box 11 code {code} needs both its total and beneficiary amounts.", f"Box 11 code {code} needs both its total and beneficiary amounts.")
        per = _tie(f"box 11 code {code}", box11_by_beneficiary[code], box11_totals[code])
        if set(per) != set(out):
            raise refuse('Form 1041', 'n/a', f"Box 11 code {code} must list every beneficiary in boxes 9 and 10.", f"Box 11 code {code} must list every beneficiary in boxes 9 and 10.")
        for b, amount in per.items():
            out[b]["11"][code] = amount
    if coded is not None:
        for b in out:
            out[b]["coded"] = coded[b]
    return out
