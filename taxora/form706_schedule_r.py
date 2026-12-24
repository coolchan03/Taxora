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
Schedule R-1 (f706sr1--2025.pdf, Rev. 8-2025) Part II lines 2-9 per trust (``schedule_r1``) gives Part I
line 6; the i706 inclusion ratio worksheet (``inclusion_ratio``) gives Part I line 9 column E.
Not built: skip-person, direct skip and trust classification; the Part I line 9 special QTIP election text.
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


def schedule_r1(*, items, line3="0", line5, line7, bears_tax=True):
    """Schedule R-1 (Form 706) (Rev. 8-2025) Part II, one trust: 2 = column (iii) total; 4 = 2 + 3
    (additional Parts II); 6 = 4 - 5 (tentative maximum direct skip from trust); 8 = 6 - 7;
    9 = 8 / 3.5, or 8 x 40% when the property won't bear the GST tax (i706 "Line 9. If the property
    interests entered on line 2 will not bear the GST tax, multiply line 9 by 40%"). Line 7 can't be
    more than line 6 (i706 Part II, line 7)."""
    if type(items) is not list or not items:
        raise refuse(FORM, "2", "Schedule R-1 Part II needs at least one property interest.",
                     "List each property interest subject to the direct skip with its estate tax value.")
    if type(bears_tax) is not bool:
        raise refuse(FORM, "9", "Schedule R-1 bears_tax must be true or false.", "Say whether the property bears the GST tax.")
    l2 = sum((_amt("Schedule R-1 column (iii)", v) for v in items), ZERO)
    l4 = l2 + _amt("Schedule R-1 line 3", line3)
    l5 = _amt("Schedule R-1 line 5", line5)
    if l5 > l4:
        raise refuse(FORM, "5", "Schedule R-1 line 5 can't be more than line 4.", "Check Schedule R-1 lines 4 and 5.")
    l6 = l4 - l5
    l7 = _amt("Schedule R-1 line 7", line7)
    if l7 > l6:
        raise refuse(FORM, "7", "Schedule R-1 line 7 can't be more than line 6.",
                     "Reduce Schedule R-1 line 7; allocate more GST exemption on Schedule R Part I instead.")
    l8 = l6 - l7
    l9 = _cents(l8 / DIVISOR) if bears_tax else _cents(l8 * RATE)
    return {"2": l2, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9}


def inclusion_ratio(*, line1, line2, line3, line4, line7):
    """i706 Worksheet (Inclusion Ratio), Schedule R Part I line 9 column E, for a trust whose only
    settlor is the decedent: 5 = 2 + 3 + 4; 6 = 1 - 5; 8 = 7 / 6, rounded to the nearest one-thousandth
    (Regs. 26.2642-1(a), eCFR: a midway amount rounds up); 9 = 1.000 - 8."""
    l1 = _amt("inclusion ratio worksheet line 1", line1)
    l5 = sum((_amt(f"inclusion ratio worksheet line {n}", v) for n, v in ((2, line2), (3, line3), (4, line4))), ZERO)
    l6 = l1 - l5
    if l6 <= ZERO:
        raise refuse(FORM, "9", "The inclusion ratio worksheet needs line 6 above zero.", "Check worksheet lines 1-5.")
    l7 = _amt("inclusion ratio worksheet line 7", line7)
    l8 = min((l7 / l6).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), Decimal("1.000"))
    return {"5": l5, "6": l6, "7": l7, "8": l8, "9": Decimal("1.000") - l8}


def schedule_r(*, line1, line2, line3, line6=None, part2, part3, trust_allocations, reviewed, schedule_r1_list=None):
    """part2/part3: {"items": [...], "line3", "line4", "line7"}; trust_allocations: Part I line 9
    column D amounts. Part I line 6 is entered, or figured from schedule_r1_list (keyword arguments of
    schedule_r1, one per trust): the total of their line 7. Their line 9 tax is the fiduciary's to pay,
    so it isn't in Part II line 11."""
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
    r1 = None
    if schedule_r1_list is not None:
        if line6 is not None:
            raise refuse(FORM, "6", "Schedule R Part I line 6 comes from the Schedules R-1; don't enter it too.",
                         "Leave line 6 out when you give the Schedules R-1.")
        if type(schedule_r1_list) is not list:
            raise refuse(FORM, "6", "schedule_r1_list must be a list of Schedule R-1 entries.", "Give one entry per trust.")
        keys = {"items", "line3", "line5", "line7", "bears_tax"}
        if any(type(t) is not dict or set(t) - keys or not {"items", "line5", "line7"} <= set(t) for t in schedule_r1_list):
            raise refuse(FORM, "6", "Each Schedule R-1 entry needs items, line5 and line7 (and may give line3 and bears_tax).",
                         "Give each trust's Schedule R-1 Part II entries.")
        r1 = [schedule_r1(**t) for t in schedule_r1_list]
        line6_total = sum((t["7"] for t in r1), ZERO)
    else:
        line6_total = _amt("Part I line 6", line6)
    l7 = (_amt("Part I line 2", line2) + _amt("Part I line 3", line3) + p2["7"] + p3["7"] + line6_total)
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
    return {"schedule_r1": r1, "part1": {"4": p2["7"], "5": p3["7"], "6": line6_total, "7": l7, "8": l8, "10": l10, "11": l8 - l10},
            "part2": {**p2, "10": p3["9"], "11": l11_total},
            "part3": p3, "form706_part2_line19": l11_total}
