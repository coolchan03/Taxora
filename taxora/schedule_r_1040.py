"""Schedule R (Form 1040) 2025, Credit for the Elderly or the Disabled: Part III lines 10-22.

Built from the pinned 2025 map and printed captions in the repo:
  data/pdf_field_maps/1040sr-2025.json (visually checked pages 1-2,
  sha256 9b1acf56189a88a347d38936e0792552f7466040494b73bf779af17734620b79)
  data/pdf_captions/1040sr-2025.captions.json
Source form: https://www.irs.gov/pub/irs-prior/f1040sr--2025.pdf

Part I is one box, 1 through 9. It fixes the line 10 amount, the line 15 amount, and
whether line 11 (taxable disability income) is completed:

  line 10: box 1, 2, 4, or 7 -> 5,000; box 3, 5, or 6 -> 7,500; box 8 or 9 -> 3,750.
  line 11: box 2, 4, or 9 -> your taxable disability income;
           box 5 -> both spouses' taxable disability income added together;
           box 6 -> 5,000 plus the taxable disability income of the spouse under age 65.
  line 12: smaller of line 10 or line 11 when line 11 is completed; otherwise line 10.
  line 15: box 1 or 2 -> 7,500; box 3, 4, 5, 6, or 7 -> 10,000; box 8 or 9 -> 5,000.
  line 16: line 14 less line 15, not below zero.
  line 17: one-half of line 16 (rounded half-up to cents).
  line 18: line 13c plus line 17.
  line 19: line 12 less line 18, not below zero. Zero means no credit (stop).
  line 20: 15% of line 19 (rounded half-up to cents).
  line 21: the reviewed Credit Limit Worksheet amount, supplied by the caller.
  line 22: smaller of line 20 or line 21; also Schedule 3 (Form 1040) line 6d.

Review-only workpaper. Amounts are exact decimal strings rounded half-up to cents. All facts
come from the caller; nothing is inferred. Missing or unknown boxes, missing inputs, negative
amounts and unreviewed results are refused with a structured diagnostic.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule R (Form 1040)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
HALF = Decimal("0.5")
RATE = Decimal("0.15")

BOXES_10 = {
    1: Decimal("5000"), 2: Decimal("5000"), 3: Decimal("7500"),
    4: Decimal("5000"), 5: Decimal("7500"), 6: Decimal("7500"),
    7: Decimal("5000"), 8: Decimal("3750"), 9: Decimal("3750"),
}
BOXES_15 = {
    1: Decimal("7500"), 2: Decimal("7500"), 3: Decimal("10000"),
    4: Decimal("10000"), 5: Decimal("10000"), 6: Decimal("10000"),
    7: Decimal("10000"), 8: Decimal("5000"), 9: Decimal("5000"),
}
DISABILITY_BOXES = frozenset({2, 4, 5, 6, 9})

SOURCES = {
    "form": "Schedule R (Form 1040) 2025, Credit for the Elderly or the Disabled",
    "url": "https://www.irs.gov/pub/irs-prior/f1040sr--2025.pdf",
    "sha256": "9b1acf56189a88a347d38936e0792552f7466040494b73bf779af17734620b79",
    "field_map": "data/pdf_field_maps/1040sr-2025.json",
    "captions": "data/pdf_captions/1040sr-2025.captions.json",
    "note": "Part III lines 10-22; line 21 is the reviewed Credit Limit Worksheet amount.",
}


def _refuse(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amount(value, line, label, *, required=False):
    if value is None or value == "":
        if required:
            _refuse(line, f"{label} is required.", f"Enter {label.lower()}.")
        return ZERO
    if isinstance(value, Decimal):
        value = str(value)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        _refuse(line, f"{label} must be an amount.", f"Enter {label.lower()} as a number such as 1200.50.")
    try:
        amount = money(value)
    except ValueError:
        _refuse(line, f"{label} must be an amount with at most two decimals.",
                f"Enter {label.lower()} as a number such as 1200.50.")
    if amount < 0:
        _refuse(line, f"{label} cannot be negative.", f"Enter {label.lower()} as zero or a positive amount.")
    return amount


def _fmt(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _box(value):
    if isinstance(value, bool) or not isinstance(value, int) or value not in BOXES_10:
        _refuse("Part I", "Choose one Part I box from 1 through 9.",
                "Enter the single Part I box number that applies.")
    return value


def schedule_r(*, part1_box=None, agi=None, tax_liability_limit=None,
               taxable_disability_income=None, spouse_taxable_disability_income=None,
               line13a="0.00", line13b="0.00", reviewed=False, tax_year=2025):
    """Return Schedule R Part III line values as decimal strings.

    part1_box: the single checked Part I box (1-9).
    agi: Form 1040 or 1040-SR line 11a, entered on Schedule R line 14.
    tax_liability_limit: Credit Limit Worksheet amount, entered on line 21.
    taxable_disability_income: your taxable disability income (boxes 2, 4, 5, 9).
    spouse_taxable_disability_income: your spouse's taxable disability income
        (box 5, or the under-65 spouse in box 6).
    line13a / line13b: nontaxable pensions, annuities, disability income and
        veterans' pensions; default zero.
    """
    if type(tax_year) is not int or tax_year != 2025:
        _refuse("Tax year", "Schedule R is built for 2025 from the pinned 2025 form.",
                "Use tax_year 2025.")
    if reviewed is not True:
        _refuse("Review", "Review the Part I box and income facts, then mark the workpaper reviewed.",
                "Set reviewed to true after checking the inputs.")
    box = _box(part1_box)
    agi_amount = _amount(agi, "Line 14", "AGI from Form 1040 line 11a", required=True)
    limit = _amount(tax_liability_limit, "Line 21", "Tax liability limit from the Credit Limit Worksheet",
                    required=True)
    a = _amount(line13a, "Line 13a", "Nontaxable pensions, annuities or disability income", required=True)
    b = _amount(line13b, "Line 13b", "Nontaxable veterans' pensions or other excluded benefits",
                required=True)

    if box in DISABILITY_BOXES:
        if box in (2, 4, 9):
            if spouse_taxable_disability_income is not None:
                _refuse("Line 11", "Box 2, 4 or 9 uses your taxable disability income only.",
                        "Remove the spouse disability income for this box.")
            own = _amount(taxable_disability_income, "Line 11", "Your taxable disability income",
                          required=True)
            line11 = own
        elif box == 5:
            own = _amount(taxable_disability_income, "Line 11", "Your taxable disability income",
                          required=True)
            spouse = _amount(spouse_taxable_disability_income, "Line 11",
                             "Your spouse's taxable disability income", required=True)
            line11 = own + spouse
        else:  # box 6
            if taxable_disability_income is not None:
                _refuse("Line 11", "Box 6 uses only the taxable disability income of the spouse under age 65.",
                        "Enter the under-65 spouse's income in spouse_taxable_disability_income.")
            spouse = _amount(spouse_taxable_disability_income, "Line 11",
                             "Under-65 spouse's taxable disability income", required=True)
            line11 = Decimal("5000") + spouse
    else:
        if taxable_disability_income is not None or spouse_taxable_disability_income is not None:
            _refuse("Line 11", "Line 11 is completed only for boxes 2, 4, 5, 6 or 9.",
                    "Remove the disability income for this Part I box.")
        line11 = None

    line10 = BOXES_10[box]
    line12 = min(line10, line11) if line11 is not None else line10
    line13c = a + b
    line14 = agi_amount
    line15 = BOXES_15[box]
    line16 = max(ZERO, line14 - line15)
    line17 = (line16 * HALF).quantize(CENT, rounding=ROUND_HALF_UP)
    line18 = line13c + line17
    line19 = max(ZERO, line12 - line18)
    stopped = line19 == 0
    line20 = (line19 * RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    line21 = limit
    line22 = ZERO if stopped else min(line20, line21)

    out = {
        "tax_year": 2025,
        "part1_box": box,
        "line10": _fmt(line10),
        "line12": _fmt(line12),
        "line13a": _fmt(a),
        "line13b": _fmt(b),
        "line13c": _fmt(line13c),
        "line14": _fmt(line14),
        "line15": _fmt(line15),
        "line16": _fmt(line16),
        "line17": _fmt(line17),
        "line18": _fmt(line18),
        "line19": _fmt(line19),
        "line20": _fmt(line20),
        "line21": _fmt(line21),
        "line22": _fmt(line22),
        "schedule3_line6d": _fmt(line22),
        "line11_completed": line11 is not None,
        "stop_at_line19": stopped,
        "sources": dict(SOURCES),
    }
    if line11 is not None:
        out["line11"] = _fmt(line11)
    return out
