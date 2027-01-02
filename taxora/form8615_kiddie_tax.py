"""Form 8615 (2025), Tax for Certain Children Who Have Unearned Income: Parts I-III (lines 1-18).

Sources (pinned): f8615--2025 and i8615, data/irs-v1-sources-sha256.json; tax on lines 9, 15 and 17 comes from the reviewed
2025 IRS Tax Table / Tax Computation Worksheet in taxora/individual_regular_tax.py (ordinary_tax), in whole cents.
  line 2 = 2,700 when the child did not itemize; line 3 = 1 - 2 (zero or less: stop); line 5 = smaller of 3 and line 4
  (zero: stop); line 8 = 5 + 6 + 7; line 9 = tax on line 8 at the parent's filing status; line 10 = parent's tax entered;
  line 11 = 9 - 10; line 12a = 5 + 7 and 12b = 5 / 12a (to 4 places; line 7 blank means line 13 = line 11);
  line 13 = 11 x 12b; line 14 = 4 - 5; line 15 = tax on line 14 at the child's status (zero when lines 4 and 5 are equal);
  line 16 = 13 + 15; line 17 = tax on line 4 at the child's status; line 18 = larger of 16 and 17 (to Form 1040 line 16).
Refused (ValueError): the child itemized (line 2 rules not built); any worksheet or Schedule J route ("check here" on lines 9,
10, 15 or 17); Form 2555 filers; a parent's or child's status outside single/mfj/mfs/hoh/qss; negative amounts; an unreviewed input.
Entered, not computed: line 1 (unearned income), line 4, line 6, line 7, line 10 (parent's tax net of AMT and special taxes).
Not built: the line 1 unearned income worksheet, the QDCGT/Schedule D Tax Worksheet/Schedule J routes, Form 2555 rules.
"""
from decimal import Decimal

from taxora.individual_regular_tax import ordinary_tax
from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
FRAC = Decimal("0.0001")   # the printed box holds four digits; the form asks for at least three
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8615', 'n/a', f"Form 8615 {label} cannot be negative.", f"Form 8615 {label} cannot be negative.")
    return m


def _tax(amount, status):
    cents = int((amount * 100).to_integral_value())
    return Decimal(ordinary_tax(cents, status)[0]) / 100


def kiddie_tax(*, unearned_income, child_taxable_income, parent_taxable_income, other_children_line5="0",
               parent_tax_line10, parent_status, child_status, child_itemized=False, worksheet_route=False,
               form_2555=False, reviewed):
    if reviewed is not True:
        raise refuse('Form 8615', 'n/a', "Form 8615 requires an explicitly reviewed input set.", "Form 8615 requires an explicitly reviewed input set.")
    if child_itemized:
        raise refuse('Form 8615', '2', "Form 8615 line 2 for a child who itemized is not built.", "Form 8615 line 2 for a child who itemized is not built.")
    if worksheet_route:
        raise refuse('Form 8615', 'n/a', "Form 8615 'check here' routes (QDCGT, Schedule D Tax Worksheet, Schedule J) are not built.", "Form 8615 'check here' routes (QDCGT, Schedule D Tax Worksheet, Schedule J) are not built.")
    if form_2555:
        raise refuse('Form 8615', 'n/a', "Form 8615 Form 2555 rules are not built.", "Form 8615 Form 2555 rules are not built.")
    for s in (parent_status, child_status):
        if s not in STATUSES:
            raise refuse('Form 8615', 'n/a', "Form 8615 filing status must be single, mfj, mfs, hoh or qss.", "Form 8615 filing status must be single, mfj, mfs, hoh or qss.")
    l1 = _a("line 1", unearned_income)
    l2 = Decimal("2700.00")
    l3 = l1 - l2
    r = {"line1": l1, "line2": l2, "line3": max(ZERO, l3)}
    if l3 <= 0:
        r["line18"] = None
        r["stopped"] = "line 3 is zero or less"
        return r
    l4 = _a("line 4", child_taxable_income)
    l5 = min(l3, l4)
    r.update(line4=l4, line5=l5)
    if l5 == 0:
        r["line18"] = None
        r["stopped"] = "line 5 is zero"
        return r
    l6, l7 = _a("line 6", parent_taxable_income), _a("line 7", other_children_line5)
    l8 = l5 + l6 + l7
    l9, l10 = _tax(l8, parent_status), _a("line 10", parent_tax_line10)
    l11 = l9 - l10
    if l7 == 0:
        l13 = l11
        r.update(line12a=l5 + l7)
    else:
        l12a = l5 + l7
        l12b = (l5 / l12a).quantize(FRAC)
        l13 = (l11 * l12b).quantize(CENT, rounding="ROUND_HALF_UP")
        r.update(line12a=l12a, line12b=l12b)
    l14 = l4 - l5
    l15 = ZERO if l4 == l5 else _tax(l14, child_status)
    l16 = l13 + l15
    l17 = _tax(l4, child_status)
    r.update(line7=l7, line8=l8, line9=l9, line10=l10, line11=l11, line13=l13, line14=l14, line15=l15, line16=l16,
             line17=l17, line18=max(l16, l17))
    return r
