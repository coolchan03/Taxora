"""Schedule M (Form 990) 2025 Noncash Contributions: Part I rows, the column (c) total tie to Part VIII
line 1g, and the line 29-33 answers.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990sm--2025.pdf. Required when Form 990
Part IV line 29 or 30 is Yes (see taxora/form990_part4.py).
  Part I lines 1-28 (types of property; 25-28 "Other" with a description): (a) check if applicable, (b) number
  of contributions or items contributed, (c) noncash contribution amounts reported on Form 990 Part VIII
  line 1g, (d) method of determining the amounts. The column (c) total must equal Part VIII line 1g.
  Line 29 number of Forms 8283 received; 30a (3-year holding arrangement) with 30b description in Part II
  when Yes; 31 gift acceptance policy; 32a third parties with the Part II description when Yes; 33: a type
  checked in (a) with no column (c) amount needs a Part II description.
Refused (ValueError): an unknown line; a type with an amount but column (a) unchecked, or with an amount but
no count or no method; a negative amount or count; a column (c) total different from Part VIII line 1g; a
missing Yes or No answer; a Yes (30a or 32a) without its Part II explanation; a checked type without an
amount and without the line 33 explanation; "Other" lines 25-28 without a description; an unreviewed set.
Not built: Part II narrative content, Form 8283 matching, and the valuation method vocabulary.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
LINES = tuple(str(i) for i in range(1, 29))
OTHER = ("25", "26", "27", "28")


def _yn(label, value):
    if value is not True and value is not False:
        raise refuse('Form 990', 'see message', f"Schedule M line {label} needs an explicit Yes or No.", f"Schedule M line {label} needs an explicit Yes or No.")
    return value


def schedule_m(*, rows, part8_line_1g, line29, line30a, line30b_described, line31, line32a,
               line32b_described, line33_described, reviewed):
    """rows: {"1": {"checked": bool, "count": int, "amount": str, "method": str, "other": str}}."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule M requires an explicitly reviewed input set.", "Schedule M requires an explicitly reviewed input set.")
    unknown = sorted(set(rows) - set(LINES))
    if unknown:
        raise refuse('Form 990', 'n/a', f"Schedule M has no line(s) {', '.join(unknown)}.", f"Schedule M has no line(s) {', '.join(unknown)}.")
    total = ZERO
    needs_33 = False
    out = {}
    for line, r in rows.items():
        amount = money(str(r.get("amount", "0")))
        count = r.get("count", 0)
        if amount < ZERO:
            raise refuse('Form 990', 'see message', f"Schedule M line {line} amount can't be negative.", f"Schedule M line {line} amount can't be negative.")
        if not isinstance(count, int) or count < 0:
            raise refuse('Form 990', 'see message', f"Schedule M line {line} number of items must be a whole number, 0 or more.", f"Schedule M line {line} number of items must be a whole number, 0 or more.")
        checked = _yn(f"{line} column (a)", r.get("checked"))
        if line in OTHER and (checked or amount) and not r.get("other"):
            raise refuse('Form 990', 'see message', f"Schedule M line {line} 'Other' needs a description.", f"Schedule M line {line} 'Other' needs a description.")
        if amount > ZERO:
            if not checked:
                raise refuse('Form 990', 'see message', f"Schedule M line {line} has an amount but column (a) isn't checked.", f"Schedule M line {line} has an amount but column (a) isn't checked.")
            if count == 0 or not r.get("method"):
                raise refuse('Form 990', 'see message', f"Schedule M line {line} needs a number of items and a method of "
                                 "determining the amount.", f"Schedule M line {line} needs a number of items and a method of "
                                 "determining the amount.")
        elif checked:
            needs_33 = True
        total += amount
        out[line] = {"checked": checked, "count": count, "amount": amount}
    if total != money(str(part8_line_1g)):
        raise refuse('Form 990', '1g', "Schedule M Part I column (c) total must equal Form 990 Part VIII line 1g.", "Schedule M Part I column (c) total must equal Form 990 Part VIII line 1g.")
    if needs_33 and line33_described is not True:
        raise refuse('Form 990', '33', "Schedule M line 33: a type checked in column (a) with no amount needs a Part II "
                         "description.", "Schedule M line 33: a type checked in column (a) with no amount needs a Part II "
                         "description.")
    if not isinstance(line29, int) or line29 < 0:
        raise refuse('Form 990', '29', "Schedule M line 29 must be a whole number of Forms 8283.", "Schedule M line 29 must be a whole number of Forms 8283.")
    if _yn("30a", line30a) and line30b_described is not True:
        raise refuse('Form 990', '30b', "Schedule M line 30b: describe the arrangement in Part II.", "Schedule M line 30b: describe the arrangement in Part II.")
    _yn("31", line31)
    if _yn("32a", line32a) and line32b_described is not True:
        raise refuse('Form 990', '32b', "Schedule M line 32b: describe in Part II.", "Schedule M line 32b: describe in Part II.")
    return {"rows": out, "column_c_total": total, "line29": line29, "line30a": line30a,
            "line31": line31, "line32a": line32a}
