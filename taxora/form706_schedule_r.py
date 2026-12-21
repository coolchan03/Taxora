"""Form 706 (Rev. 8-2025) Schedule R Generation-Skipping Transfer Tax: Part I lines 1-11, Part II and
Part III lines 2-9, and Part II line 11 into Form 706 Part II line 19.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706sr--2025.pdf; i706--2025.pdf
("The current GST exemption is $13,990,000").
  Part I: 7 = 2 + 3 + 4 + 5 + 6; 8 = 1 - 7; 10 = sum of column D (may not exceed line 8); 11 = 8 - 10.
  Part II (property bears the GST tax; the tax is tax-inclusive): 2 = sum of column (iii); 5 = 3 + 4;
    6 = 2 - 5; 8 = 6 - 7; 9 = 8 / 3.5; 11 = 9 + Part III line 9.
  Part III (property doesn't bear the GST tax; tax-exclusive): 2, 5, 6, 8 as above; 9 = 8 x 40%.
  The line 7 GST exemption allocated in each Part can't exceed line 6 of that Part.
Part I line 4 = Part II line 7 and line 5 = Part III line 7 are taken from those Parts, not entered
twice. Divisions and the 40% product are rounded half-up to whole cents (taxora.money cent rule).

Refused (ValueError): Part I line 1 above $13,990,000; lines 2-6 plus Parts II-III allocations above
line 1; column D total above line 8; a Part line 7 above its line 6; line 5 above line 2 in a Part;
missing or negative entries; unreviewed.
Not built: skip-person, direct skip and trust classification; the Schedule R-1 computation (line 6 is
entered from R-1); the Part I line 9 special QTIP election text; the inclusion-ratio column (E).
"""
import re
from decimal import ROUND_HALF_UP, Decimal

from taxora.diagnostics import refuse
from taxora.money import CENT, money

FORM = "Form 706 Schedule R"
ZERO = Decimal("0.00")
GST_EXEMPTION_2025 = Decimal("13990000.00")
RATE = Decimal("0.40")
DIVISOR = Decimal("3.5")


def _line(label):
    match = re.search(r"\bline\s+([0-9]+[A-Za-z]?)", label)
    return match.group(1) if match else "n/a"


def _amt(label, value):
    if value is None:
        raise refuse(FORM, _line(label), f"Missing Form 706 Schedule R {label}; enter 0 if none.",
                     f"Enter Form 706 Schedule R {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse(FORM, _line(label), f"Form 706 Schedule R {label} can't be negative.",
                     f"Enter Form 706 Schedule R {label} as zero or a positive amount.")
    return amount


def _cents(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _part(label, p, *, tax_inclusive):
    l2 = sum((_amt(f"{label} line 1 item", v) for v in p["items"]), ZERO)
    l3 = _amt(f"{label} line 3", p["line3"])
    l4 = _amt(f"{label} line 4", p["line4"])
    l5 = l3 + l4
    if l5 > l2:
        raise refuse(FORM, "5", f"Form 706 Schedule R {label} line 5 can't be more than line 2.",
                     f"Check {label} lines 2, 3 and 4 so line 5 is not more than line 2.")
    l6 = l2 - l5
    l7 = _amt(f"{label} line 7", p["line7"])
    if l7 > l6:
        raise refuse(FORM, "7", f"Form 706 Schedule R {label} line 7 can't be more than line 6.",
                     f"Reduce {label} line 7 so it is not more than line 6.")
    l8 = l6 - l7
    l9 = _cents(l8 / DIVISOR) if tax_inclusive else _cents(l8 * RATE)
    return {"2": l2, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9}


def schedule_r(*, line1, line2, line3, line6, part2, part3, trust_allocations, reviewed):
    """part2/part3: {"items": [...], "line3", "line4", "line7"}; trust_allocations: Part I line 9
    column D amounts."""
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 706 Schedule R requires an explicitly reviewed input set.",
                     "Review the GST exemption, Part II and Part III amounts, then mark the input set reviewed.")
    l1 = _amt("Part I line 1", line1)
    if l1 > GST_EXEMPTION_2025:
        raise refuse(FORM, "1", "Form 706 Schedule R Part I line 1 can't be more than the 2025 GST "
                     "exemption of $13,990,000.",
                     "Reduce Part I line 1 to the 2025 GST exemption of $13,990,000 or less.")
    p2 = _part("Part II", part2, tax_inclusive=True)
    p3 = _part("Part III", part3, tax_inclusive=False)
    l7 = (_amt("Part I line 2", line2) + _amt("Part I line 3", line3) + p2["7"] + p3["7"]
          + _amt("Part I line 6", line6))
    if l7 > l1:
        raise refuse(FORM, "7", "Form 706 Schedule R: GST exemption allocated (Part I line 7) can't be "
                     "more than line 1.",
                     "Reduce the GST exemption allocations on Part I line 7 so they are not more than line 1.")
    l8 = l1 - l7
    l10 = sum((_amt("Part I line 9 column D", v) for v in trust_allocations), ZERO)
    if l10 > l8:
        raise refuse(FORM, "10", "Form 706 Schedule R Part I line 10 can't be more than line 8.",
                     "Reduce the column D trust allocations on line 10 so they are not more than line 8.")
    l11_total = p2["9"] + p3["9"]
    return {"part1": {"4": p2["7"], "5": p3["7"], "7": l7, "8": l8, "10": l10, "11": l8 - l10},
            "part2": {**p2, "10": p3["9"], "11": l11_total},
            "part3": p3, "form706_part2_line19": l11_total}
