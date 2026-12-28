"""Form 706 (Rev. 8-2025) Schedule M Bequests, etc., to Surviving Spouse: lines 5-14 into Part V
item 21.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706sm--2025.pdf.
  Line 5 = QTIP items (column iv); 6 = Schedule W; 7 = 5 + 6; 9 = other items (column iv);
  10 = Schedule W; 11 = 9 + 10; 12 = 7 + 11; 13d = 13a + 13b + 13c (taxes payable out of the
  interests); 14 = 12 - 13d -> Form 706 Part V item 21.
Item values are entered already reduced as the Schedule M instructions require (net of
encumbrances); this module doesn't value or classify interests.

Refused (ValueError): a spouse who isn't a U.S. citizen (line 2a No) without a QDOT: the QDOT
rules (section 2056A) aren't built; missing answers or amounts; negative amounts; QTIP items
without the line 3 answer; line 13d above line 12; an unreviewed input set.
Not built: terminable-interest and survivorship tests, the QDOT election and tax, and the Part
2 line 4 interaction of taxes payable out of the marital share (the 13a-13c amounts are entered).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _amt(label, value):
    if value is None:
        raise refuse('Form 706', 'n/a', f"Missing Form 706 Schedule M amount: {label}; enter 0 if none.", f"Missing Form 706 Schedule M amount: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 706', 'n/a', f"Form 706 Schedule M {label} can't be negative.", f"Form 706 Schedule M {label} can't be negative.")
    return amount


def _bool(label, value):
    if value is not True and value is not False:
        raise refuse('Form 706', 'n/a', f"Form 706 Schedule M {label} needs an explicit Yes or No.", f"Form 706 Schedule M {label} needs an explicit Yes or No.")
    return value


def schedule_m(*, spouse_us_citizen, line1_disclaimer, line3_election_out_of_annuity_qtip,
               qtip_items, w_qtip, other_items, w_other, tax_13a, tax_13b, tax_13c, reviewed):
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Form 706 Schedule M requires an explicitly reviewed input set.", "Form 706 Schedule M requires an explicitly reviewed input set.")
    if not _bool("line 2a (spouse is a U.S. citizen)", spouse_us_citizen):
        raise refuse('Form 706', 'n/a', "Form 706 Schedule M: a spouse who isn't a U.S. citizen needs a QDOT "
                         "(section 2056A); that isn't built, so no marital deduction is computed.", "Form 706 Schedule M: a spouse who isn't a U.S. citizen needs a QDOT "
                         "(section 2056A); that isn't built, so no marital deduction is computed.")
    _bool("line 1 (qualified disclaimer)", line1_disclaimer)
    _bool("line 3 (election out of QTIP for annuities)", line3_election_out_of_annuity_qtip)
    l5 = sum((_amt("line 4 QTIP item", v) for v in qtip_items), ZERO)
    l7 = l5 + _amt("line 6 (Schedule W)", w_qtip)
    l9 = sum((_amt("line 8 item", v) for v in other_items), ZERO)
    l11 = l9 + _amt("line 10 (Schedule W)", w_other)
    l12 = l7 + l11
    l13d = _amt("line 13a", tax_13a) + _amt("line 13b", tax_13b) + _amt("line 13c", tax_13c)
    if l13d > l12:
        raise refuse('Form 706', '13d', "Form 706 Schedule M line 13d can't be more than line 12.", "Form 706 Schedule M line 13d can't be more than line 12.")
    return {"7": l7, "11": l11, "12": l12, "13d": l13d, "14": l12 - l13d,
            "part5_item_21": l12 - l13d}
